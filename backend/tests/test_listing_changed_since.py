"""What changed since a moment (design 2026-12-30, S8): `list_tree` and `search_tickets`
take `changed_since`, by the rights and AI rules of the ordinary lists; an automation's run
is told the time and when its last good run began."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy import update

from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import listing
from app.modules.automations import times
from app.modules.spaces.models import Space
from app.modules.tickets.models import WorkItem
from app.modules.wiki.models import Page
from tests.factories_agents import Bench
from tests.factories_automations import T0, ruled
from tests.factories_tickets import new_ticket
from tests.factories_tools import tool_context
from tests.factories_writing import Work
from tests.support.clock import SettableClock
from tests.test_automation_events import _channel, take_in
from tests.test_automation_messages import _instructions, _say
from tests.test_listing_tools import page, spaces

__all__ = ["spaces"]

OLD = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
SINCE = datetime(2026, 2, 1, tzinfo=UTC)


async def _aged(
    bench: Bench, model: type[Page] | type[WorkItem], at: datetime, **by: object
) -> None:
    await bench.session.execute(update(model).filter_by(**by).values(updated_at=at))


async def test_only_pages_changed_since_then_newest_first(
    bench: Bench, spaces: dict[str, Space]
) -> None:
    space = spaces["viewer"]
    old = await page(bench, space, "Alt")
    first, second = await page(bench, space, "Eins"), await page(bench, space, "Zwei")
    locked, draft = await page(bench, space, "Zu"), await page(bench, space, "Roh", draft=True)
    await bench.session.execute(update(Page).where(Page.id == locked).values(no_ai=True))
    await _aged(bench, Page, OLD, id=old)
    await _aged(bench, Page, SINCE, id=first)
    await _aged(bench, Page, SINCE + timedelta(hours=1), id=second)
    ctx = await tool_context(bench)
    args = listing.ListTreeArgs(space_id=space.id, changed_since=SINCE)
    result = await listing.list_tree(ctx, args)
    assert [line.split("id=")[1][:36] for line in result.text.splitlines()] == [second, first]
    assert "changed=2026-02-01T01:00Z" in result.text and draft not in result.text
    assert ctx.reads.spaces == {space.id}
    later = listing.ListTreeArgs(space_id=space.id, changed_since=datetime(2030, 1, 1, tzinfo=UTC))
    assert (await listing.list_tree(ctx, later)).text == listing.NOTHING_CHANGED
    closed = listing.ListTreeArgs(space_id=spaces["alice_only"].id, changed_since=SINCE)
    assert (await listing.list_tree(ctx, closed)).text == listing.NOT_FOUND


async def test_changed_since_takes_no_cursor() -> None:
    with pytest.raises(ValidationError):
        listing.ListTreeArgs(changed_since=SINCE)


@pytest.mark.parametrize("at", ["0001-01-01T00:00:00+14:00", "9999-12-31T23:59:59-12:00"])
def test_changed_since_beyond_the_calendar_is_a_bad_argument(at: str) -> None:
    with pytest.raises(ValidationError):
        listing.SearchTicketsArgs.model_validate({"changed_since": at})


async def test_only_tickets_changed_since_then(bench: Bench, spaces: dict[str, Space]) -> None:
    space = spaces["both"]
    old = await new_ticket(bench.people.admin, space.id, "Alt")
    new = await new_ticket(bench.people.admin, space.id, "Neu")
    await _aged(bench, WorkItem, OLD, number=old["number"])
    await _aged(bench, WorkItem, SINCE, number=new["number"])
    ctx = await tool_context(bench)
    text = (await listing.search_tickets(ctx, listing.SearchTicketsArgs(changed_since=SINCE))).text
    assert "'Neu'" in text and "'Alt'" not in text and "changed=2026-02-01T00:00Z" in text


async def test_a_run_knows_the_time_and_its_last_good_run(
    work: Work, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(times, "CLOCK", SettableClock(T0 + timedelta(days=2)))  # waited since
    bench, channel = work.bench, await _channel(work)
    bench.people.users["alice"].time_zone = "Europe/Berlin"
    await ruled(bench, channel, "message.posted")
    told = []
    for n in range(2):
        await _say(work, channel, "Hallo")
        await take_in(bench, "message.created", T0 + n * timedelta(hours=1))
        bench.stub.state.replies.append({"content": "HEARTBEAT_OK"})
        assert await bench.run_next() == StopReason.COMPLETED
        told.append(await _instructions(work))
    assert "This task started on Monday, 2026-11-16T10:00+01:00. It is now Wednesday," in told[0]
    assert "2026-11-18T10:00+01:00 (Europe/Berlin). No run" in told[0]
    assert "Its last run that ended well began at 2026-11-16T09:00:00+00:00" in told[1]
