"""Drive for the agents' Drive tools (plan M11 task 17): the bench's agent a viewer of
space „Nord“ (`linked_file`), a team folder linked through the space's connection
(`d-team`, `test_drive_browse.team_folder`) whose files hold text, a text file of
Alice's linked through her own connection (`MINE`), and the tools called by name, in a
run's context (`use`) or in real runs (`call`, `tool_events`)."""

import json
import uuid
from dataclasses import dataclass, replace
from typing import Any

import pytest
from pydantic import BaseModel
from sqlalchemy import select

from app.core import egress
from app.core.permissions import SpaceRole
from app.modules.agents.run_models import EventKind, Run, RunEvent
from app.modules.agents.toolbox.base import ToolContext
from app.modules.agents.toolbox.catalog import CATALOG
from app.runtime.loop import ToolResult
from tests.factories_agents import Bench
from tests.factories_drive import LinkedFile, target_links
from tests.factories_external import _resolve
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_browse import team_folder

MINE = "f-mine"  # Alice's own file, only her token opens it
MINE_TEXT = b"Gehaltsliste Nord: vertraulich"
IN_TEXT = b"Protokoll der Teamsitzung Nord"
DEEP_TEXT = b"Tiefer Plan Nord"


@dataclass
class DriveBench:
    bench: Bench
    files: LinkedFile
    stub: DriveStub
    folder: dict[str, Any]  # `d-team`, linked to the ticket through the space's connection
    mine: dict[str, Any]  # `MINE`, linked to the ticket through Alice's connection
    channel: uuid.UUID | None = None  # a channel of the space, once a test makes one

    @property
    def ticket(self) -> str:
        return f"HC-{self.files.ticket['number']}"


async def attach(
    client: Any, files: LinkedFile, account: str, file_id: str, **target: Any
) -> dict[str, Any]:
    kind, ref = next(iter(target.items())) if target else ("ticket", files.ticket["number"])
    r = await client.post(target_links(kind, ref), json={"account_id": account, "file_id": file_id})
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made


@pytest.fixture
async def drive_bench(
    bench: Bench,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    monkeypatch: pytest.MonkeyPatch,
    oauth_units: None,
) -> DriveBench:
    # A refused token is renewed in a unit of its own (`oauth/tokens.open_unit`), which
    # would open the configured database: here it is a savepoint of the test's.
    # Drive's network resolves `*.test` only; the model's stub is an address.
    monkeypatch.setattr(egress, "_network", replace(egress._network, resolver=_resolve))
    await bench.join(linked_file.space, SpaceRole.VIEWER)
    folder = await team_folder(bench.people, linked_file, drive_google)
    files = drive_google.state.files
    files["f-in"].content = IN_TEXT
    files["f-deep"].content = DEEP_TEXT
    drive_google.state.add(MINE, "Gehalt.txt", mime="text/plain", content=MINE_TEXT)
    drive_google.state.only[MINE] = {linked_file.alice_token}
    mine = await attach(bench.people.alice, linked_file, linked_file.alice_account, MINE)
    drive_google.state.log.clear()  # what the tests ask Google starts here
    return DriveBench(bench, linked_file, drive_google, folder, mine)


async def use(ctx: ToolContext, name: str, **args: Any) -> ToolResult:
    """The tool called in `ctx` as its host would (both transactions are the test's)."""
    spec = CATALOG[name]
    parsed: BaseModel = spec.args.model_validate(args)
    if spec.outside is None:
        return await spec.run(ctx, parsed)
    prepared = await spec.outside.prepare(ctx, parsed)
    if isinstance(prepared, ToolResult):
        return prepared
    outcome = await spec.outside.call(prepared)
    return await spec.outside.record(ctx, prepared, outcome)


def call(name: str, **arguments: Any) -> dict[str, Any]:
    return {"tool_calls": [{"name": name, "arguments": arguments}]}


async def tool_events(bench: Bench) -> list[dict[str, Any]]:
    rows = await bench.session.scalars(
        select(RunEvent)
        .where(RunEvent.kind == EventKind.TOOL_CALL)
        .join(Run, Run.id == RunEvent.run_id)
        .order_by(Run.created_at, RunEvent.attempt, RunEvent.seq)
    )
    return [dict(e.content) for e in rows]


def sent_to_model(bench: Bench) -> str:
    """Everything every model request carried."""
    return json.dumps([entry.body for entry in bench.stub.state.log])


def asked_google(stub: DriveStub) -> int:
    return len(stub.state.requests())
