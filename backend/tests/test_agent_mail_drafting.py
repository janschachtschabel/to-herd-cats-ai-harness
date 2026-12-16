"""Plan M11 task 19: where `draft_mail` writes (decision 19's writing part), called as a
run's step: the per-run cap, the run's write scope, the leak rule, the personal mark,
replies to a ticket made of a mail, the list of mailboxes she may write from, and
that those ids read nothing (J6)."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.modules.agents.personal_mark import ReleaseFirst
from app.modules.agents.toolbox import mail_reading
from app.modules.agents.toolbox.mail_reading import SearchMailArgs, prepare_search
from app.modules.agents.toolbox.mail_send_tool import SendMailArgs, prepare_send
from app.modules.agents.toolbox.mail_writing import (
    DRAFTS_EXHAUSTED,
    NOT_FOUND,
    DraftMailArgs,
    draft_mail,
)
from app.modules.agents.toolbox.writing import DRAFTS, LEAKS
from app.modules.mail.ref_models import MailRef, identity_hash
from app.modules.spaces.models import SpaceKind
from app.runtime.loop import ToolResult
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    BERTA,
    _mail_stubs,
    drafts,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    team_box,
)
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.test_run_scope_places import channel_in

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]

ORIGINAL = "<anfrage-77@kunde.example>"


def args(mailbox: object = None, **fields: Any) -> DraftMailArgs:
    body: dict[str, Any] = {"to": [BERTA], "subject": "Re: Anfrage", "text": "Gern."}
    if mailbox is not None:
        body["mailbox_id"] = str(mailbox)
    return DraftMailArgs.model_validate({**body, **fields})


async def mail_ticket(
    m: MailBench, space_id: uuid.UUID, mailbox_id: object, *, message_id: str | None = ORIGINAL
) -> dict[str, Any]:
    """A ticket of the space made of a mail of the mailbox (its `mail_ref`)."""
    ticket = await new_ticket(m.bench.people.bob, space_id, "Anfrage")
    remote = "7-42"
    m.bench.session.add(
        MailRef(
            org_id=m.bench.agent.org_id,
            mailbox_id=uuid.UUID(str(mailbox_id)) if mailbox_id else None,
            remote_id=remote,
            message_id=message_id,
            message_id_hash=identity_hash(message_id, remote),
            space_id=space_id,
            ticket_id=uuid.UUID(ticket["id"]),
        )
    )
    await m.bench.session.flush()
    return ticket


def saved(result: ToolResult) -> str:
    assert not result.failed and result.text.startswith("Draft saved"), result.text
    return result.text.split("draft id=")[1].split()[0]


async def test_a_run_drafts_at_most_ten(mail_bench: MailBench) -> None:
    m = mail_bench
    ctx = await m.ctx()
    for _ in range(10):
        saved(await draft_mail(ctx, args(m.id)))
    eleventh = await draft_mail(ctx, args(m.id))
    assert eleventh.failed and eleventh.text == DRAFTS_EXHAUSTED
    assert len(await drafts(m)) == 10
    other = await m.ctx()  # another run drafts again
    saved(await draft_mail(other, args(m.id)))


async def test_a_run_drafts_only_within_its_write_scope(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    _, box = await team_box(m, make_space)
    users = m.bench.people.users
    elsewhere = await make_space(SpaceKind.TEAM, members=[(users["alice"], SpaceRole.EDITOR)])
    await m.bench.join(elsewhere, SpaceRole.EDITOR)
    in_channel = await m.ctx((await channel_in(m.bench, elsewhere)).id)
    refused = await draft_mail(in_channel, args(box["id"]))
    assert refused.failed and refused.text == NOT_FOUND
    # Alone with her, the team mailbox is hers to write to.
    saved(await draft_mail(await m.ctx(), args(box["id"])))
    assert [d.mailbox_id for d in await drafts(m)] == [uuid.UUID(box["id"])]


async def test_a_viewer_drafts_nothing_into_a_team_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    _, box = await team_box(m, make_space, alice=SpaceRole.VIEWER)
    refused = await draft_mail(await m.ctx(), args(box["id"]))
    assert refused.failed and refused.text == NOT_FOUND and await drafts(m) == []


async def test_what_a_run_read_elsewhere_is_not_drafted_into_a_team_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    _, box = await team_box(m, make_space)
    users = m.bench.people.users
    private = await make_space(SpaceKind.TEAM, members=[(users["alice"], SpaceRole.EDITOR)])
    ctx = await m.ctx()
    ctx.reads.spaces.add(private.id)
    refused = await draft_mail(ctx, args(box["id"]))
    assert refused.failed and refused.text == LEAKS and await drafts(m) == []
    saved(await draft_mail(ctx, args(m.id)))  # her own: only she reads it


async def test_a_marked_run_drafts_only_into_the_askers_own_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    _, box = await team_box(m, make_space)
    ctx = await m.ctx()
    ctx.reads.personal = True
    saved(await draft_mail(ctx, args(m.id)))
    with pytest.raises(ReleaseFirst):  # the team's: only after her release
        await draft_mail(ctx, args(box["id"]))
    assert [d.mailbox_id for d in await drafts(m)] == [uuid.UUID(m.id)]


async def test_a_reply_to_a_ticket_from_mail_carries_its_message_id_without_reading_the_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space, box = await team_box(m, make_space)
    ticket = await mail_ticket(m, space.id, box["id"])
    commands = len(m.imap.state.commands())
    result = await draft_mail(await m.ctx(), args(box["id"], reply_to_ticket=ticket["key"]))
    saved(result)
    (draft,) = await drafts(m)
    ref = await m.bench.session.scalar(
        select(MailRef).where(MailRef.ticket_id == uuid.UUID(ticket["id"]))
    )
    assert ref is not None
    assert draft.in_reply_to == ORIGINAL and draft.references == [ORIGINAL]
    assert draft.mail_ref_id == ref.id
    assert len(m.imap.state.commands()) == commands  # the mailbox was not asked


async def test_a_run_replies_to_a_ticket_from_mail_without_being_given_a_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space, box = await team_box(m, make_space)
    ticket = await mail_ticket(m, space.id, box["id"])
    result = await draft_mail(await m.ctx(), args(reply_to_ticket=ticket["key"]))
    saved(result)
    (draft,) = await drafts(m)
    assert draft.mailbox_id == uuid.UUID(box["id"])
    assert box["id"] not in result.text and box["address"] not in result.text


async def test_a_reply_names_another_mailbox_or_a_ticket_without_origin_is_a_tool_error(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space, box = await team_box(m, make_space)
    ticket = await mail_ticket(m, space.id, box["id"])
    ctx = await m.ctx()
    other = await draft_mail(ctx, args(m.id, reply_to_ticket=ticket["key"]))
    assert other.failed and other.text == "Refused (mail.mailbox_mismatch)."
    plain = await new_ticket(m.bench.people.bob, space.id, "Ohne Mail")
    none = await draft_mail(ctx, args(reply_to_ticket=plain["key"]))
    assert none.failed and none.text == "Refused (mail.no_origin)."
    gone = await mail_ticket(m, space.id, None)  # its mailbox gone (`SET NULL`)
    left = await draft_mail(ctx, args(reply_to_ticket=gone["key"]))
    assert left.failed and left.text == "Refused (mail.no_origin)."
    unseen = await draft_mail(ctx, args(reply_to_ticket="HC-999999"))
    assert unseen.failed and unseen.text == NOT_FOUND
    assert await drafts(m) == []


async def test_draft_mail_without_a_mailbox_lists_what_she_may_send_from_by_id_and_label_only(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    _, box = await team_box(m, make_space)
    ctx = await m.ctx()
    listed = await draft_mail(ctx, args())
    assert listed.failed and f"mailbox id={m.id}" in listed.text
    assert f"mailbox id={box['id']}" in listed.text
    assert box["address"] not in listed.text or box["label"] == box["address"]
    assert ctx.reads.personal is True  # her own label may be her address (R18-3)
    assert await drafts(m) == []


async def test_an_id_from_sendable_reads_nothing(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    _, box = await team_box(m, make_space)
    ctx = await m.ctx()
    found = await prepare_search(ctx, SearchMailArgs(mailbox_id=box["id"], query="Rechnung"))
    assert isinstance(found, ToolResult) and found.text == mail_reading.NOT_FOUND
    assert m.searches() == 0


async def test_after_a_draft_was_read_nothing_is_drafted_or_sent(mail_bench: MailBench) -> None:
    """Review M6 2, finding 1 (`test_drafts_every_write_tool`): a mail goes to people
    outside the space's editors, so a run that read a draft writes none, sends none."""
    m = mail_bench
    draft_id = saved(await draft_mail(await m.ctx(), args(m.id)))
    ctx = await m.ctx()
    ctx.reads.drafts.add(uuid.uuid4())
    assert (await draft_mail(ctx, args(m.id))).text == DRAFTS
    refused = await prepare_send(ctx, SendMailArgs.model_validate({"draft_id": draft_id}))
    assert isinstance(refused, ToolResult) and refused.text == DRAFTS
    assert len(await drafts(m)) == 1
