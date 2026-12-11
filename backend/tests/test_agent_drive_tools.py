"""Plan M11 task 17, decision 21: an agent's run lists the Drive links of a ticket, a
page or a space, searches the linked folders and reads a linked file's text. What
exists for a run is one rule (`drive/agent_access.py`): links its actor reads, in a
space whose AI policy admits the run's data location, that no lock reaches. A space's
connection serves what was linked through it; the asking person's own connection only
where the run works for her alone (her DM with the agent, her own automation), and
what it reads marks the run. The tools in real runs: `test_outside_step.py`; the
private path: `test_private_path_drive_agents.py`."""

import dataclasses
import uuid

from sqlalchemy import update

from app.modules.agents.toolbox import drive_read_tool, drive_search_tool
from app.modules.agents.toolbox.base import ToolContext
from app.modules.agents.toolbox.drive_tools import NOT_FOUND, OWN
from app.modules.ai.models import AiPolicy
from app.modules.spaces.repository import SpaceRepository
from app.modules.wiki.models import Page
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import (
    IN_TEXT,
    MINE_TEXT,
    DriveBench,
    asked_google,
    attach,
    drive_bench,
    use,
)
from tests.factories_drive import REPORT_NAME, linked_file
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_wiki import new_page, publish
from tests.support.oauth_stub import OAuthStub
from tests.test_run_scope_places import channel_in

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_bench",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]

TITLES = ("d-team name", "Gehalt.txt", REPORT_NAME, "f-in name")


async def in_channel(d: DriveBench, who: str = "alice") -> ToolContext:
    """A run in a channel of the space (one channel per test)."""
    if d.channel is None:
        d.channel = (await channel_in(d.bench, d.files.space)).id
    return await ctx_in(d.bench, d.channel, who=who)


async def own_automation(d: DriveBench, who: str = "alice") -> ToolContext:
    ctx = await in_channel(d, who)
    return dataclasses.replace(ctx, run=dataclasses.replace(ctx.run, own_automation=True))


def tokens_used(d: DriveBench) -> set[str]:
    return {
        r.headers.get("authorization", "").removeprefix("Bearer ") for r in d.stub.state.requests()
    }


async def _policy(d: DriveBench, policy: AiPolicy, locations: list[str] | None = None) -> None:
    space = d.files.space
    space.ai_policy = policy
    space.allowed_locations = locations or []
    await d.bench.session.flush()


async def test_in_a_none_space_an_agent_sees_no_link_and_no_title(drive_bench: DriveBench) -> None:
    """Acceptance (a), second part."""
    d = drive_bench
    ctx = await ctx_in(d.bench)
    listed = await use(ctx, "list_drive_links", ticket=d.ticket)
    assert "d-team name" in listed.text and "Gehalt.txt" in listed.text
    ticket = await use(ctx, "read_ticket", key=d.ticket)
    assert not any(t in ticket.text for t in TITLES)  # read_ticket never names links
    await _policy(d, AiPolicy.NONE)
    before = asked_google(d.stub)
    ctx = await ctx_in(d.bench)
    unknown = await use(ctx, "list_drive_links", ticket="HC-99999")
    listed = await use(ctx, "list_drive_links", ticket=d.ticket)
    assert (listed.text, listed.failed) == (unknown.text, unknown.failed) == (NOT_FOUND, True)
    space = await use(ctx, "list_drive_links", space_id=str(d.files.space.id))
    assert space.text == NOT_FOUND
    unknown_read = await use(ctx, "read_drive_file", link_id=str(uuid.uuid4()))
    for link_id, file_id in ((d.folder["id"], "f-in"), (d.mine["id"], None)):
        args = {"link_id": link_id, **({"file_id": file_id} if file_id else {})}
        read = await use(ctx, "read_drive_file", **args)
        assert (read.text, read.failed) == (unknown_read.text, True)
    found = await use(ctx, "search_drive", query="Protokoll")
    assert found.text == drive_search_tool.NOTHING_LINKED
    ticket = await use(ctx, "read_ticket", key=d.ticket)
    texts = [listed.text, space.text, read.text, found.text, ticket.text]
    assert not any(t in text for t in TITLES for text in texts)
    assert asked_google(d.stub) == before  # Google was never asked


