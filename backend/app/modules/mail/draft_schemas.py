"""Shapes of drafts (plan M11 task 13): what a person writes, what she changes and what
she is shown. Addresses are shown as written; nothing here is ever logged."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.modules.mail.draft_models import SUBJECT_MAX, TEXT_MAX, MailDraft, state_at
from app.modules.mail.outgoing import MAX_RECIPIENTS

ADDRESS_MAX = 254
NAME_MAX = 200


class DraftPerson(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(default="", max_length=NAME_MAX)
    address: str = Field(min_length=3, max_length=ADDRESS_MAX)


class DraftIn(BaseModel):
    """A new mail (not a reply): To and Cc together at most 50, plain text only."""

    model_config = ConfigDict(extra="forbid")

    to: list[DraftPerson] = Field(default_factory=list, max_length=MAX_RECIPIENTS)
    cc: list[DraftPerson] = Field(default_factory=list, max_length=MAX_RECIPIENTS)
    subject: str = Field(default="", max_length=SUBJECT_MAX)
    text: str = Field(default="", max_length=TEXT_MAX)


class DraftChangeIn(BaseModel):
    """Only the fields named change, at `version`; a failed draft becomes a draft."""

    model_config = ConfigDict(extra="forbid")

    version: int
    to: list[DraftPerson] | None = Field(default=None, max_length=MAX_RECIPIENTS)
    cc: list[DraftPerson] | None = Field(default=None, max_length=MAX_RECIPIENTS)
    subject: str | None = Field(default=None, max_length=SUBJECT_MAX)
    text: str | None = Field(default=None, max_length=TEXT_MAX)


class DraftVersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int


class ReplyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    all: bool = False  # to everyone the mail went to besides its sender
    mail_ref_id: uuid.UUID | None = None  # replying from a ticket made of the mail (task 14)


class DraftPersonOut(BaseModel):
    name: str
    address: str


class DraftOut(BaseModel):
    """`state`: `draft`, `sending` (a send is running: nothing more may be done with it
    until it ends), `sent`, `failed` (surely nothing went out; `last_code` says why),
    `unknown` (it may have gone out: only "Erneut senden" sends it again, or it is
    discarded; also a send whose worker was lost, `draft_models.SEND_STALE`) or
    `discarded`. "Erneut senden" is offered for `unknown` and `failed`. A sent draft's
    `last_code` is `mail.sent_copy_failed` when its copy could not be filed."""

    id: uuid.UUID
    mailbox_id: uuid.UUID
    author_type: str
    author_id: uuid.UUID
    to: list[DraftPersonOut]
    cc: list[DraftPersonOut]
    subject: str
    text: str
    reply: bool  # it answers a mail (`In-Reply-To`)
    mail_ref_id: uuid.UUID | None  # the ticket's ref it was written from (task 14)
    state: str
    sending_at: datetime | None
    ended_at: datetime | None
    last_code: str | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, draft: MailDraft, now: datetime) -> "DraftOut":
        return cls(
            id=draft.id,
            mailbox_id=draft.mailbox_id,
            author_type=draft.author_type,
            author_id=draft.author_id,
            to=_people(draft.to),
            cc=_people(draft.cc),
            subject=draft.subject,
            text=draft.text,
            reply=draft.in_reply_to is not None,
            mail_ref_id=draft.mail_ref_id,
            state=state_at(draft, now).value,
            sending_at=draft.sending_at,
            ended_at=draft.ended_at,
            last_code=draft.last_code,
            version=draft.version,
            created_at=draft.created_at,
            updated_at=draft.updated_at,
        )


def _people(values: list[dict[str, Any]]) -> list[DraftPersonOut]:
    return [DraftPersonOut(name=str(v["name"]), address=str(v["address"])) for v in values]
