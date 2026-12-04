"""Free/busy and the free-slot search as an output path (plan M10 review focus 2,
decision 4): the private event makes its organiser busy at its times, for anyone who
asks (a reader of its calendar, an outsider), and nothing of it but those instants goes
out: no title, place, text, UID, id or calendar. It never makes the reader busy, who
only reads its calendar."""

from tests.factories_calendar import SECRET, PrivateEvent
from tests.factories_freebusy import ask, busy

# Its four Mondays, 10:00 to 11:00 in Berlin (UTC+1).
MONDAYS = [
    (f"2026-{day}T09:00:00Z", f"2026-{day}T10:00:00Z")
    for day in ("11-23", "11-30", "12-07", "12-14")
]


async def test_a_private_event_is_only_busy_through_free_busy(
    private_event: PrivateEvent,
) -> None:
    case = private_event
    people = [case.organiser, case.reader]
    for client in (case.organiser_client, case.reader_client, case.outsider_client):
        assert await busy(client, people, case.start, case.end) == {
            str(case.organiser.id): MONDAYS,
            str(case.reader.id): [],
        }
        r = await ask(client, people, case.start, case.end)
        for trace in (SECRET, case.event["id"], case.calendar["id"], str(case.space.id)):
            assert trace not in r.text


async def test_a_private_event_is_only_busy_through_the_free_slot_search(
    private_event: PrivateEvent,
) -> None:
    case = private_event
    body = {
        "people": [str(case.organiser.id)],
        "start": "2026-11-23T10:00:00+01:00",
        "end": "2026-11-23T12:00:00+01:00",
        "duration_minutes": 60,
        "time_zone": "Europe/Berlin",
    }
    r = await case.outsider_client.post("/api/calendar/free-slots", json=body)
    assert r.status_code == 200, r.text
    assert [(i["start"], i["end"]) for i in r.json()["items"]] == [
        ("2026-11-23T10:00:00Z", "2026-11-23T11:00:00Z")
    ]
    for trace in (SECRET, case.event["id"], case.calendar["id"]):
        assert trace not in r.text


async def test_a_private_event_is_left_out_only_by_who_sees_it_in_full(
    private_event: PrivateEvent,
) -> None:
    """`except_event` (review M10 task 12a R12a-2) leaves the event out only for its
    organiser; a reader of its calendar (busy sight) and an outsider get the answer
    without the parameter, so naming the id tells them nothing."""
    case = private_event
    people = [case.organiser]
    for client in (case.reader_client, case.outsider_client):
        body = {
            "people": [str(case.organiser.id)],
            "start": case.start,
            "end": case.end,
            "except_event": case.event["id"],
        }
        r = await client.post("/api/calendar/freebusy", json=body)
        assert r.status_code == 200, r.text
        assert r.json() == (await ask(client, people, case.start, case.end)).json()
        # One occurrence named (re-check RC12a-1): no more left out than the whole.
        one = {**body, "except_occurrence": "2026-11-30T10:00:00"}
        r = await client.post("/api/calendar/freebusy", json=one)
        assert r.status_code == 200, r.text
        assert r.json() == (await ask(client, people, case.start, case.end)).json()
        slots = {
            "people": [str(case.organiser.id)],
            "start": "2026-11-23T10:00:00+01:00",
            "end": "2026-11-23T12:00:00+01:00",
            "duration_minutes": 60,
            "time_zone": "Europe/Berlin",
            "except_event": case.event["id"],
        }
        r = await client.post("/api/calendar/free-slots", json=slots)
        assert r.status_code == 200, r.text
        assert [i["start"] for i in r.json()["items"]] == ["2026-11-23T10:00:00Z"]
        for trace in (SECRET, case.calendar["id"]):
            assert trace not in r.text
    body = {
        "people": [str(case.organiser.id)],
        "start": case.start,
        "end": case.end,
        "except_event": case.event["id"],
    }
    r = await case.organiser_client.post("/api/calendar/freebusy", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["people"] == [{"person_id": str(case.organiser.id), "busy": []}]
    one = {**body, "except_occurrence": "2026-11-30T10:00:00"}
    r = await case.organiser_client.post("/api/calendar/freebusy", json=one)
    assert r.status_code == 200, r.text
    left = [(b["start"][:16], b["end"][:16]) for b in r.json()["people"][0]["busy"]]
    assert left == [(s[:16], e[:16]) for s, e in MONDAYS if not s.startswith("2026-11-30")]
