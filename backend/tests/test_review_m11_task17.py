"""Review 17 of M11 (task 17, agents read Drive): the proofs of the rulings.

- R17-1: reading through a link notes the link's target as reading the target would
  (a page as `read_page` does, so a draft as a draft; a ticket as `read_ticket`): a
  file linked on a draft stays among the draft's editors.
- R17-3: `search_drive` judges a hit's lock on its live chain up to the linked folder,
  never only on the stored walks."""

import re
import uuid

import pytest

from app.core.permissions import SpaceRole
from app.modules.agents.toolbox import drive_search_tool
from app.modules.agents.toolbox.writing import DRAFTS
from app.modules.drive import agent_reading, search_check
from app.modules.drive.link_models import DriveLink
from app.modules.spaces.repository import SpaceRepository
from app.runtime.untrusted import MAX_TOOL_CHARS
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import IN_TEXT, DriveBench, attach, drive_bench, use
from tests.factories_drive import linked_file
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
from tests.factories_wiki import new_page
from tests.test_drive_browse import FOLDER, space_files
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

DRAFT_TEXT = b"Entwurfsplan Nord vertraulich"


async def _draft(d: DriveBench) -> dict[str, object]:
    """A draft of „Nord“ (Alice's); the bench's agent an editor there, so a run of
    Alice's reads drafts (carol, a viewer, does not)."""
    await d.bench.join(d.files.space, SpaceRole.EDITOR)
    draft = await new_page(d.bench.people.alice, d.files.space.id, "Entwurf Drive")
    assert draft["status"] == "draft"
    return draft


async def _post(d: DriveBench, ctx: object) -> str:
    """What posting into a channel of the space (carol, a viewer, reads it) answers."""
    channel = await channel_in(d.bench, d.files.space)
    posted = await use(ctx, "post_message", conversation_id=str(channel.id), text="Aus Drive")  # type: ignore[arg-type]
    return posted.text


