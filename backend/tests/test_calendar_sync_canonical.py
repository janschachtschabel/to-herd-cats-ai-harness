"""The content hash of a linked event (plan M10 decision 14, task 13b): over the
reconciled fields only, the same whether read from stored rows or from a provider's
draft."""

import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from app.core.principal import PrincipalType
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical.drafts import AttendeeDraft, Content, EventDraft, OverrideDraft
from app.modules.calendars.recurrence import Series
from app.modules.calendars.sync import canonical

ORG = uuid.uuid4()


def _row(**fields: object) -> CalendarEvent:
    values: dict[str, object] = {
        "id": uuid.uuid4(),
        "org_id": ORG,
        "calendar_id": uuid.uuid4(),
        "space_id": uuid.uuid4(),
        "uid": "u-1@example.com",
        "title": "Planung",
        "description": "",
        "location": "",
        "all_day": False,
        "starts_at": datetime(2026, 11, 23, 9, 0, tzinfo=UTC),
        "ends_at": datetime(2026, 11, 23, 10, 0, tzinfo=UTC),
        "tzid": "Europe/Berlin",
        "rrule": None,
        "rdates": [],
        "exdates": [],
        "status": "confirmed",
        "visibility": "default",
        "busy": True,
        "organizer_type": PrincipalType.USER,
        "organizer_id": uuid.uuid4(),
        "sequence": 0,
        "version": 1,
    }
    values.update(fields)
    return CalendarEvent(**values)


def test_stored_rows_hash_like_their_draft() -> None:
    master = _row(rrule="FREQ=WEEKLY;COUNT=5", exdates=[datetime(2026, 12, 7, 10, 0)])
    override = _row(
        uid=master.uid,
        series_id=master.id,
        recurrence_id=datetime(2026, 11, 30, 10, 0),
        starts_at=datetime(2026, 11, 30, 10, 0, tzinfo=UTC),
        ends_at=datetime(2026, 11, 30, 11, 0, tzinfo=UTC),
        title="Verschoben",
    )
    addresses = {master.id: ["Gast@Example.com"]}
    draft = canonical.draft_of(master, [override], addresses)
    assert canonical.content_hash(master, [override], addresses) == canonical.draft_hash(draft)
    assert draft.content.attendees == (AttendeeDraft("Gast@Example.com"),)


def test_version_sequence_and_organiser_change_no_hash() -> None:
    before = canonical.content_hash(_row(), [])
    assert canonical.content_hash(_row(version=7, sequence=3, organizer_email="x@y.z"), []) == (
        before
    )


def test_every_reconciled_field_changes_the_hash() -> None:
    base = _row()
    before = canonical.content_hash(base, [])
    changes: list[dict[str, object]] = [
        {"title": "Anders"},
        {"description": "Text"},
        {"location": "Raum 2"},
        {"status": "tentative"},
        {"visibility": "private"},
        {"busy": False},
        {"ends_at": datetime(2026, 11, 23, 11, 0, tzinfo=UTC)},
        {"starts_at": datetime(2026, 11, 23, 8, 0, tzinfo=UTC)},
        {"rrule": "FREQ=DAILY;COUNT=2"},
    ]
    for change in changes:
        assert canonical.content_hash(_row(**change), []) != before, change
    assert canonical.content_hash(base, [], {base.id: ["a@b.c"]}) != before


def test_addresses_hash_by_their_folded_form_in_any_order() -> None:
    row = _row()
    one = canonical.content_hash(row, [], {row.id: ["A@b.c", "d@e.f"]})
    assert canonical.content_hash(row, [], {row.id: ["d@e.f", "a@B.c"]}) == one


def test_a_single_event_hashes_by_its_instant_whatever_its_zone() -> None:
    row = _row()
    draft = canonical.draft_of(row, [], {})
    in_utc = replace(
        draft, series=replace(draft.series, start=datetime(2026, 11, 23, 9, 0), tzid="UTC")
    )
    assert canonical.draft_hash(in_utc) == canonical.content_hash(row, [])


def test_busy_only_hashes_times_status_and_busy_alone() -> None:
    a = canonical.content_hash(_row(), [], busy_only=True)
    assert canonical.content_hash(_row(title="X", description="Y"), [], busy_only=True) == a
    assert canonical.content_hash(_row(busy=False), [], busy_only=True) != a


def test_busy_only_drafts_keep_no_content() -> None:
    series = Series(datetime(2026, 11, 23, 10, 0), timedelta(hours=1), "Europe/Berlin", False)
    content = Content(
        title="Arzt", location="Praxis", description="Befund", attendees=(AttendeeDraft("a@b.c"),)
    )
    override = OverrideDraft(datetime(2026, 11, 30, 10, 0), series, content)
    draft = EventDraft("u", series, content, organiser="o@p.q", overrides=(override,), alarms=(10,))
    bare = canonical.busy_draft(draft)
    for kept in (bare.content, bare.overrides[0].content):
        assert (kept.title, kept.location, kept.description, kept.attendees) == ("", "", "", ())
    assert bare.organiser is None and bare.alarms == ()
    assert bare.series == series


def test_the_kept_version_names_the_content() -> None:
    kept = canonical.kept(canonical.draft_of(_row(title="Planung"), [], {}))
    assert kept["uid"] == "u-1@example.com"
    assert kept["event"]["title"] == "Planung"
    assert kept["event"]["at"] == "2026-11-23T09:00:00+00:00"


def test_a_failure_code_that_is_no_short_code_of_ours_is_failed_whole() -> None:
    """Review R13b-7: never cut into a new string, never text of an answer."""
    from app.modules.calendars.sync.provider import FAILED, Unavailable

    assert Unavailable("calendar_sync.http_503").code == "calendar_sync.http_503"
    assert Unavailable("calendar_sync." + "x" * 80).code == FAILED
    assert Unavailable("Service Unavailable").code == FAILED
    assert Unavailable("calendar_sync.http 503\n").code == FAILED
    assert Unavailable().code == "calendar_sync.unavailable"
