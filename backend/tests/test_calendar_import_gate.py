"""R7b-3 c: one import's write phase at a time per process and a bounded parse queue;
a caller beyond the queue, or one that waited too long, gets 429
`calendar.import_busy` with `Retry-After`, and nothing is written."""

import asyncio
from typing import Any
from weakref import WeakKeyDictionary

import pytest

from app.modules.calendars import import_gate
from app.modules.calendars.import_gate import Gate, ImportBusy
from tests.factories import MakeUser
from tests.factories_calendar import window
from tests.factories_ical import ics, import_file, vevent
from tests.factories_spaces import MakeSpace
from tests.test_review_7b import NOV, _team


async def test_a_full_gate_refuses_at_once_and_a_long_wait_ends() -> None:
    gate = Gate(1, 1, wait=0.05)
    async with gate.slot():
        waiting = asyncio.create_task(_enter(gate))
        await asyncio.sleep(0)  # it is queued
        with pytest.raises(ImportBusy):  # beyond slot and queue: at once
            async with gate.slot():
                pass
        with pytest.raises(ImportBusy):  # the queued one waited its time
            await waiting
    async with gate.slot():  # the slot and the queue are free again
        pass


async def test_a_waiter_gets_the_slot_when_it_frees() -> None:
    gate = Gate(1, 1, wait=5)
    order: list[str] = []
    async with gate.slot():
        waiting = asyncio.create_task(_enter(gate, order))
        await asyncio.sleep(0)
        order.append("first done")
    await waiting
    assert order == ["first done", "second"]


async def _enter(gate: Gate, order: list[str] | None = None) -> None:
    async with gate.slot():
        if order is not None:
            order.append("second")


@pytest.mark.parametrize("phase", ["writing", "parsing"])
async def test_an_import_while_others_fill_the_gate_is_429(
    phase: str,
    make_client: Any,
    make_user: MakeUser,
    make_space: MakeSpace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    monkeypatch.setattr(import_gate, "_WRITING", WeakKeyDictionary())
    monkeypatch.setattr(import_gate, "_PARSING", WeakKeyDictionary())
    monkeypatch.setattr(import_gate, "PARSE_SLOTS", 1)
    monkeypatch.setattr(import_gate, "PARSE_QUEUE", 0)
    monkeypatch.setattr(import_gate, "WRITE_QUEUE", 0)
    held = import_gate.writing() if phase == "writing" else import_gate.parsing()
    async with held.slot():
        r = await import_file(client, calendar_id, ics(vevent("busy@example.com")))
    assert r.status_code == 429, r.text
    assert r.json()["error"]["code"] == "calendar.import_busy"
    assert r.headers["Retry-After"] == "5"
    assert await window(client, *NOV) == []
    again = await import_file(client, calendar_id, ics(vevent("busy@example.com")))
    assert again.status_code == 200, again.text
