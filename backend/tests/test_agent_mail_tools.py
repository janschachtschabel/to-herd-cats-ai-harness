"""Plan M11 task 18, decision 19 (reading part), J6, J7: an agent's run reads mail only
from the asking person's own personal mailbox that she opened to her agents
(`mailbox.ai_access`), alone with her or in her own automation, while her personal
space's policy admits the run's data location. A team mailbox never exists for a run.
Real runs: `test_agent_mail_runs.py`; the private path:
`test_private_path_mail_agents.py`."""

import uuid

from app.core.permissions import SpaceRole
from app.modules.agents.toolbox import mail_reading
from app.modules.ai.models import AiPolicy
from app.modules.mail import agent_access
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.repository import SpaceRepository
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import use
from tests.factories_agent_mail import (
    STRANGER,
    SUBJECT,
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    set_ai_access,
    stranger_mail,
)
from tests.factories_mailboxes import connect_imap
from tests.factories_spaces import MakeSpace
from tests.test_run_scope_places import channel_in

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def _personal(m: MailBench) -> Space:
    alice = m.bench.people.users["alice"]
    found = await SpaceRepository(m.bench.session).get_personal(alice.org_id, alice.id)
    assert found is not None
    return found


async def _read(m: MailBench, ctx: object, remote_id: str | None = None) -> object:
    return await use(ctx, "read_mail", mailbox_id=m.id, remote_id=remote_id or m.remote_id)  # type: ignore[arg-type]


