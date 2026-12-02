"""Plan M10 review focus 2, task 20: the private event over `/mcp`. Every person's token
gets its times and "busy" at most: the calendar's reader, its organiser too (decision
21: private events are always busy there), and an attendee from outside the space not
even that (an event one only attends does not come); an outsider finds nothing.
No word of it on any calendar tool."""

from httpx import AsyncClient
from mcp import Client

from tests.factories_calendar import (
    SECRET,
    PrivateEvent,
    private_event,  # noqa: F401
)
from tests.factories_invitations import invite, person
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_tokens import mcp_on, new_token
from tests.test_mcp_calendar_tools import NOT_FOUND

BUSY = "busy 2026-11-23 10:00–11:00"


async def _paths(client: Client, private: PrivateEvent) -> list[str]:
    window = {"start": private.start, "end": private.end, "time_zone": "Europe/Berlin"}
    calls = [
        ("list_events", window),
        ("list_events", {**window, "calendar_id": private.calendar["id"]}),
        ("read_event", {"event_id": private.event["id"]}),
        ("list_calendars", {}),
    ]
    said = []
    for name, args in calls:
        result = await client.call_tool(name, args)
        assert not result.is_error, text_of(result)
        said.append(text_of(result))
    return said


async def test_a_private_event_is_only_busy_or_absent_over_mcp(
    owner: AsyncClient,
    connect: Connect,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await invite(
        private_event.organiser_client, private_event.event, person(private_event.outsider)
    )
    await mcp_on(owner)
    said = {}
    for who, client in (
        ("organiser", private_event.organiser_client),
        ("reader", private_event.reader_client),
        ("outsider", private_event.outsider_client),
    ):
        token = await new_token(client)
        async with connect(token["secret"]) as mcp:
            said[who] = await _paths(mcp, private_event)
        assert SECRET not in "\n".join(said[who]), who

    event_id = private_event.event["id"]
    for who in ("organiser", "reader"):
        listed, by_calendar, read, calendars = said[who]
        assert f"{BUSY} event id={event_id} (no details)" in listed, who
        assert listed.count(event_id) == 4 and by_calendar == listed, who
        assert read.startswith(BUSY) and "(no details)" in read, who
        assert private_event.calendar["id"] in calendars, who
    listed, by_calendar, read, calendars = said["outsider"]  # an attendee from outside
    assert event_id not in listed + by_calendar and read == NOT_FOUND
    assert private_event.calendar["id"] not in calendars