async def test_r17_1_a_file_linked_on_a_draft_stays_with_the_drafts_editors(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    draft = await _draft(d)
    on_draft = await attach(
        d.bench.people.bob, d.files, d.files.space_account, "f-in", page=draft["id"]
    )
    ctx = await ctx_in(d.bench)  # Alice's DM alone with the agent: she reads the draft
    read = await use(ctx, "read_drive_file", link_id=on_draft["id"])
    assert IN_TEXT.decode() in read.text and not read.failed
    assert await _post(d, ctx) == DRAFTS  # as for the draft's own text
    assert uuid.UUID(str(draft["id"])) in ctx.reads.pages  # as read_page notes it


async def test_r17_1_a_search_hit_named_through_a_draft_stays_with_its_editors(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    space_files(d.stub, d.files, ("d-draft", FOLDER, []), ("f-draft", "text/plain", ["d-draft"]))
    d.stub.state.files["f-draft"].content = DRAFT_TEXT
    draft = await _draft(d)
    await attach(d.bench.people.bob, d.files, d.files.space_account, "d-draft", page=draft["id"])
    ctx = await ctx_in(d.bench)
    found = await use(ctx, "search_drive", query="Entwurfsplan")
    assert "f-draft" in found.text, found.text
    assert await _post(d, ctx) == DRAFTS
    assert uuid.UUID(str(draft["id"])) in ctx.reads.pages


async def test_r17_1_reading_through_a_ticket_link_notes_the_ticket(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    ctx = await ctx_in(d.bench)
    read = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-in")
    assert not read.failed
    assert ctx.reads.tickets == {uuid.UUID(d.files.ticket["id"])}


async def test_r17_1_a_draft_read_through_her_own_account_is_a_draft_but_stays_own(
    drive_bench: DriveBench,
) -> None:
    """Her own connection: the space stays in `own_spaces` (plan decision 21), the
    draft is noted as a draft all the same."""
    d = drive_bench
    draft = await _draft(d)
    mine = await attach(
        d.bench.people.alice, d.files, d.files.alice_account, "f-mine", page=draft["id"]
    )
    ctx = await ctx_in(d.bench)
    read = await use(ctx, "read_drive_file", link_id=mine["id"])
    assert not read.failed and ctx.reads.personal
    alice = d.bench.people.users["alice"]
    personal = await SpaceRepository(d.bench.session).get_personal(alice.org_id, alice.id)
    assert personal is not None
    assert ctx.reads.own_spaces == {d.files.space.id, personal.id}
    assert ctx.reads.spaces == set() and ctx.reads.pages == set()
    assert ctx.reads.drafts == {d.files.space.id}
    assert await _post(d, ctx) == DRAFTS


async def test_r17_3_a_hit_below_a_locked_folder_whose_walk_is_older_is_locked(
    drive_bench: DriveBench,
) -> None:
    """`d-new` is made in `d-sub` after the locked link on `d-sub` was walked: its
    stored walk does not hold `d-new`, only the live chain shows `d-sub` above it."""
    d = drive_bench
    people = d.bench.people
    locked = await attach(
        people.bob, d.files, d.files.space_account, "d-sub", space=d.files.space.id
    )
    r = await people.bob.patch(
        f"/api/drive/links/{locked['id']}", json={"no_ai": True, "version": locked["version"]}
    )
    assert r.status_code == 200, r.text
    space_files(d.stub, d.files, ("d-new", FOLDER, ["d-sub"]), ("f-new", "text/plain", ["d-new"]))
    d.stub.state.files["f-new"].content = b"Neuer Plan Nord"
    # The team folder walked anew: its walk now holds `d-new` (the locked one's does not).
    r = await people.bob.post(
        f"/api/drive/links/{d.folder['id']}/walk", json={"version": d.folder["version"]}
    )
    assert r.status_code == 200, r.text
    ctx = await ctx_in(d.bench)
    found = await use(ctx, "search_drive", query="Neuer Plan")
    assert "f-new" not in found.text, found.text
    assert found.text == drive_search_tool.NO_HITS
    read = await use(ctx, "read_drive_file", link_id=d.folder["id"], file_id="f-new")
    assert "Neuer Plan" not in read.text  # reading judged it locked already


async def test_r17_3_a_hit_whose_chain_the_budget_leaves_unjudged_is_dropped(
    drive_bench: DriveBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`f-in` lies in the linked folder itself (judged without asking), `f-deep` one
    folder further down: with no `files.get` to spend it is left out, said truncated."""
    d = drive_bench
    monkeypatch.setattr(agent_reading, "CHAIN_CALLS", 0)
    ctx = await ctx_in(d.bench)
    found = await use(ctx, "search_drive", query="Nord")
    assert "file_id=f-in " in found.text and "f-deep" not in found.text, found.text
    assert "not every linked folder could be searched" in found.text
    monkeypatch.setattr(agent_reading, "CHAIN_CALLS", search_check.CALLS)
    ctx = await ctx_in(d.bench)
    again = await use(ctx, "search_drive", query="Nord")
    assert "file_id=f-deep " in again.text, again.text


LONG_NAME = "\\" * 1_024  # the longest name `drive/remote.py` takes, quoted twice as long


async def test_r17_2_every_part_with_its_header_fits_the_loops_cut(
    drive_bench: DriveBench,
) -> None:
    """A long name and type, a text of several parts, through the space's connection
    and through her own (whose header says so): no part is cut by the loop."""
    d = drive_bench
    body = "".join(f"Zeile {n} " + "w" * 90 + "\n" for n in range(400))  # ≈ 40,000
    space_files(d.stub, d.files, ("f-long", "text/plain", ["d-team"]))
    d.stub.state.files["f-long"].name = LONG_NAME
    d.stub.state.files["f-long"].content = body.encode()
    d.stub.state.add("f-long-mine", LONG_NAME, mime="text/plain", content=body.encode())
    d.stub.state.only["f-long-mine"] = {d.files.alice_token}
    mine = await attach(d.bench.people.alice, d.files, d.files.alice_account, "f-long-mine")
    ctx = await ctx_in(d.bench)
    for args in ({"link_id": d.folder["id"], "file_id": "f-long"}, {"link_id": mine["id"]}):
        texts = []
        for part in range(1, 8):
            read = await use(ctx, "read_drive_file", **args, part=part)
            if read.failed:
                break
            assert len(read.text) <= MAX_TOOL_CHARS, (part, len(read.text))
            assert len(read.text.split("\n\n", 1)[0]) < 1_000  # the header
            texts.append(read.text.split("\n\n", 1)[1])
        whole = "".join(texts)
        assert len(texts) >= 6 and all(whole.count(f"Zeile {n} ") == 1 for n in range(400))


async def test_r17_2_a_list_of_long_titles_pages_before_the_loops_cut(
    drive_bench: DriveBench,
) -> None:
    """50 links of the longest titles and types: the page ends where the cut would,
    and its last line names where to go on."""
    d = drive_bench
    space = d.files.space
    alice = d.bench.people.users["alice"]
    for n in range(50):
        d.bench.session.add(
            DriveLink(
                org_id=space.org_id,
                space_id=space.id,
                space_target=True,
                account_id=uuid.UUID(d.files.space_account),
                via_space=True,
                file_id=f"f-many-{n:02d}",
                title=f"{n:02d}" + "T" * 253,
                mime="text/" + "p" * 250,
                added_by_type="user",
                added_by_id=alice.id,
            )
        )
    await d.bench.session.flush()
    ctx = await ctx_in(d.bench)
    seen: set[str] = set()
    after: str | None = None
    for _ in range(50):
        args = {"space_id": str(space.id), **({"after": after} if after else {})}
        listed = await use(ctx, "list_drive_links", **args)
        assert len(listed.text) <= MAX_TOOL_CHARS
        seen |= set(re.findall(r"title='(\d\d)T", listed.text))
        more = re.search(r"after=([0-9a-f-]{36})\)$", listed.text)
        if more is None:
            break
        after = more.group(1)
    assert seen == {f"{n:02d}" for n in range(50)}
