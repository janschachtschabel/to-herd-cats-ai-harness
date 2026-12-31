"""Mailboxes as the API takes and shows them (plan M11 task 11): the address, the
servers, the state; never a password, a connector or a token. The address is not a
field of a change (fixed after connecting: another address is another mailbox)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from app.modules.mail.models import ADDRESS_MAX, HOST_MAX, LABEL_MAX, Mailbox
from app.modules.mail.provider import Security

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LABEL_MAX)]
Host = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=HOST_MAX)]
Port = Annotated[int, Field(ge=1, le=65535)]
UserName = Annotated[str, StringConstraints(min_length=1, max_length=ADDRESS_MAX)]
Address = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=ADDRESS_MAX)
]
Password = Annotated[SecretStr, Field(min_length=1, max_length=1024)]


class MailboxImapIn(BaseModel):
    """An IMAP mailbox: the servers are asked with the password before anything is
    stored. `username` defaults to the address; `file_sent` to on (off for Google's
    servers, which file a sent mail themselves)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["imap"]
    address: Address
    label: Label | None = None
    username: UserName | None = None
    password: Password
    imap_host: Host
    imap_port: Port
    imap_security: Security
    smtp_host: Host
    smtp_port: Port
    smtp_security: Security
    file_sent: bool | None = None


class MailboxGmailIn(BaseModel):
    """A Gmail mailbox through one of the organisation's mail apps; its address comes
    with the consent."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["gmail"]
    oauth_client_id: uuid.UUID
    label: Label | None = None


MailboxConnectIn = Annotated[MailboxImapIn | MailboxGmailIn, Field(discriminator="kind")]


class MailboxChangeIn(BaseModel):
    """What changes, at `version`. A new host, port or security of either server needs
    `password` again (422 `mailbox.secret_required`); a new route (those, the user name,
    the password) is checked at the servers first and raises `route_version`. IMAP
    mailboxes only, but for `label`, `file_sent` and `intake` (a space's mailbox only:
    its incoming mail becomes tickets every reader of the space reads, task 15b) and
    `ai_access` (a person's own mailbox only: her agents may read it, task 18) and
    `agents_send` (agents that work on their own send from it without asking)."""

    model_config = ConfigDict(extra="forbid")

    version: int
    label: Label | None = None
    file_sent: bool | None = None
    intake: bool | None = None
    ai_access: bool | None = None
    agents_send: bool | None = None
    username: UserName | None = None
    password: Password | None = None
    imap_host: Host | None = None
    imap_port: Port | None = None
    imap_security: Security | None = None
    smtp_host: Host | None = None
    smtp_port: Port | None = None
    smtp_security: Security | None = None


class MailboxReconnectIn(BaseModel):
    """ "Neu verbinden": an IMAP mailbox with its `password` (checked first); a Gmail
    one asks a new consent (`oauth_client_id` only when its access went entirely)."""

    model_config = ConfigDict(extra="forbid")

    version: int
    password: Password | None = None
    oauth_client_id: uuid.UUID | None = None


class MailboxOut(BaseModel):
    """`ownership`: `person` (`space_id` null) or `space`. `state`: `active`, `failing`,
    `needs_reconnect` (waiting for a consent or a new password: `last_code`, a code) or
    `paused` (`pause_code`: `switch_off`, `user_deactivated`, `failures`).
    `route_version` rises with every new route (a release of a send binds it).
    `intake`: a space's mailbox turns its incoming mail into tickets, since
    `intake_since`; `last_polled_at`: when the last poll that read everything began.
    `ai_access`: her agents may read her personal mailbox (task 18).
    `agents_send`: agents that work on their own send from it without asking."""

    id: uuid.UUID
    kind: str
    address: str | None
    label: str
    ownership: str
    space_id: uuid.UUID | None
    username: str | None
    imap_host: str | None
    imap_port: int | None
    imap_security: str | None
    smtp_host: str | None
    smtp_port: int | None
    smtp_security: str | None
    file_sent: bool
    state: str
    pause_code: str | None
    last_code: str | None
    route_version: int
    intake: bool
    intake_since: datetime | None
    last_polled_at: datetime | None
    ai_access: bool
    agents_send: bool
    version: int

    @classmethod
    def of(cls, box: Mailbox) -> "MailboxOut":
        return cls(
            id=box.id,
            kind=box.kind,
            address=box.address,
            label=box.label,
            ownership=box.ownership.value,
            space_id=box.space_id,
            username=box.username,
            imap_host=box.imap_host,
            imap_port=box.imap_port,
            imap_security=box.imap_security,
            smtp_host=box.smtp_host,
            smtp_port=box.smtp_port,
            smtp_security=box.smtp_security,
            file_sent=box.file_sent,
            state=box.shown_state.value,
            pause_code=box.pause_code,
            last_code=box.last_code,
            route_version=box.route_version,
            intake=box.intake,
            intake_since=box.intake_since,
            last_polled_at=box.last_polled_at,
            ai_access=box.ai_access,
            agents_send=box.agents_send,
            version=box.version,
        )


class MailboxConnectedOut(BaseModel):
    """The mailbox; a Gmail one waits for the consent at `authorization_url`."""

    mailbox: MailboxOut
    authorization_url: str | None


class MailboxAdminOut(BaseModel):
    """The administration's view (decision 3): whose it is, the IMAP host (Gmail: none),
    the state; a space's address, never a person's, and never a label (it may name
    anything)."""

    id: uuid.UUID
    kind: str
    ownership: str
    owner_id: uuid.UUID | None
    space_id: uuid.UUID | None
    address: str | None
    host: str | None
    state: str
    pause_code: str | None
    last_code: str | None

    @classmethod
    def of(cls, box: Mailbox) -> "MailboxAdminOut":
        return cls(
            id=box.id,
            kind=box.kind,
            ownership=box.ownership.value,
            owner_id=box.owner_id,
            space_id=box.space_id,
            address=box.address if box.space_id is not None else None,
            host=box.imap_host,
            state=box.shown_state.value,
            pause_code=box.pause_code,
            last_code=box.last_code,
        )
