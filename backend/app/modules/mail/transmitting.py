"""Handing a draft to its provider (plan M11 decision 15, task 13): `transmit`, with
no transaction open, through the gate (`gate.calling`).

- `Sendable`: what `sending.begin` read under its locks, as plain values (the access,
  the mail and its envelope never in a repr).
- The provider sends to all or nobody: `SendRefused` (surely nothing went out; passing
  causes such as a timeout before the text, `mail.throttled` or `mail.busy` among them:
  the person may send again) is `Refused`; `SendUnknown` and any failure outside the
  provider's contract is `Unknown` (it may have gone). Refused before anything was
  dialled (the gate full, a check of the envelope): `Refused`.
- Sent, the copy is filed when the mailbox says so (`mailbox.file_sent`,
  `provider.file_sent`); its failure is only `mail.sent_copy_failed` on the sent draft.
Each provider call is counted (`metrics.call`, ops `send`, `file_sent`)."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import NamedTuple

from app.modules.mail import gate, metrics
from app.modules.mail.access import MailboxRef
from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.provider import (
    BUSY,
    SEND_REFUSED,
    SENT_COPY_FAILED,
    Access,
    MailFailed,
    SendRefused,
)
from app.modules.mail.providers import provider_for


@dataclass(frozen=True, slots=True)
class Sendable:
    """What a send needs, as plain values read under the locks of `begin`."""

    draft_id: uuid.UUID
    version: int  # the draft's version `begin` left
    ref: MailboxRef
    access: Access = field(repr=False)
    raw: bytes = field(repr=False)
    recipients: tuple[str, ...] = field(repr=False)
    thread: str | None
    file_sent: bool
    began: datetime
    person_id: uuid.UUID | None


class Sent(NamedTuple):
    copy_code: str | None  # `mail.sent_copy_failed` when the copy was refused


class Refused(NamedTuple):
    code: str


class Unknown(NamedTuple):
    code: str


type Outcome = Sent | Refused | Unknown


async def transmit(sendable: Sendable) -> Outcome:
    provider = provider_for(sendable.ref.kind)
    kind = sendable.ref.kind
    try:
        async with gate.calling(sendable.ref.id, sendable.person_id):
            try:
                await provider.send(
                    sendable.access, sendable.raw, sendable.recipients, thread=sendable.thread
                )
            except SendRefused as failed:
                metrics.call(kind, "send", metrics.outcome_of(failed))
                return Refused(failed.code)
            except MailFailed as failed:  # SendUnknown, or outside the contract: may have gone
                metrics.call(kind, "send", metrics.outcome_of(failed))
                return Unknown(failed.code)
            except (MailBusy, ValueError):  # refused before anything was dialled
                metrics.call(kind, "send", "send_refused")
                return Refused(SEND_REFUSED)
            metrics.call(kind, "send", "ok")
            return Sent(await _filed(sendable) if sendable.file_sent else None)
    except MailBusy:  # the gate was full: nothing asked
        metrics.call(kind, "send", "busy")
        return Refused(BUSY)


async def _filed(sendable: Sendable) -> str | None:
    """The sent copy; its failure is a code on the sent draft, never a failed send."""
    provider = provider_for(sendable.ref.kind)
    try:
        await provider.file_sent(sendable.access, sendable.raw)
    except (MailFailed, MailBusy, ValueError):
        metrics.call(sendable.ref.kind, "file_sent", "sent_copy_failed")
        return SENT_COPY_FAILED
    metrics.call(sendable.ref.kind, "file_sent", "ok")
    return None


def word_of(outcome: Outcome) -> str:
    if isinstance(outcome, Sent):
        return "sent"
    return "failed" if isinstance(outcome, Refused) else "unknown"
