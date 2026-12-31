"""Sending a draft once (plan M11 decision 15, I7, task 13): three steps, so nothing is
sent from inside a transaction and nothing is sent twice on its own.

- `begin` (one transaction, the caller commits): the mailbox's row locked, then the
  draft's (lock order 3). With `by`, a person sending: her right (`draft_reach`);
  without (a released run's send, task 19) none is judged here. A named
  `route_version` (what a release bound) no longer the mailbox's is `Stale` (409
  `mail.draft_stale`): a new server or access since, nothing goes out. Then the state
  (`draft` or `failed`; a resend `unknown`, `failed` or a stale `sending` one, never
  while a send is running, review R13-1; else 409 `mail.draft_state`), the
  `version` (409 `mail.draft_version_conflict`), a usable mailbox and its access as
  they stand under the lock (409 `mailbox.unavailable`), its backoff (503), the mail
  composed from the mailbox's address alone (422 with the field's code; no recipient
  422 `mail.recipients_missing`), the limits (`HERD_MAIL_SEND_PER_DAY` in 24 hours
  counted over `mail_send_attempt`, one row per send begun, unknown outcomes and
  resends too, review R13-3, and `SEND_LIMIT` in
  `SEND_WINDOW` by `RateLimiter` `long:mail-send:<mailbox>` at the wall time; else 429
  `mail.send_limited` with `Retry-After`, counted `limited`). The draft turns
  `sending` (`sending_at` now, `version` + 1) and the attempt is written: committed
  before anything is sent.
- `transmit` (`transmitting.py`, no transaction, through the gate): `Sent`, `Refused`
  (surely nothing went out) or `Unknown` (it may have gone); the sent copy.
- `finish` (`sending_finish.py`, one transaction): the provider's answer for the
  mailbox first, then the draft (`sent`, `failed` or `unknown`) while it is still
  `sending` at `begin`'s version and not stale. An `unknown` one may have gone: nobody
  sends it again on their own; `resend` is an explicit act with the same `Message-ID`.
`begin` with `unasked` (an agent's send nobody released) also asks, on the locked row,
whether the mailbox is still open to it and its addresses got few enough such mails
(`unasked.within`; `Stale` else), and the mail says that a machine
sent it. Counted after the commit: `herd_mail_sends_total{outcome}`. Nothing of the mail goes
into a log, the audit or a metric (I1)."""

import math
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.authorship import Authorship
from app.core.clock import Clock, WallClock
from app.core.config import get_settings
from app.core.errors import Conflict, NotFound, RateLimited, ValidationFailed
from app.core.ratelimit import LONG, RateLimiter
from app.modules.mail import ai_switch, backoff, draft_reach, metrics
from app.modules.mail.access import USABLE, connector_of, of_mailbox, ref_of
from app.modules.mail.attempt_repository import AttemptRepository
from app.modules.mail.draft_models import EDITABLE, RESENDABLE, DraftState, MailDraft, stale
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.draft_texts import outgoing, people_of
from app.modules.mail.drafts import require_version, wrong_state
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import InvalidOutgoing, compose, envelope
from app.modules.mail.models import Mailbox
from app.modules.mail.provider import (
    Access,
)
from app.modules.mail.providers import PROVIDERS
from app.modules.mail.repository import MailboxRepository
from app.modules.mail.sending_finish import announce
from app.modules.mail.sending_finish import finish as finish  # re-exported: `sending.finish`
from app.modules.mail.transmitting import Sendable, transmit, word_of
from app.modules.mail.unasked import within

SEND_LIMIT = 10
SEND_WINDOW = timedelta(minutes=10)
DAY = timedelta(hours=24)
LIMITED = "mail.send_limited"
STALE = "mail.draft_stale"
MISSING = "mail.recipients_missing"
LIMIT_CLOCK: Clock = WallClock()  # rate limits go by the wall time


class Stale(Conflict):
    status_code = 409
    code = STALE


async def begin(
    session: AsyncSession,
    org_id: uuid.UUID,
    draft_id: uuid.UUID,
    version: int,
    *,
    by: Actor | None,
    route_version: int | None = None,
    again: bool = False,
    run: Authorship | None = None,
    unasked: bool = False,
) -> Sendable:
    box, draft = await _locked(session, org_id, draft_id, by)
    if route_version is not None and route_version != box.route_version:
        raise Stale()
    if unasked and not ai_switch.open_to_agents(box):  # closed since it was judged
        raise Stale()
    now = draft_reach.CLOCK.now()
    if not _may_begin(draft, now, again=again):
        raise wrong_state(draft, now)
    require_version(draft, version)
    if unasked and not await within(session, org_id, draft, now):  # others sent meanwhile
        raise Stale()
    given = await _access(session, box)
    await backoff.before_call(session, box.id, now)
    raw, recipients = _composed(draft, box, now, unasked)
    await _limits(session, org_id, box.id, now)
    draft.state = DraftState.SENDING.value
    draft.sending_at = now
    draft.last_code = None
    draft.version += 1
    await AttemptRepository(session, org_id).add(box.id, now)
    await announce(session, org_id, ref_of(box), by, run)
    person = by.principal.id if by is not None else None
    return Sendable(
        draft.id,
        draft.version,
        ref_of(box),
        given,
        raw,
        recipients,
        draft.thread,
        box.file_sent,
        now,
        person,
    )