async def test_a_restricted_space_follows_the_runs_data_location(drive_bench: DriveBench) -> None:
    d = drive_bench
    await _policy(d, AiPolicy.RESTRICTED, ["eu"])
    ctx = await ctx_in(d.bench)  # the connection says `external`
    assert (await use(ctx, "list_drive_links", ticket=d.ticket)).text == NOT_FOUND
    await d.bench.locate("eu")
    ctx = await ctx_in(d.bench)
    assert "d-team name" in (await use(ctx, "list_drive_links", ticket=d.ticket)).text
    read = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert IN_TEXT.decode() in read.text


async def test_a_locked_link_locks_the_file_on_every_link(drive_bench: DriveBench) -> None:
    d = drive_bench
    people, space = d.bench.people, d.files.space
    alone = await attach(people.bob, d.files, d.files.space_account, "f-in", space=space.id)
    ctx = await ctx_in(d.bench)
    assert IN_TEXT.decode() in (await use(ctx, "read_drive_file", link_id=alone["id"])).text
    r = await people.bob.patch(
        f"/api/drive/links/{alone['id']}", json={"no_ai": True, "version": 1}
    )
    assert r.status_code == 200, r.text
    ctx = await ctx_in(d.bench)
    assert (await use(ctx, "list_drive_links", space_id=str(space.id))).text == NOT_FOUND
    through = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert through.text == NOT_FOUND  # the same file below the folder: locked too
    found = await use(ctx, "search_drive", query="Protokoll")
    assert found.text == drive_search_tool.NO_HITS and "f-in" not in found.text
    deep = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-deep")
    assert "Tiefer Plan" in deep.text  # the rest of the folder stays readable
    # The folder locked: every file below it, on any link, is locked too.
    r = await people.bob.patch(
        f"/api/drive/links/{alone['id']}", json={"no_ai": False, "version": 2}
    )
    assert r.status_code == 200, r.text
    folder = d.folder
    r = await people.bob.patch(
        f"/api/drive/links/{folder['id']}", json={"no_ai": True, "version": folder["version"]}
    )
    assert r.status_code == 200, r.text
    ctx = await ctx_in(d.bench)
    assert (await use(ctx, "read_drive_file", link_id=alone["id"])).text == NOT_FOUND
    assert "d-team name" not in (await use(ctx, "list_drive_links", ticket=d.ticket)).text


async def test_a_link_on_a_locked_page_is_locked(drive_bench: DriveBench) -> None:
    d = drive_bench
    people, space = d.bench.people, d.files.space
    page = await publish(people.alice, await new_page(people.alice, space.id, "Notizen"))
    await attach(people.bob, d.files, d.files.space_account, "f-in", page=page["id"])
    ctx = await ctx_in(d.bench)
    assert "f-in name" in (await use(ctx, "list_drive_links", page_id=page["id"])).text
    page_id = uuid.UUID(page["id"])
    await d.bench.session.execute(update(Page).where(Page.id == page_id).values(no_ai=True))
    ctx = await ctx_in(d.bench)
    assert (await use(ctx, "list_drive_links", page_id=page["id"])).text == NOT_FOUND
    through = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert through.text == NOT_FOUND