async def test_alone_with_her_the_run_reads_her_mail_and_is_marked_three_ways(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    ctx = await m.ctx()
    found = await use(ctx, "search_mail", query="Rechnung")
    assert not found.failed and SUBJECT in found.text and m.remote_id in found.text
    assert found.text.startswith(mail_reading.OWN)
    read = await use(ctx, "read_mail", mailbox_id=m.id, remote_id=m.remote_id)
    assert not read.failed and STRANGER in read.text and "message_id: <fremd-1@" in read.text
    assert read.source == "mail"
    assert ctx.reads.personal and ctx.reads.outside
    assert ctx.reads.own_spaces == {(await _personal(m)).id} and ctx.reads.spaces == set()


async def test_no_tool_reads_a_team_mailbox(mail_bench: MailBench, make_space: MakeSpace) -> None:
    """J6: a space's mailbox is never a run's, whatever the switch or the place."""
    m = mail_bench
    alice = m.bench.people.alice
    user = m.bench.people.users["alice"]
    space = await make_space(SpaceKind.TEAM, "Team Post", members=[(user, SpaceRole.MODERATOR)])
    await m.bench.join(space, SpaceRole.EDITOR)
    team = await connect_imap(alice, m.stubs, space_id=space.id)
    r = await alice.patch(
        f"/api/mailboxes/{team['id']}", json={"ai_access": True, "version": team["version"]}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "mailbox.ai_access_personal_only"
    channel = await channel_in(m.bench, space)
    for ctx in (
        await m.ctx(),
        await ctx_in(m.bench, channel.id),
        await m.own_automation(channel.id),
    ):
        mail = await agent_access.for_call(
            ctx.session, ctx.actor, ctx.location, own_person=ctx.run.user_id
        )
        assert uuid.UUID(team["id"]) not in {b.mailbox_id for b in await mail.mailboxes()}
        assert await mail.find(uuid.UUID(team["id"])) is None
        for name, args in (
            ("search_mail", {"mailbox_id": team["id"], "query": "Rechnung"}),
            ("read_mail", {"mailbox_id": team["id"], "remote_id": m.remote_id}),
        ):
            result = await use(ctx, name, **args)
            assert (result.text, result.failed) == (mail_reading.NOT_FOUND, True)
    assert m.searches() == 0


async def test_a_mailbox_without_ai_access_does_not_exist_for_agents(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    await set_ai_access(m.bench.people.alice, m.box, False)
    ctx = await m.ctx()
    unknown = await use(ctx, "read_mail", mailbox_id=str(uuid.uuid4()), remote_id=m.remote_id)
    read = await _read(m, ctx)
    assert (
        (read.text, read.failed)
        == (unknown.text, unknown.failed)
        == (  # type: ignore[attr-defined]
            mail_reading.NOT_FOUND,
            True,
        )
    )
    found = await use(ctx, "search_mail", query="Rechnung")
    assert found.text == mail_reading.NONE_OPEN
    assert m.searches() == 0 and not ctx.reads.personal and not ctx.reads.outside


async def test_only_alone_with_her_or_in_her_own_automation(mail_bench: MailBench) -> None:
    m = mail_bench
    channel = await channel_in(m.bench, await _personal(m))
    for ctx in (await ctx_in(m.bench, channel.id),):  # a place where others may read
        assert (await _read(m, ctx)).text == mail_reading.NOT_FOUND  # type: ignore[attr-defined]
        assert not ctx.reads.personal
    mine = await m.own_automation(channel.id)
    assert STRANGER in (await _read(m, mine)).text  # type: ignore[attr-defined]
    assert mine.reads.personal and mine.reads.outside


async def test_another_persons_run_never_reads_her_mailbox(mail_bench: MailBench) -> None:
    m = mail_bench
    bobs_dm = await ctx_in(m.bench, None, who="bob")  # bob in alice's DM: not alone with him
    assert (await _read(m, bobs_dm)).text == mail_reading.NOT_FOUND  # type: ignore[attr-defined]
    space = await _personal(m)
    channel = await channel_in(m.bench, space)
    bobs = await m.own_automation(channel.id, who="bob")
    assert (await _read(m, bobs)).text == mail_reading.NOT_FOUND  # type: ignore[attr-defined]
    found = await use(bobs, "search_mail", query="Rechnung")
    assert found.text == mail_reading.NONE_OPEN and m.searches() == 0


async def test_her_personal_spaces_policy_decides(mail_bench: MailBench) -> None:
    m = mail_bench
    space = await _personal(m)
    space.ai_policy = AiPolicy.NONE
    await m.bench.session.flush()
    ctx = await m.ctx()
    assert (await _read(m, ctx)).text == mail_reading.NOT_FOUND  # type: ignore[attr-defined]
    space.ai_policy = AiPolicy.RESTRICTED
    space.allowed_locations = ["eu"]
    await m.bench.session.flush()
    assert (await _read(m, await m.ctx())).text == mail_reading.NOT_FOUND  # type: ignore[attr-defined]
    await m.bench.locate("eu")
    assert STRANGER in (await _read(m, await m.ctx())).text  # type: ignore[attr-defined]


async def test_a_long_mail_reaches_the_model_in_parts(mail_bench: MailBench) -> None:
    m = mail_bench
    remote_id = m.put(stranger_mail(body="Absatz " * 12_000, mid="<lang@example.test>"))
    ctx = await m.ctx()
    first = await _read(m, ctx, remote_id)
    assert "part: 1 of " in first.text and "part=2" in first.text  # type: ignore[attr-defined]
    last = await use(ctx, "read_mail", mailbox_id=m.id, remote_id=remote_id, part=10)
    assert last.failed and last.text.startswith("The mail has ")


async def test_errors_reach_the_model_as_codes(mail_bench: MailBench) -> None:
    m = mail_bench
    ctx = await m.ctx()
    missing = await _read(m, ctx, m.remote_id.rsplit("-", 1)[0] + "-999")
    assert missing.failed and missing.text.startswith("Refused: mail.")  # type: ignore[attr-defined]
    assert not ctx.reads.outside  # nothing was read


async def test_the_switch_belongs_to_her_alone(mail_bench: MailBench) -> None:
    m = mail_bench
    r = await m.bench.people.admin.patch(
        f"/api/mailboxes/{m.id}", json={"ai_access": False, "version": m.box["version"]}
    )
    assert r.status_code == 404


async def test_without_a_query_the_newest_mails_are_listed(mail_bench: MailBench) -> None:
    m = mail_bench
    m.put(stranger_mail("Zweite Mail", mid="<fremd-2@example.org>"))
    before, ctx = m.searches, await m.ctx()
    found = await use(ctx, "search_mail")
    assert not found.failed and m.searches == before
    assert found.text.index("Zweite Mail") < found.text.index(SUBJECT)
    assert ctx.reads.personal and ctx.reads.outside
