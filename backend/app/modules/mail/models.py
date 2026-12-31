"""Mailboxes (plan M11 decision 3, task 11): `mailbox` is one mail account of a person
(`owner_id`) or of a team or open space (`space_id`), never both, read and written as a
client: nothing of its mail is stored here.

- `kind`: `imap` (IMAP to read, SMTP to send; `username`, the two endpoints and their
  security, the password in its `password` connector) or `gmail` (the Gmail API through
  an OAuth connector of purpose `mail`; no endpoint).
- `address`: the account's address, fixed once known (an IMAP mailbox's at connecting;
  a Gmail one's at its first consent, `users.getProfile`, and compared at every later
  one: "Neu verbinden" keeps the row only for the same address). Another address is
  another mailbox.
- `connector_id`: its connector (`ON DELETE SET NULL`: a connector a moved or deleted
  app took away leaves the row, which then reads `needs_reconnect`, `shown_state`).
- `file_sent`: whether a sent mail is filed into the server's `\\Sent` folder (task 13;
  on by default, off for Google's hosts, which file it themselves).
- `state`: `active`; `failing` (the intake's failures, task 15b); `needs_reconnect`
  (waiting for a consent, or the server refused the credentials: `last_code`); `paused`
  with `pause_code` (`switch_off`: the organisation's switch, resumed by it alone;
  `user_deactivated`: its person's deactivation, resumed by her reactivation;
  `failures`: five failures in a row of the intake, resumed by a successful check or a
  new connection). `last_code` is a code, never a server's text.
- `route_version`: rises with every new host, port, security, user name or secret and
  with "Neu verbinden": a release of a send (tasks 13, 19) binds it, so a mail never
  goes out over a route nobody saw.
- `version`: every change a person makes raises it (409 `mailbox.version_conflict`).
- `timeouts` and `not_before` (task 12, `backoff.py`): the provider calls that timed out
  in a row, and the moment before which none is made (three timeouts in a row: a
  minute; a provider asking to wait: as long as it asks). Written beside a person's
  changes, never raising `version`.
- The intake (task 15b, decision 17; `intake.py`, `worker/mail_poll.py`): `intake`, a
  space's mailbox only, switched by its moderators; `intake_since` (nothing that
  arrived before it is taken); `poll_cursor` (the provider's news cursor),
  `last_polled_at` (when the last poll that read everything began), `next_poll_at`,
  `leased_until` (the poll loop's lease), `failures` (polls failed in a row: from the
  first `failing`, the fifth pauses with `failures`), `stuck_remote_id` and
  `stuck_tries` (a mail whose fetch or write failed for its own sake; the third time
  it is skipped), `poll_skipped` (the remote ids of the open batch skipped so far, at
  most `SKIPPED_MAX`, forgotten when the cursor moves).
  Written by the loop without raising `version` (but for its pause), so a moderator's
  change always wins over a poll begun before it.

At most `MAX_PERSONAL` per person and `MAX_SPACE` per space, recounted under an
advisory lock per owner (`repository.hold_owner`)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ColumnElement,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UnaryExpression,
    and_,
    or_,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk
from app.modules.integrations.models import IntegrationSetting

MAX_PERSONAL = 3
MAX_SPACE = 3
LABEL_MAX = 120
ADDRESS_MAX = 254
HOST_MAX = 253
CODE_MAX = 64
SKIPPED_MAX = 50  # the mails of one batch skipped (`poll_work.NEWS_LIMIT`)
INTAKE_LIMITED = "mail.intake_limited"  # the intake's hourly cap reached (`last_code`)
CURSOR_MAX = 512  # the longest news cursor (Gmail's `r.<id>.<token>`) and room
MAX_FAILURES = 5  # polls failed in a row that pause the intake
GMAIL_LABEL = "Gmail"


class MailboxKind(StrEnum):
    IMAP = "imap"
    GMAIL = "gmail"


class MailboxState(StrEnum):
    ACTIVE = "active"
    FAILING = "failing"
    NEEDS_RECONNECT = "needs_reconnect"
    PAUSED = "paused"


class PauseCode(StrEnum):
    SWITCH_OFF = "switch_off"
    USER_DEACTIVATED = "user_deactivated"
    FAILURES = "failures"


class Ownership(StrEnum):
    PERSON = "person"
    SPACE = "space"


_IMAP_FIELDS = (
    "username",
    "imap_host",
    "imap_port",
    "imap_security",
    "smtp_host",
    "smtp_port",
    "smtp_security",
)
# An IMAP mailbox has its user name, both endpoints and its address; a Gmail one none
# of the endpoints, and its address once the first consent told it.
KIND_FIELDS = (
    "(kind = 'imap' AND address IS NOT NULL AND "
    + " AND ".join(f"{f} IS NOT NULL" for f in _IMAP_FIELDS)
    + ") OR (kind = 'gmail' AND "
    + " AND ".join(f"{f} IS NULL" for f in _IMAP_FIELDS)
    + ")"
)


class Mailbox(UuidPk, OrgScoped, Base):
    __tablename__ = "mailbox"
    __table_args__ = (
        CheckConstraint("(owner_id IS NULL) <> (space_id IS NULL)", name="owner"),
        CheckConstraint("kind IN ('imap', 'gmail')", name="kind"),
        CheckConstraint(
            "state IN ('active', 'failing', 'needs_reconnect', 'paused')", name="state"
        ),
        CheckConstraint(
            "(state = 'paused') = (pause_code IS NOT NULL) AND (pause_code IS NULL"
            " OR pause_code IN ('switch_off', 'user_deactivated', 'failures'))",
            name="pause_code",
        ),
        CheckConstraint("char_length(label) BETWEEN 1 AND 120", name="label"),
        CheckConstraint("char_length(address) BETWEEN 3 AND 254", name="address"),
        CheckConstraint(KIND_FIELDS, name="kind_fields"),
        CheckConstraint(
            "imap_security IN ('tls', 'starttls') AND smtp_security IN ('tls', 'starttls')"
            " AND imap_port BETWEEN 1 AND 65535 AND smtp_port BETWEEN 1 AND 65535",
            name="endpoints",
        ),
        CheckConstraint("timeouts >= 0", name="timeouts"),
        CheckConstraint(
            "NOT intake OR (space_id IS NOT NULL AND intake_since IS NOT NULL)",
            name="intake_team",
        ),
        CheckConstraint("NOT ai_access OR owner_id IS NOT NULL", name="ai_access_personal"),
        CheckConstraint("NOT agents_send OR ai_access OR space_id IS NOT NULL", name="agents_send"),
        CheckConstraint("failures >= 0 AND stuck_tries >= 0", name="poll_counts"),
        CheckConstraint(
            "jsonb_typeof(poll_skipped) = 'array'"
            f" AND jsonb_array_length(poll_skipped) <= {SKIPPED_MAX}",
            name="poll_skipped",
        ),
        Index("ix_mailbox_next_poll_at", "next_poll_at", postgresql_where=text("intake")),
        Index("ix_mailbox_owner_id", "owner_id"),
        Index("ix_mailbox_space_id", "space_id"),
        Index("uq_mailbox_connector_id", "connector_id", unique=True),
    )

    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE")
    )
    space_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    address: Mapped[str | None] = mapped_column(String(ADDRESS_MAX))
    label: Mapped[str] = mapped_column(String(LABEL_MAX), nullable=False)
    connector_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("connector.id", ondelete="SET NULL")
    )
    username: Mapped[str | None] = mapped_column(String(ADDRESS_MAX))
    imap_host: Mapped[str | None] = mapped_column(String(HOST_MAX))
    imap_port: Mapped[int | None] = mapped_column(Integer)
    imap_security: Mapped[str | None] = mapped_column(String(8))
    smtp_host: Mapped[str | None] = mapped_column(String(HOST_MAX))
    smtp_port: Mapped[int | None] = mapped_column(Integer)
    smtp_security: Mapped[str | None] = mapped_column(String(8))
    file_sent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    state: Mapped[str] = mapped_column(
        String(16), nullable=False, default=MailboxState.NEEDS_RECONNECT
    )
    pause_code: Mapped[str | None] = mapped_column(String(16))
    last_code: Mapped[str | None] = mapped_column(String(CODE_MAX))
    route_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    timeouts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    not_before: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    intake: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    intake_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The owner lets her agents read her personal mailbox (task 18; never a space's).
    ai_access: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    # Agents that work on their own send from it without asking (Jan, 30 Dec 2026).
    agents_send: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    poll_cursor: Mapped[str | None] = mapped_column(String(CURSOR_MAX))
    last_polled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_poll_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failures: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    stuck_remote_id: Mapped[str | None] = mapped_column(String(64))
    stuck_tries: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    poll_skipped: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )

    @classmethod
    def due(cls, now: datetime) -> ColumnElement[bool]:
        """Due to be polled (the claim's rule, `lease_repository.claim`): the intake on, a
        space's, usable, its access there, the organisation's mail switch on, its time
        come and no provider's wait running."""
        switched_on = (
            select(IntegrationSetting.org_id)
            .where(IntegrationSetting.org_id == cls.org_id, IntegrationSetting.mail_enabled)
            .exists()
        )
        return and_(
            cls.intake,
            cls.space_id.is_not(None),
            cls.state.in_((MailboxState.ACTIVE.value, MailboxState.FAILING.value)),
            cls.connector_id.is_not(None),
            cls.next_poll_at <= now,
            or_(cls.not_before.is_(None), cls.not_before <= now),
            switched_on,
        )

    @classmethod
    def due_order(cls) -> UnaryExpression[datetime | None]:
        return cls.next_poll_at.asc()

    @property
    def ownership(self) -> Ownership:
        return Ownership.PERSON if self.owner_id is not None else Ownership.SPACE

    @property
    def shown_state(self) -> MailboxState:
        """Paused wins; a row without its connector waits for a new connection."""
        if self.state == MailboxState.PAUSED:
            return MailboxState.PAUSED
        if self.connector_id is None:
            return MailboxState.NEEDS_RECONNECT
        return MailboxState(self.state)