async def test_a_run_reads_through_the_space_account_within_the_askers_rights_and_notes_the_space(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    ctx = await in_channel(d)
    read = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert IN_TEXT.decode() in read.text and not read.failed
    assert read.spaces == frozenset({d.files.space.id})
    assert ctx.reads.spaces == {d.files.space.id}
    assert not ctx.reads.personal and ctx.reads.own_spaces == set()
    assert tokens_used(d) == {d.files.space_token}
    # A person outside the space reads nothing through it, an admin's power neither.
    for who in ("gast", "admin"):
        other = await in_channel(d, who)
        again = await use(other, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
        assert again.text == NOT_FOUND


async def test_my_own_account_is_used_only_alone_with_me_or_in_my_automation_and_marks_the_run(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    channel = await in_channel(d)
    refused = await use(channel, "read_drive_file", link_id=d.mine["id"])
    assert refused.text == drive_read_tool.NO_ACCESS and refused.failed
    assert not channel.reads.personal and d.files.alice_token not in tokens_used(d)
    for ctx in (await ctx_in(d.bench), await own_automation(d)):
        read = await use(ctx, "read_drive_file", link_id=d.mine["id"])
        assert MINE_TEXT.decode() in read.text and read.text.startswith(OWN)
        assert ctx.reads.personal is True
    assert d.files.alice_token in tokens_used(d)


async def test_reading_through_my_account_notes_the_links_space_as_own(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    ctx = await ctx_in(d.bench)
    read = await use(ctx, "read_drive_file", link_id=d.mine["id"])
    alice = d.bench.people.users["alice"]
    personal = await SpaceRepository(d.bench.session).get_personal(alice.org_id, alice.id)
    assert personal is not None
    assert ctx.reads.own_spaces == {d.files.space.id, personal.id}
    assert ctx.reads.spaces == set() and read.spaces == frozenset()


async def test_another_persons_automation_never_uses_my_account(drive_bench: DriveBench) -> None:
    d = drive_bench
    ctx = await own_automation(d, "bob")  # bob's own automation: his things only
    read = await use(ctx, "read_drive_file", link_id=d.mine["id"])
    assert read.text == drive_read_tool.NO_ACCESS
    assert d.files.alice_token not in tokens_used(d) and not ctx.reads.personal


async def test_a_pdf_is_conversion_unavailable_for_agents_too(drive_bench: DriveBench) -> None:
    d = drive_bench
    ctx = await ctx_in(d.bench)
    before = asked_google(d.stub)
    read = await use(ctx, "read_drive_file", link_id=d.files.link["id"])
    assert read.text == "Refused: drive.conversion_unavailable" and read.failed
    assert asked_google(d.stub) == before  # judged by the stored type, before Google
    # A file below a folder whose type Google names only then.
    d.stub.state.add("f-scan", "Scan.pdf", mime="application/pdf", parents=["d-team"])
    d.stub.state.only["f-scan"] = {d.files.space_token}
    below = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-scan")
    assert below.text == "Refused: drive.conversion_unavailable"


async def test_errors_reach_the_model_as_codes(
    drive_bench: DriveBench, oauth_stub: OAuthStub
) -> None:
    d = drive_bench
    ctx = await ctx_in(d.bench)
    d.stub.state.fail(503, "backendError")
    read = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert read.failed and read.text.startswith("Refused: google.")
    assert "backendError" not in read.text
    outside = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-mine")
    assert outside.text == "Refused: drive.file_not_found"  # not below the linked folder
    d.stub.state.refused.add(d.files.space_token)
    oauth_stub.state.refresh.clear()  # the grant revoked: no renewal helps either
    refused = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert refused.text == drive_read_tool.NO_ACCESS
    found = await use(ctx, "search_drive", query="Protokoll")
    assert found.failed or "f-in" not in found.text


async def test_a_viewer_agent_lists_the_links_of_the_space_itself(drive_bench: DriveBench) -> None:
    """Paging by `after`; a space link listed for any agent that reads the space."""
    d = drive_bench
    people, space = d.bench.people, d.files.space
    made = [
        await attach(people.bob, d.files, d.files.space_account, f, space=space.id)
        for f in ("f-in", "f-deep")
    ]
    ctx = await ctx_in(d.bench)
    first = await use(ctx, "list_drive_links", space_id=str(space.id))
    assert all(m["id"] in first.text for m in made)
    later = await use(ctx, "list_drive_links", space_id=str(space.id), after=made[0]["id"])
    assert made[0]["id"] not in later.text and made[1]["id"] in later.text
