"""Re-check of M10 task 7b's fix wave: defects in what the fixes touched, each proven."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.spaces.repository import SpaceRepository
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_event, window
from tests.factories_ical import ics, import_ics, vevent
from tests.factories_invitations import answer, attendees, invite, person, responses
from tests.factories_spaces import MakeSpace
from tests.test_event_writes import patch
from tests.test_review_7b import MOVED, NOV, SERIES, _team


async def _guest_accepts(make_client: Any, make_user: MakeUser, client: Any) -> tuple[Any, str]:
    """A person invited to the imported series who accepted it; her id."""
    series = (await window(client, *NOV))[0]
    guest = await make_user()
    await invite(client, {"id": series["event_id"]}, person(guest))
    guest_client = await logged_in(make_client, guest)
    assert (await answer(guest_client, series["event_id"], "accepted")).status_code == 200
    return series, str(guest.id)


async def test_the_app_resets_an_answer_when_one_occurrence_moves(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """The rule the two tests below hold the import to (task 4): passes."""
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    await import_ics(client, calendar_id, ics(SERIES))
    series, guest = await _guest_accepts(make_client, make_user, client)
    moved = await patch(
        client,
        {"id": series["event_id"], "version": 0},
        starts_at="2026-11-30T14:00:00+01:00",
        ends_at="2026-11-30T15:00:00+01:00",
        query={"scope": "this", "occurrence": "2026-11-30T09:00:00"},
        version=(await client.get(f"/api/events/{series['event_id']}")).json()["version"],
    )
    assert moved.status_code == 200, moved.text
    override = moved.json()["event"]
    assert responses(await attendees(client, override["id"]))[guest] == "needs_action"


async def test_an_instance_imported_alone_resets_the_answers_to_the_moved_occurrence(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """RC7b-1: the new override takes the series' people with their answers
    (`series.ON_OVERRIDE`), but nothing resets them or tells them that it moved."""
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    await import_ics(client, calendar_id, ics(SERIES))
    series, guest = await _guest_accepts(make_client, make_user, client)
    assert (await import_ics(client, calendar_id, ics(MOVED)))["updated"] == 1
    override = next(o for o in await window(client, *NOV) if o["event_id"] != series["event_id"])
    assert override["start"] == "2026-11-30T13:00:00Z"
    assert responses(await attendees(client, override["event_id"]))[guest] == "needs_action"


async def test_an_override_a_series_import_makes_resets_the_answers_to_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """RC7b-1, the series' file: the same for an override `import_rows.update` makes."""
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    await import_ics(client, calendar_id, ics(SERIES))
    series, guest = await _guest_accepts(make_client, make_user, client)
    assert (await import_ics(client, calendar_id, ics(SERIES, MOVED)))["updated"] == 1
    override = next(o for o in await window(client, *NOV) if o["event_id"] != series["event_id"])
    assert responses(await attendees(client, override["event_id"]))[guest] == "needs_action"


async def test_an_instance_tells_nothing_about_a_private_series_of_someone_else(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    """RC7b-2: sight is judged after the occurrence is looked up, so the code says
    whether a private series she does not see has (or deleted) the occurrence named."""
    client, _, calendar_id, space, _, _ = await _team(make_client, make_user, make_space)
    hidden = await new_event(
        client, calendar_id, rrule="FREQ=WEEKLY;COUNT=3", visibility="private"
    )
    single = await new_event(client, calendar_id, visibility="private")
    other = await make_user()
    await SpaceRepository(session).set_member(
        space.id, Principal.user(other.id), SpaceRole.MODERATOR
    )
    other_client = await logged_in(make_client, other)

    async def code(uid: str, occurrence: str) -> dict[str, int]:
        line = f"RECURRENCE-ID;TZID=Europe/Berlin:{occurrence}"
        result = await import_ics(other_client, calendar_id, ics(vevent(uid, line)))
        skipped: dict[str, int] = result["skipped"]
        return skipped

    untouched = {"ical.private_untouched": 1}
    assert await code(hidden["uid"], "20261130T100000") == untouched  # an occurrence
    assert await code(hidden["uid"], "20261201T100000") == untouched  # none of its
    assert await code(single["uid"], "20261123T100000") == untouched  # no series at all