def _may_begin(draft: MailDraft, now: datetime, *, again: bool) -> bool:
    """A send from `draft` or `failed`; a resend from `unknown` or `failed`, or from a
    `sending` one no send can still be running for (R13-1)."""
    if not again:
        return draft.state in EDITABLE
    return draft.state in RESENDABLE or stale(draft, now)


async def _locked(
    session: AsyncSession, org_id: uuid.UUID, draft_id: uuid.UUID, by: Actor | None
) -> tuple[Mailbox, MailDraft]:
    if by is not None:
        return await draft_reach.draft_for(session, by, draft_id, lock=True)
    drafts = DraftRepository(session, org_id)
    found = await drafts.get(draft_id)
    box = (
        None
        if found is None
        else await MailboxRepository(session, org_id).get(found.mailbox_id, lock=True)
    )
    draft = None if box is None else await drafts.get(draft_id, lock=True)
    if box is None or draft is None:
        raise NotFound(code=draft_reach.NOT_FOUND)
    return box, draft


async def _access(session: AsyncSession, box: Mailbox) -> Access:
    state = box.shown_state
    if state not in USABLE:
        raise Conflict(code="mailbox.unavailable", details={"state": state.value})
    if box.kind not in PROVIDERS:
        raise Conflict(code="mailbox.provider_unavailable")
    connector = await connector_of(session, box)
    if connector is None:
        raise Conflict(code="mailbox.unavailable", details={"state": "needs_reconnect"})
    return await of_mailbox(session, box, connector)


def _composed(
    draft: MailDraft, box: Mailbox, now: datetime, unasked: bool
) -> tuple[bytes, tuple[str, ...]]:
    """The mail from the mailbox's address alone (decision 15) and its envelope."""
    to, cc = people_of(draft.to), people_of(draft.cc)
    if not to and not cc:
        raise ValidationFailed(code=MISSING)
    mail = outgoing(to, cc, draft.subject, draft.text, draft.in_reply_to, draft.references)
    assert box.address is not None  # a usable mailbox has its address
    try:
        sender = Address("", box.address)
        raw = compose(mail, sender=sender, message_id=draft.message_id, now=now, unasked=unasked)
        return raw, tuple(envelope((*to, *cc)))
    except InvalidOutgoing as refused:
        raise ValidationFailed(code=refused.code) from None


async def _limits(
    session: AsyncSession, org_id: uuid.UUID, mailbox_id: uuid.UUID, now: datetime
) -> None:
    """Judged under the mailbox's lock: two sends never both pass the day's count."""
    count, oldest = await AttemptRepository(session, org_id).since(mailbox_id, now - DAY)
    if count >= get_settings().mail_send_per_day:
        wait = (oldest + DAY - now).total_seconds() if oldest is not None else 60
        _refuse(max(1, math.ceil(wait)))
    limiter = RateLimiter(session, limit=SEND_LIMIT, window=SEND_WINDOW)
    key = f"{LONG}mail-send:{mailbox_id}"
    wall = LIMIT_CLOCK.now()
    if await limiter.admit(key, wall) is None:
        _refuse(await limiter.retry_after(key, wall))


def _refuse(retry_after: int) -> None:
    metrics.sent("limited")
    refused = RateLimited(code=LIMITED)
    refused.retry_after = retry_after
    raise refused


async def send(
    session: AsyncSession,
    actor: Actor,
    draft_id: uuid.UUID,
    version: int,
    *,
    between: Callable[[], Awaitable[None]] | None = None,
    again: bool = False,
) -> MailDraft:
    """`begin`, commit, `transmit`, `finish`, commit: a person's "Senden" (or, with
    `again`, "Erneut senden" of an `unknown` or `failed` draft)."""
    commit = between or session.commit
    sendable = await begin(session, actor.org_id, draft_id, version, by=actor, again=again)
    await commit()
    outcome = await transmit(sendable)
    draft = await finish(session, actor.org_id, sendable, outcome, by=actor)
    await commit()
    metrics.sent(word_of(outcome))
    if draft is None:
        raise NotFound(code=draft_reach.NOT_FOUND)
    return draft


async def resend(
    session: AsyncSession,
    actor: Actor,
    draft_id: uuid.UUID,
    version: int,
    *,
    between: Callable[[], Awaitable[None]] | None = None,
) -> MailDraft:
    return await send(session, actor, draft_id, version, between=between, again=True)
