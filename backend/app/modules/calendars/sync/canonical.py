"""The reconciled content of a linked event and its hash (plan M10 decision 14, task
13b): pure.

The hash covers what is reconciled with a provider: the times (a single event or an
override by its instant and length, an all-day one by its first day and number of
days, a series by its wall start in its zone, rule, extra and deleted dates), the
title, place, text, status, visibility, `busy` and the external addresses (folded,
in any order), for the series and each override by its recurrence id, and the
account's person's own answer where she is invited (`Content.own`, task 14: it goes
out). Not: the `version`, `sequence`, the organiser, reminders, nor the system's other
people and agents as attendees, so a reminder or someone else's answer neither sends
nor conflicts (M5).

Stored rows are first made the draft a provider would be sent (`draft_of`), so a
row's hash and its draft's are one computation (`content_hash` = `draft_hash` of
`draft_of`). `busy_only` hashes the times, status and `busy` alone (decision 12: such
a link stores no content, `busy_draft`). `kept` is the same structure as plain data:
the local version a conflict keeps (`calendar_sync_conflict.kept`).
"""

import hashlib
import json
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from typing import Any

from app.modules.calendars.attendee_models import fold_address
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_times import placed_series
from app.modules.calendars.ical.drafts import (
    AttendeeDraft,
    Content,
    EventDraft,
    OverrideDraft,
    Response,
    Status,
    Visibility,
)
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_rule import check_rule
from app.modules.calendars.recurrence_series import instant

type Addresses = Mapping[uuid.UUID, Sequence[str]]
type Answers = Mapping[uuid.UUID, Response]


def _content(row: CalendarEvent, addresses: Sequence[str], own: Response | None) -> Content:
    return Content(
        title=row.title,
        location=row.location,
        description=row.description,
        status=Status(row.status),
        visibility=Visibility(row.visibility),
        busy=row.busy,
        sequence=row.sequence,
        attendees=tuple(AttendeeDraft(email) for email in addresses),
        own=own,
    )


def draft_of(
    master: CalendarEvent,
    overrides: Sequence[CalendarEvent],
    addresses: Addresses,
    *,
    left_out: Sequence[datetime] = (),
    own: Answers | None = None,
) -> EventDraft:
    """The stored series (or single event) and its live overrides as a provider is
    sent them; `addresses`: the external addresses of each row by its id; `left_out`:
    occurrences (recurrence ids) of overrides not sent, written as EXDATEs; `own`: the
    account's person's answer on each row she is invited to, by its id.
    `SeriesInvalid` if a stored row no longer reads."""
    answers = own or {}
    series = placed_series(master)
    if left_out:
        series = replace(series, exdates=tuple(sorted({*series.exdates, *left_out})))
    parts = sorted(
        (o for o in overrides if o.deleted_at is None and o.recurrence_id is not None),
        key=lambda o: o.recurrence_id or o.starts_at,
    )
    return EventDraft(
        uid=master.uid,
        series=series,
        content=_content(master, addresses.get(master.id, ()), answers.get(master.id)),
        organiser=master.organizer_email,
        overrides=tuple(
            OverrideDraft(
                o.recurrence_id,
                placed_series(o),
                _content(o, addresses.get(o.id, ()), answers.get(o.id)),
            )
            for o in parts
            if o.recurrence_id is not None
        ),
    )


def busy_draft(draft: EventDraft) -> EventDraft:
    """What a `busy_only` link stores of a remote event: its times, status and `busy`."""

    def bare(content: Content) -> Content:
        return Content(status=content.status, busy=content.busy)

    return replace(
        draft,
        content=bare(draft.content),
        organiser=None,
        alarms=(),
        overrides=tuple(replace(o, content=bare(o.content)) for o in draft.overrides),
    )


def _times(series: Series, *, recurring: bool) -> dict[str, Any]:
    if recurring:
        return {
            "start": series.start.isoformat(),
            "seconds": series.duration.total_seconds(),
            "zone": series.tzid,
            "all_day": series.all_day,
            "rule": check_rule(series.rrule) if series.rrule else None,
            "rdates": sorted(w.isoformat() for w in series.rdates),
            "exdates": sorted(w.isoformat() for w in series.exdates),
        }
    if series.all_day:
        return {"day": series.start.date().isoformat(), "days": series.duration.days}
    return {
        "at": instant(series, series.start).isoformat(),
        "seconds": series.duration.total_seconds(),
    }


def _said(content: Content, *, busy_only: bool) -> dict[str, Any]:
    said: dict[str, Any] = {"status": content.status.value, "busy": content.busy}
    if busy_only:
        return said
    if content.own is not None:  # absent otherwise: hashes kept before task 14 hold
        said["own"] = content.own.value
    return said | {
        "title": content.title,
        "location": content.location,
        "description": content.description,
        "visibility": content.visibility.value,
        "addresses": sorted({fold_address(a.email) for a in content.attendees}),
    }


def _canon(draft: EventDraft, *, busy_only: bool) -> dict[str, Any]:
    series = draft.series
    recurring = series.rrule is not None or bool(series.rdates)
    return {
        "uid": draft.uid,
        "event": _times(series, recurring=recurring) | _said(draft.content, busy_only=busy_only),
        "overrides": {
            o.recurrence_id.isoformat(): _times(o.series, recurring=False)
            | _said(o.content, busy_only=busy_only)
            for o in draft.overrides
        },
    }


def draft_hash(draft: EventDraft, *, busy_only: bool = False) -> bytes:
    data = json.dumps(_canon(draft, busy_only=busy_only), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(data.encode()).digest()


def content_hash(
    master: CalendarEvent,
    overrides: Sequence[CalendarEvent],
    addresses: Addresses | None = None,
    *,
    busy_only: bool = False,
) -> bytes:
    return draft_hash(draft_of(master, overrides, addresses or {}), busy_only=busy_only)


def kept(draft: EventDraft) -> dict[str, Any]:
    """The version a conflict keeps (read-only for its person)."""
    return _canon(draft, busy_only=False)
