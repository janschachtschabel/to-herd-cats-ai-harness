"""Re-check of the M10 task 19 fix wave (`.superpowers/sdd/m10/recheck-task-19.md`):
what the rulings on R19-1 and R19-5 still leave open. Each test fails on f7e6b5d."""

import uuid
from dataclasses import replace

from app.modules.calendars.event_models import CalendarEvent
from tests.factories_agent_calendar import ctx_in, team
from tests.factories_agents import Bench
from tests.factories_calendar_writing import invite_external, made_id, propose
from tests.factories_linked_google import google_event
from tests.factories_spaces import MakeSpace
from tests.test_personal_agents import created


async def test_rc19_1_invite_external_frees_nothing_a_run_held_back(bench: Bench) -> None:
    """Ruling R19-1: a run's write only lowers `copy_out`; `invite_external` passes the
    run's value. It passes none, so it counts as a person's change and frees the row."""
    _, event_id = await google_event(bench)
    row = await bench.session.get(CalendarEvent, uuid.UUID(str(event_id)))
    assert row is not None
    row.copy_out = False  # held back by an earlier run
    await bench.session.flush()
    ctx = replace(await ctx_in(bench), released=True)
    done = await invite_external(ctx, event_id, row.version, "gast@example.org")
    assert not done.failed, done.text
    await bench.session.refresh(row)
    assert row.copy_out is False


async def test_rc19_2_a_proposal_names_no_agent_its_person_may_not_see(
    bench: Bench, make_space: MakeSpace
) -> None:
    """R19-5's names: an invitee's name is shown by the directory's rule (`nameable`:
    a personal agent only to its owner), as everywhere an agent is named. A run can be
    told any id; the card must not say whose it is."""
    hidden = await created(bench.people.bob, status="active", name="Bobs Geheimprojekt")
    s = await team(bench, make_space, name="S")
    made_id(
        await propose(
            await ctx_in(bench), s.calendar["id"], attendees=[{"type": "agent", "id": hidden["id"]}]
        )
    )
    [shown] = (await bench.people.alice.get("/api/calendar/proposals")).json()["items"]
    assert shown["attendees"] == [{"type": "agent", "id": hidden["id"], "name": None}]
