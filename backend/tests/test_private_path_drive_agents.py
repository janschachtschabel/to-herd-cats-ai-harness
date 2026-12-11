"""The private path of the agents' Drive tools (plan M11 task 17, I1–I4, I8, I10): a
Drive title or text reaches the run that may read it (its journal and its model) and
nothing else: no outbox payload, audit entry, log line or error, never another
person's run. A link on a draft page a run may not see, or on a trashed page, does not
exist for it (review M11 R4-5); the access token never reaches the journal; `drive`
never imports `agents`."""

import ast
import json
import logging
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select

from app.core.outbox import EventOutbox
from app.modules.agents.run_models import RunEvent, StopReason
from app.modules.agents.toolbox import drive_read_tool
from app.modules.agents.toolbox.drive_tools import NOT_FOUND
from app.modules.audit.models import AuditLog
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import (
    IN_TEXT,
    MINE_TEXT,
    DriveBench,
    attach,
    call,
    drive_bench,
    use,
)
from tests.factories_agents import open_agent_dm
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
from tests.factories_wiki import new_page, publish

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

DRIVE = Path(__file__).parents[1] / "app" / "modules" / "drive"
SECRETS = (MINE_TEXT.decode(), "Gehalt.txt", IN_TEXT.decode(), "f-in name", "d-team name")


async def test_a_link_on_an_unseen_draft_or_a_trashed_page_does_not_exist_for_a_run(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    people, space = d.bench.people, d.files.space
    draft = await new_page(people.alice, space.id, "Entwurf")  # the agent, a viewer: no drafts
    gone = await publish(people.alice, await new_page(people.alice, space.id, "Alt"))
    for page in (draft, gone):
        await attach(people.bob, d.files, d.files.space_account, "f-in", page=page["id"])
    trashed = await people.bob.post(
        f"/api/pages/{gone['id']}/trash", json={"version": gone["version"]}
    )
    assert trashed.status_code == 204, trashed.text
    ctx = await ctx_in(d.bench)
    unknown = await use(ctx, "list_drive_links", page_id=str(uuid.uuid4()))
    for page in (draft, gone):
        listed = await use(ctx, "list_drive_links", page_id=page["id"])
        assert listed.text == unknown.text == NOT_FOUND


async def test_drive_reaches_the_run_and_nothing_else(
    drive_bench: DriveBench, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    d = drive_bench
    replies = [
        call("list_drive_links", ticket=d.ticket),
        call("search_drive", query="Protokoll"),  # before the mark: no release asked
        call("read_drive_file", link_id=d.folder["id"], file_id="f-in"),
        call("read_drive_file", link_id=d.mine["id"]),
        {"content": "Erledigt."},
    ]
    d.bench.stub.state.replies.extend(replies)
    await d.bench.say("Was steht in Drive?")
    assert await d.bench.run_next() == StopReason.COMPLETED
    session = d.bench.session
    journal = json.dumps([e.content for e in await session.scalars(select(RunEvent))])
    assert MINE_TEXT.decode() in journal and IN_TEXT.decode() in journal  # the run's own
    for token in (d.files.alice_token, d.files.space_token):
        assert token not in journal  # never an access
    texts = [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    texts += [json.dumps(a.details) for a in await session.scalars(select(AuditLog))]
    texts += [str(r.__dict__) for r in caplog.records if r.name.startswith("app")]
    assert not any(s in t for s in SECRETS for t in texts)


async def test_another_persons_run_never_reads_my_file(drive_bench: DriveBench) -> None:
    """Bob reads the ticket and its links; his run never opens what only Alice's own
    connection opens, nor learns more of it than the title the ticket shows him."""
    d = drive_bench
    dm = await open_agent_dm(d.bench.people.bob, d.bench.agent)
    d.bench.stub.state.replies.extend(
        [call("read_drive_file", link_id=d.mine["id"]), {"content": "Erledigt."}]
    )
    await d.bench.say("Lies die Datei", who="bob", dm=str(dm["id"]))
    assert await d.bench.run_next() == StopReason.COMPLETED
    entries = [e.content for e in await d.bench.session.scalars(select(RunEvent))]
    reads = [e for e in entries if e.get("name") == "read_drive_file"]
    assert [e["text"] for e in reads] == [drive_read_tool.NO_ACCESS]
    sent = json.dumps([entry.body for entry in d.bench.stub.state.log])
    assert MINE_TEXT.decode() not in sent and "personal" not in reads[0]["read"]
    token = f"Bearer {d.files.alice_token}"
    assert all(r.headers.get("authorization") != token for r in d.stub.state.requests())


def test_drive_never_imports_agents() -> None:
    for path in DRIVE.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            assert not any(n.startswith("app.modules.agents") for n in names), path
