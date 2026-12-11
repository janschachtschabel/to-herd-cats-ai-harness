"""What free/busy costs (plan M10 task 5; "cheap" is a counted number of statements and
candidates, never the clock, M14): the same statements for one person as for ten, and
the expansion's budget (`expansion.Budget`) bounds a query like a window (422
`calendar.window_too_dense`, counted)."""

from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.calendars import expansion
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_event
from tests.factories_freebusy import ask, personal_calendar
from tests.factories_overlays import sent


async def _with_events(session: AsyncSession, make_client: Any, make_user: MakeUser) -> Any:
    user = await make_user()
    client = await logged_in(make_client, user)
    own = await personal_calendar(client, session, user)
    await new_event(client, own, rrule="FREQ=DAILY;COUNT=10")
    await new_event(
        client, own, starts_at="2026-11-23T14:00:00+01:00", ends_at="2026-11-23T15:00:00+01:00"
    )
    return user


async def test_a_query_costs_the_same_statements_for_one_person_or_ten(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    people = [await _with_events(session, make_client, make_user) for _ in range(10)]
    asker = await logged_in(make_client, await make_user())
    counts = []
    for asked in (people[:1], people):
        with sent(session) as statements:
            r = await ask(asker, asked, "2026-11-23T00:00:00Z", "2026-12-07T00:00:00Z")
        assert r.status_code == 200, r.text
        assert all(entry["busy"] for entry in r.json()["people"])
        counts.append(len(statements))
    assert counts[0] == counts[1]


def _too_dense() -> float:
    return REGISTRY.get_sample_value("herd_calendar_window_too_dense_total") or 0.0


async def test_a_calendar_too_dense_to_expand_answers_422(
    session: AsyncSession, make_client: Any, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    person = await _with_events(session, make_client, make_user)
    asker = await logged_in(make_client, await make_user())
    monkeypatch.setattr(expansion, "MAX_WORK", expansion.ROW_WORK * 2 + 5)
    before = _too_dense()
    r = await ask(asker, [person], "2026-11-23T00:00:00Z", "2026-12-07T00:00:00Z")
    assert (r.status_code, r.json()["error"]["code"]) == (422, "calendar.window_too_dense")
    assert _too_dense() == before + 1
