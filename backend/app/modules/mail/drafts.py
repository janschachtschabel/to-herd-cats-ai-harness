"""Drafts of a mailbox (plan M11 decision 15, task 13): kept here, never at the provider.

- `create` (a new mail) and `reply` (prefilled from the mail answered,
  `draft_texts.reply_of`; the mail read as the inbox reads it, with `mail.read`,
  counted and with no transaction held while the provider answers) make a draft under
  the mailbox's lock: at most `MAX_OPEN` (200) open ones (draft, failed, sending,
  unknown) a mailbox, else 409 `mail.draft_limit`. Its `Message-ID` is made now, on the
  mailbox's domain; a send and a resend carry it. A mailbox without its address yet
  (a Gmail one before its consent) takes none (409 `mailbox.unavailable`).
- A reply from a ticket made of the mail names the ticket's ref (`mail_ref_id`: a ref
  of a ticket she reads, of this mail of this mailbox, else 404 `mail.ref_not_found`;
  the mail read still has the ref's Message-ID, else 409 `mail.ref_moved`); the draft
  keeps it (`takeover.ticket_ref`, task 14).
- `update` changes the fields named at `version` (409 `mail.draft_version_conflict`
  with `details.current_version`), only of a `draft` or `failed` one (else 409
  `mail.draft_state` with `details.state`); any change raises `version` and makes a
  failed draft a draft again.
- `discard` ends one at `version` that is neither sent nor discarded, never while its
  send is running (`sending`, not stale: 409 `mail.draft_sending`, review R13-2); an
  `unknown` one too (it may have gone out: she gives it up, audited
  `mail.unknown_discarded` with ids only). An ended draft goes 30 days after it ended
  (`core/retention.py`).
- `list`: the mailbox's drafts but the discarded, newest first, paged by id.
- An agent's run (task 19, `agents/toolbox/mail_writing.py`) makes one through
  `create(..., by=, reply=)`: written for the agent (`author_type` `agent`, its run in
  `run_id`), with the run's actor's rights; a reply names its ids (`Replying`, from
  the mail the run read or the ticket's ref) without reading the mailbox.
Rights: `draft_reach.py`. Nothing of a draft's content is audited, logged or put in an
event."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.authorship import Authorship, acting
from app.core.errors import Conflict, ValidationFailed
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.modules.audit.recorder import record
from app.modules.mail import draft_reach
from app.modules.mail import live as mail_live
from app.modules.mail.draft_models import EDITABLE, ENDED, DraftState, MailDraft, state_at
from app.modules.mail.draft_reach import draft_for, mailbox_for
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.draft_schemas import DraftChangeIn, DraftIn, DraftPerson
from app.modules.mail.draft_texts import checked, outgoing, people_of, reply_of, stored
from app.modules.mail.inbox import InboxService
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import InvalidOutgoing, Outgoing, new_message_id
from app.modules.mail.takeover import same_mail, ticket_ref
from app.modules.users.repository import UserRepository

MAX_OPEN = 200
VERSION_CONFLICT = "mail.draft_version_conflict"
STATE = "mail.draft_state"
SENDING = "mail.draft_sending"


def require_version(draft: MailDraft, version: int) -> None:
    if draft.version != version:
        raise Conflict(code=VERSION_CONFLICT, details={"current_version": draft.version})


def wrong_state(draft: MailDraft, now: datetime) -> Conflict:
    return Conflict(code=STATE, details={"state": state_at(draft, now).value})


@dataclass(frozen=True, slots=True)
class Replying:
    """What a new draft answers, named without reading the mailbox (an agent's reply,
    task 19): the mail's `Message-ID` (checked as `compose` writes it) and the ticket's
    ref it was taken over as."""

    in_reply_to: str | None
    mail_ref_id: uuid.UUID | None = None


def _addresses(people: list[DraftPerson]) -> list[Address]:
    return [Address(person.name, person.address) for person in people]


class DraftService:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit

    async def create(
        self,
        actor: Actor,
        mailbox_id: uuid.UUID,
        data: DraftIn,
        *,
        by: Authorship | None = None,
        reply: Replying | None = None,
    ) -> MailDraft:
        """A new mail; `by`: written for an agent's run (task 19), `reply`: what it
        answers (its `References` the one id)."""
        await mailbox_for(self.session, actor, mailbox_id)
        answers = reply.in_reply_to if reply is not None else None
        draft = checked(
            outgoing(
                _addresses(data.to),
                _addresses(data.cc),
                data.subject,
                data.text,
                answers,
                (answers,) if answers else (),
            )
        )
        ref_id = reply.mail_ref_id if reply is not None else None
        return await self._made(actor, mailbox_id, draft, None, ref_id, by=by)

    async def reply(
        self,
        actor: Actor,
        mailbox_id: uuid.UUID,
        remote_id: str,
        *,
        all: bool,
        mail_ref_id: uuid.UUID | None = None,
    ) -> MailDraft:
        await mailbox_for(self.session, actor, mailbox_id)  # 404 before anything is asked
        if mail_ref_id is not None:
            await ticket_ref(self.session, actor, mail_ref_id, mailbox_id, remote_id)
        inbox = InboxService(self.session, self.between)
        mail, thread = await inbox.read_threaded(actor, mailbox_id, remote_id)
        box = await mailbox_for(self.session, actor, mailbox_id)
        if mail_ref_id is not None:
            ref = await ticket_ref(self.session, actor, mail_ref_id, mailbox_id, remote_id)
            same_mail(ref, mail)
        locale = await UserRepository(self.session).locale_of(actor.org_id, actor.principal.id)
        pre = reply_of(mail, box.address or "", all=all, locale=locale)
        draft = outgoing(pre.to, pre.cc, pre.subject, pre.text, pre.in_reply_to, pre.references)
        return await self._made(actor, mailbox_id, draft, thread, mail_ref_id)

    async def _made(
        self,
        actor: Actor,
        mailbox_id: uuid.UUID,
        draft: Outgoing,
        thread: str | None,
        mail_ref_id: uuid.UUID | None = None,
        *,
        by: Authorship | None = None,
    ) -> MailDraft:
        box = await mailbox_for(self.session, actor, mailbox_id, lock=True)
        if box.address is None:
            raise Conflict(code="mailbox.unavailable", details={"state": "needs_reconnect"})
        drafts = DraftRepository(self.session, actor.org_id)
        if await drafts.open_count(box.id) >= MAX_OPEN:
            raise Conflict(code="mail.draft_limit")
        try:
            message_id = new_message_id(box.address.rpartition("@")[2])
        except InvalidOutgoing as refused:
            raise ValidationFailed(code=refused.code) from None
        author = by.principal if by is not None else actor.principal
        row = MailDraft(
            org_id=actor.org_id,
            mailbox_id=box.id,
            author_type=author.type.value,
            author_id=author.id,
            to=stored(draft.to),
            cc=stored(draft.cc),
            subject=draft.subject,
            text=draft.text,
            in_reply_to=draft.in_reply_to,
            references=list(draft.references),
            thread=thread,
            message_id=message_id,
            state=DraftState.DRAFT.value,
            mail_ref_id=mail_ref_id,
            run_id=by.run_id if by is not None else None,
        )
        made = await drafts.add(row)
        who = acting(actor, by)
        owner = box.owner_id if by is not None and by.run_id is not None else None
        await mail_live.draft_changed(
            self.session, actor.org_id, box.id, box.space_id, who, owner_id=owner
        )
        return made

    async def get(self, actor: Actor, draft_id: uuid.UUID) -> MailDraft:
        return (await draft_for(self.session, actor, draft_id))[1]

    async def list(
        self, actor: Actor, mailbox_id: uuid.UUID, params: PageParams
    ) -> Page[MailDraft]:
        await mailbox_for(self.session, actor, mailbox_id)
        before = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await DraftRepository(self.session, actor.org_id).page(
            mailbox_id, before, params.limit + 1
        )
        return id_page(rows, params.limit, lambda row: row.id)

    async def update(self, actor: Actor, draft_id: uuid.UUID, data: DraftChangeIn) -> MailDraft:
        box, draft = await draft_for(self.session, actor, draft_id, lock=True)
        require_version(draft, data.version)
        if draft.state not in EDITABLE:
            raise wrong_state(draft, draft_reach.CLOCK.now())
        to = people_of(draft.to) if data.to is None else tuple(_addresses(data.to))
        cc = people_of(draft.cc) if data.cc is None else tuple(_addresses(data.cc))
        subject = draft.subject if data.subject is None else data.subject
        text = draft.text if data.text is None else data.text
        changed = checked(
            outgoing(to, cc, subject, text, draft.in_reply_to, tuple(draft.references))
        )
        values = {
            "to": stored(changed.to),
            "cc": stored(changed.cc),
            "subject": changed.subject,
            "text": changed.text,
        }
        if all(getattr(draft, name) == value for name, value in values.items()):
            return draft
        for name, value in values.items():
            setattr(draft, name, value)
        draft.state = DraftState.DRAFT.value
        draft.last_code = None
        draft.version += 1
        await self.session.flush()
        await mail_live.draft_changed(self.session, actor.org_id, box.id, box.space_id, actor)
        return draft

    async def discard(self, actor: Actor, draft_id: uuid.UUID, version: int) -> MailDraft:
        box, draft = await draft_for(self.session, actor, draft_id, lock=True)
        require_version(draft, version)
        now = draft_reach.CLOCK.now()
        shown = state_at(draft, now)
        if shown == DraftState.SENDING:
            raise Conflict(code=SENDING)  # its send is running (R13-2)
        if shown in ENDED:
            raise wrong_state(draft, now)
        draft.state = DraftState.DISCARDED.value
        draft.ended_at = now
        draft.version += 1
        await self.session.flush()
        await mail_live.draft_changed(self.session, actor.org_id, box.id, box.space_id, actor)
        if shown == DraftState.UNKNOWN:  # it may have gone out: she gives it up (R13-2)
            details = {"mailbox_id": str(draft.mailbox_id), "state": shown.value}
            await record(
                self.session, actor, "mail.unknown_discarded", "mail_draft", draft.id, details
            )
        return draft
