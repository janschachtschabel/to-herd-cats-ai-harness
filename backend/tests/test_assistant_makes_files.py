"""The AI chat makes Word and Excel files (spec `2027-01-01-word-und-excel-dateien-design.
md`): for the person's own space at once, elsewhere after her release, once only, and told
with ids alone."""

import logging
from typing import Any

import pytest
from sqlalchemy import func, select, text

from app.core.permissions import SpaceRole
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import file_making
from app.modules.assistant.areas import DEFAULTS, Area, Mode
from app.modules.spaces.models import SpaceKind
from app.modules.wiki.models import Attachment
from tests.factories_agent_mail_writing import decide, pending
from tests.factories_assistant import Chatting, call, chatting
from tests.factories_files import LETTER, SHEET, files
from tests.factories_spaces import MakeSpace

__all__ = ["chatting"]

SECRET = "Zimtstern"


async def _team(chatting: Chatting, make_space: MakeSpace) -> str:
    alice = chatting.bench.people.users["alice"]
    space = await make_space(SpaceKind.TEAM, name="Team", members=[(alice, SpaceRole.EDITOR)])
    return str(space.id)


async def test_a_file_in_her_own_space_is_made_at_once(chatting: Chatting) -> None:
    done = {"content": "Hier ist sie."}
    await chatting.ask("Mach eine Tabelle", call("create_spreadsheet", SHEET), done)
    assert await chatting.run() == StopReason.COMPLETED
    [file] = await files(chatting.bench.session)
    assert f"/api/attachments/{file.id}" in chatting.heard()
    alice = chatting.bench.people.alice
    got = await alice.get(f"/api/attachments/{file.id}")
    assert (got.status_code, got.content[:2]) == (200, b"PK")
    assert (await chatting.bench.people.bob.get(f"/api/attachments/{file.id}")).status_code == 404
    assert await pending(alice) == []


async def test_elsewhere_it_waits_for_her_and_is_made_once(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    space_id, alice = await _team(chatting, make_space), chatting.bench.people.alice
    await chatting.ask("Ins Team", call("create_document", LETTER | {"space_id": space_id}))
    assert await chatting.run() is None
    assert await files(chatting.bench.session) == []
    [asked] = await pending(alice)
    await decide(alice, asked, "approve")
    chatting.bench.stub.state.replies.append({"content": "Liegt da."})
    assert await chatting.run() == StopReason.COMPLETED
    [file] = await files(chatting.bench.session)
    assert str(file.space_id) == space_id


async def test_denied_nothing_is_there(chatting: Chatting, make_space: MakeSpace) -> None:
    space_id, alice = await _team(chatting, make_space), chatting.bench.people.alice
    await chatting.ask("Ins Team", call("create_document", LETTER | {"space_id": space_id}))
    assert await chatting.run() is None
    [asked] = await pending(alice)
    await decide(alice, asked, "reject")
    chatting.bench.stub.state.replies.append({"content": "Gut."})
    await chatting.run()
    assert await files(chatting.bench.session) == []


async def test_where_the_chat_writes_by_itself_it_does_not_ask(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    modes = {area.value: mode.value for area, mode in DEFAULTS.items()}
    await chatting.set(areas=modes | {Area.WIKI.value: Mode.WRITE.value})
    args = LETTER | {"space_id": await _team(chatting, make_space)}
    await chatting.ask("Ins Team", call("create_document", args), {"content": "Da."})
    assert await chatting.run() == StopReason.COMPLETED
    assert len(await files(chatting.bench.session)) == 1


async def test_a_store_that_fails_is_told_and_leaves_no_row(
    chatting: Chatting, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Full:
        async def put(self, *_: Any, **__: Any) -> None:
            raise OSError("no space left")

    monkeypatch.setattr(file_making, "get_storage", Full)
    await chatting.ask("Mach", call("create_document", LETTER), {"content": "Ging nicht."})
    assert await chatting.run() == StopReason.COMPLETED
    assert file_making.NOT_STORED in chatting.heard()
    assert await chatting.bench.session.scalar(select(func.count()).select_from(Attachment)) == 0


async def test_nothing_of_it_is_in_a_log_an_event_or_the_audit(
    chatting: Chatting, caplog: pytest.LogCaptureFixture
) -> None:
    """The audit names the file, as for every upload (`attachment.uploaded`)."""
    caplog.set_level(logging.DEBUG)
    args = {"title": SECRET, "file_name": "Brief", "content_md": f"# {SECRET}\n\n{SECRET}"}
    await chatting.ask("Mach", call("create_document", args), {"content": "Da."})
    assert await chatting.run() == StopReason.COMPLETED
    assert len(await files(chatting.bench.session)) == 1
    session = chatting.bench.session
    for table in ("event_outbox", "audit_log"):
        rows = (await session.execute(text(f"SELECT t::text FROM {table} t"))).scalars().all()  # noqa: S608
        assert rows and not [row for row in rows if SECRET in row], table
    assert SECRET not in caplog.text
