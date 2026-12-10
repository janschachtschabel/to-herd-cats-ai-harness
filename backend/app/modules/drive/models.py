"""Drive connections (plan M11 decision 3, task 3): `drive_account` is one Google Drive
access of a person (`owner_id`) or of a team or open space (`space_id`), never both.

- `connector_id`: its OAuth connector of purpose `drive` (`ON DELETE SET NULL`: a
  connector a moved app or the app's deletion took away leaves the row, which then
  reads as `needs_reconnect`, `shown_state`).
- `label`: what people call it (≤ 120 characters, "Google Drive" unless named).
- `google_sub_hash`: the keyed digest of the Google account the consent reached
  (`identity.py`: the key's fingerprint and an HMAC-SHA-256 of the account's
  `permissionId` under a key derived from `HERD_SECRET_KEY`; never the id itself), set
  at the first consent and compared at every later one: "Neu verbinden" keeps the row
  only for the same account (409-like status `other_account`, nothing changes).
- `state`: `active`; `needs_reconnect` (waiting for a consent, or Google refused the
  access: `last_code`); `paused` with `pause_code` (`switch_off`: the organisation's
  switch, resumed by it alone; `user_deactivated`: its person's deactivation, resumed by
  her reactivation). `last_code` is a code, never text of an answer.
- `version`: every change of the row raises it (409 `drive.account_version_conflict`).

At most `MAX_PERSONAL` per person and `MAX_SPACE` per space, recounted under an advisory
lock per owner (`repository.hold_owner`)."""

import uuid
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk

MAX_PERSONAL = 3
MAX_SPACE = 1
LABEL_MAX = 120
DEFAULT_LABEL = "Google Drive"
CODE_MAX = 64
SUB_HASH_MAX = 96


class AccountState(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"
    PAUSED = "paused"


class PauseCode(StrEnum):
    SWITCH_OFF = "switch_off"
    USER_DEACTIVATED = "user_deactivated"


class Ownership(StrEnum):
    PERSON = "person"
    SPACE = "space"


class DriveAccount(UuidPk, OrgScoped, Base):
    __tablename__ = "drive_account"
    __table_args__ = (
        CheckConstraint("(owner_id IS NULL) <> (space_id IS NULL)", name="owner"),
        CheckConstraint("state IN ('active', 'needs_reconnect', 'paused')", name="state"),
        CheckConstraint(
            "(state = 'paused') = (pause_code IS NOT NULL)"
            " AND (pause_code IS NULL OR pause_code IN ('switch_off', 'user_deactivated'))",
            name="pause_code",
        ),
        CheckConstraint("char_length(label) BETWEEN 1 AND 120", name="label"),
        Index("ix_drive_account_owner_id", "owner_id"),
        Index("uq_drive_account_space_id", "space_id", unique=True),
        Index("ix_drive_account_connector_id", "connector_id"),
    )

    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE")
    )
    space_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE")
    )
    connector_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("connector.id", ondelete="SET NULL")
    )
    label: Mapped[str] = mapped_column(String(LABEL_MAX), nullable=False, default=DEFAULT_LABEL)
    google_sub_hash: Mapped[str | None] = mapped_column(String(SUB_HASH_MAX))
    state: Mapped[str] = mapped_column(
        String(16), nullable=False, default=AccountState.NEEDS_RECONNECT
    )
    pause_code: Mapped[str | None] = mapped_column(String(16))
    last_code: Mapped[str | None] = mapped_column(String(CODE_MAX))
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    @property
    def ownership(self) -> Ownership:
        return Ownership.PERSON if self.owner_id is not None else Ownership.SPACE

    @property
    def shown_state(self) -> AccountState:
        """Paused wins; a row without its connector waits for a new consent."""
        if self.state == AccountState.PAUSED:
            return AccountState.PAUSED
        if self.connector_id is None:
            return AccountState.NEEDS_RECONNECT
        return AccountState(self.state)
