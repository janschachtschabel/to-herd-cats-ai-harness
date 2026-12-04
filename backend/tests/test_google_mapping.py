"""Google events and drafts (plan M10 task 14, `sync/google/mapping*.py`): pure.

What we send reads back as the same reconciled content (`canonical.draft_hash`), for
a single event, an all-day one and a series with a moved and a cancelled occurrence;
Google's forms we never send (a cancelled exception, no zone, a `self` attendee, a
resource) read as the plan says."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

from app.modules.calendars.ical.drafts import (
    AttendeeDraft,
    Content,
    EventDraft,
    OverrideDraft,
    Response,
    Role,
    Status,
    Visibility,
)
from app.modules.calendars.recurrence import Series
from app.modules.calendars.sync.canonical import draft_hash
from app.modules.calendars.sync.google import ids
from app.modules.calendars.sync.google.mapping import Group, to_local
from app.modules.calendars.sync.google.mapping_out import (
    attendees_out,
    instance_body,
    instance_of,
    original_of,
    to_remote,
)

ZONE = "Europe/Berlin"
MASTER = "0f1e2d3c4b5a69788796a5b4c3d2e1f00"


def stored(draft: EventDraft, master_id: str = MASTER) -> Group:
    """What Google holds after our send: the bodies with its own fields."""
    master = to_remote(draft, (), None) | {
        "id": master_id,
        "etag": '"1"',
        "iCalUID": f"{master_id}@google.com",
        "organizer": {"email": "anna@example.com", "self": True},
    }
    exceptions = tuple(
        instance_body(o, None, None)
        | {"id": instance_of(master_id, draft.series, o.recurrence_id), "etag": f'"x{n}"'}
        | {"recurringEventId": master_id}
        | {"originalStartTime": original_of(draft.series, o.recurrence_id)}
        for n, o in enumerate(draft.overrides)
    )
    return Group(master, exceptions)


def round_trip(draft: EventDraft) -> EventDraft:
    item = to_local(stored(draft), zone=ZONE)
    assert item.draft is not None and not item.deleted
    return item.draft


def test_mapping_round_trips_single_all_day_recurring_and_exceptions() -> None:
    people = (AttendeeDraft("gast@example.org", "Gast"), AttendeeDraft("zwei@example.org"))
    content = Content(
        title="Planung",
        location="Raum 4",
        description="Zeile 1\nZeile 2",
        visibility=Visibility.PRIVATE,
        busy=False,
        attendees=people,
    )
    single = EventDraft(
        "uid-1@herd", Series(datetime(2026, 12, 3, 10), timedelta(hours=1), ZONE, False), content
    )
    all_day = EventDraft(
        "uid-2@herd",
        Series(datetime(2026, 12, 24), timedelta(days=2), None, True),
        Content(title="Feiertage"),
    )
    weekly = Series(
        datetime(2026, 11, 30, 9),
        timedelta(minutes=30),
        ZONE,
        False,
        "FREQ=WEEKLY;UNTIL=20261231T225959Z;BYDAY=MO",
        exdates=(datetime(2026, 12, 14, 9),),
    )
    moved = OverrideDraft(
        datetime(2026, 12, 7, 9),
        Series(datetime(2026, 12, 7, 11), timedelta(hours=1), ZONE, False),
        Content(title="Verschoben", status=Status.TENTATIVE),
    )
    series = EventDraft("uid-3@herd", weekly, Content(title="Jour fixe"), overrides=(moved,))
    for draft in (single, all_day, series):
        back = round_trip(draft)
        assert back.uid == draft.uid  # kept in the private extended property
        assert draft_hash(back) == draft_hash(draft)


def test_a_cancelled_exception_reads_as_an_exdate() -> None:
    weekly = Series(datetime(2026, 11, 30, 9), timedelta(minutes=30), ZONE, False, "FREQ=WEEKLY")
    group = stored(EventDraft("uid@herd", weekly, Content(title="Serie")))
    cancelled = {
        "id": ids.instance_id(MASTER, datetime(2026, 12, 7, 8, tzinfo=UTC)),
        "status": "cancelled",
        "recurringEventId": MASTER,
        "originalStartTime": {"dateTime": "2026-12-07T09:00:00+01:00", "timeZone": ZONE},
    }
    item = to_local(Group(group.master, (cancelled,)), zone=ZONE)
    assert item.draft is not None
    assert item.draft.series.exdates == (datetime(2026, 12, 7, 9),)
    assert item.draft.overrides == ()
    assert item.etag != to_local(group, zone=ZONE).etag  # the exception changes the etag


def test_google_only_forms_read_as_the_plan_says() -> None:
    master: dict[str, Any] = {
        "id": "remote1",
        "etag": '"7"',
        "status": "confirmed",
        "iCalUID": "abc@google.com",
        "summary": "Fremd\x07organisiert",
        "visibility": "confidential",
        "transparency": "opaque",
        "start": {"dateTime": "2026-12-03T10:00:00+01:00"},  # no zone: the calendar's
        "end": {"dateTime": "2026-12-03T11:30:00+01:00"},
        "organizer": {"email": "chef@example.org"},
        "attendees": [
            {"email": "chef@example.org", "organizer": True, "responseStatus": "accepted"},
            {"email": "ich@example.com", "self": True, "responseStatus": "tentative"},
            {"email": "raum@resource.calendar.google.com", "resource": True},
            {"email": "x@example.org", "optional": True, "responseStatus": "declined"},
        ],
        "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 15}]},
    }
    item = to_local(Group(master), zone="America/New_York", identity="Ich@Example.com")
    draft = item.draft
    assert draft is not None and item.remote_id == "remote1" and not item.organiser_is_self
    assert (draft.uid, draft.content.title) == ("abc@google.com", "Fremdorganisiert")
    assert draft.content.visibility is Visibility.PRIVATE and draft.content.busy
    assert draft.content.own is Response.TENTATIVE
    assert [a.email for a in draft.content.attendees] == ["chef@example.org", "x@example.org"]
    assert draft.content.attendees[1].role is Role.OPTIONAL
    assert draft.content.attendees[1].response is Response.DECLINED
    assert draft.organiser == "chef@example.org" and draft.alarms == (15,)
    assert draft.series.tzid == "America/New_York"
    assert draft.utc_start == datetime(2026, 12, 3, 9, tzinfo=UTC)
    assert draft.series.duration == timedelta(minutes=90)
    deleted = to_local(Group({"id": "remote1", "status": "cancelled"}), zone=ZONE)
    assert deleted.deleted and deleted.draft is None


def test_a_rule_we_cannot_take_reads_as_no_draft() -> None:
    master = {
        "id": "remote2",
        "etag": '"1"',
        "start": {"dateTime": "2026-12-03T10:00:00+01:00", "timeZone": ZONE},
        "end": {"dateTime": "2026-12-03T11:00:00+01:00", "timeZone": ZONE},
        "recurrence": ["RRULE:FREQ=HOURLY"],
    }
    item = to_local(Group(master), zone=ZONE)
    assert item.draft is None and not item.deleted and item.etag is not None
    broken = to_local(Group({"id": "remote3", "etag": '"1"', "start": {}}), zone=ZONE)
    assert broken.draft is None and not broken.deleted


def test_what_goes_out_keeps_remote_answers_and_sets_mine() -> None:
    content = Content(
        attendees=(AttendeeDraft("alt@example.org"), AttendeeDraft("neu@example.org", "Neu")),
        own=Response.ACCEPTED,
    )
    remote = [
        {"email": "Alt@Example.org", "responseStatus": "accepted"},
        {"email": "weg@example.org", "responseStatus": "accepted"},
        {"email": "ich@example.com", "self": True, "responseStatus": "needsAction"},
    ]
    out = attendees_out(content, remote, "ich@example.com")
    assert out == [
        {"email": "Alt@Example.org", "responseStatus": "accepted"},
        {"email": "ich@example.com", "self": True, "responseStatus": "accepted"},
        {"email": "neu@example.org", "displayName": "Neu", "responseStatus": "needsAction"},
    ]


def test_the_body_says_zone_rule_visibility_and_our_uid() -> None:
    weekly = Series(
        datetime(2026, 11, 30, 9),
        timedelta(minutes=30),
        ZONE,
        False,
        "FREQ=WEEKLY;BYDAY=MO",
        rdates=(datetime(2026, 12, 2, 9),),
        exdates=(datetime(2026, 12, 14, 9),),
    )
    draft = EventDraft("u@herd", weekly, Content(title="T"), alarms=(10,))
    body = to_remote(draft, (), None)
    assert body["start"] == {"dateTime": "2026-11-30T09:00:00+01:00", "timeZone": ZONE}
    assert body["end"] == {"dateTime": "2026-11-30T09:30:00+01:00", "timeZone": ZONE}
    assert body["recurrence"] == [
        "RRULE:FREQ=WEEKLY;BYDAY=MO",
        f"RDATE;TZID={ZONE}:20261202T090000",
        f"EXDATE;TZID={ZONE}:20261214T090000",
    ]
    assert (body["visibility"], body["transparency"], body["status"]) == (
        "default",
        "opaque",
        "confirmed",
    )
    assert body["extendedProperties"] == {"private": {"herdUid": "u@herd"}}
    assert body["reminders"] == {
        "useDefault": False,
        "overrides": [{"method": "popup", "minutes": 10}],
    }
    single = replace(draft, series=Series(datetime(2026, 12, 24), timedelta(days=1), None, True))
    assert to_remote(single, (), None)["end"] == {"date": "2026-12-25"}
    assert "recurrence" not in to_remote(single, (), None)
