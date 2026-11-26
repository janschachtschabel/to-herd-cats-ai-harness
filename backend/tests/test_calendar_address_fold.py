"""R7b-7: addresses are compared as the unique index `lower(email)` folds them, so a
pair the index holds for one never reaches it as two; an event the database still
refuses by a constraint is skipped by itself as `ical.event_rejected`."""

import sys
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars import import_people
from app.modules.calendars.attendee_models import fold_address
from tests.factories import MakeUser
from tests.factories_calendar import new_event, window
from tests.factories_ical import ics, import_ics, vevent
from tests.factories_invitations import put_attendees
from tests.factories_spaces import MakeSpace
from tests.test_review_7b import NOV, _team

SAMPLES = ["Anna@Example.ORG", "İ@example.org", "ΑΣ@example.org", "K@x.org", "ẞ@x.org", "Ω@x"]


def test_each_character_folds_to_one() -> None:
    """One for one, like PostgreSQL's `lower`: `str.lower` gives two characters for
    U+0130 alone, which `fold_address` maps to `i` as the simple case mapping does."""
    longer = [
        c
        for c in range(sys.maxunicode + 1)
        if not 0xD800 <= c <= 0xDFFF and len(chr(c).lower()) != 1
    ]
    assert longer == [0x130]
    assert all(len(fold_address(chr(c))) == 1 for c in (0x130, 0x3A3, 0x212A))


async def test_the_fold_is_the_databases(session: AsyncSession) -> None:
    for sample in SAMPLES:
        folded = await session.scalar(text("SELECT lower(:x)"), {"x": sample})
        assert fold_address(sample) == folded, sample


async def test_addresses_the_index_holds_for_one_are_named_twice_in_the_app(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    made = await new_event(client, calendar_id)
    twice = [{"type": "email", "email": e} for e in ("ΑΣ@example.org", "ασ@example.org")]
    r = await put_attendees(client, made, twice, made["version"])
    assert r.status_code == 422 and r.json()["error"]["code"] == "event.attendee_duplicate"


async def test_an_event_the_database_refuses_is_skipped_alone(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(import_people, "fold_address", str.lower)  # as before the fix
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    data = ics(
        vevent("a@example.com", "ATTENDEE:mailto:İ@example.org", "ATTENDEE:mailto:i@example.org"),
        vevent("b@example.com", "SUMMARY:B"),
    )
    result = await import_ics(client, calendar_id, data)
    assert result["created"] == 1 and result["skipped"] == {"ical.event_rejected": 1}, result
    assert [o["title"] for o in await window(client, *NOV)] == ["B"]


async def test_a_pair_the_database_alone_holds_for_one_is_named_twice(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A database whose `lower` folds more than `fold_address` (ICU: `İ` to `i̇`) lets
    a pair pass Python that its index refuses: the PUT is 422 as for any duplicate,
    never 500, and the event stays as it was. Forced here by folding nothing."""
    from app.modules.calendars import attendee_lists

    monkeypatch.setattr(attendee_lists, "fold_address", lambda email: email)
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    made = await new_event(client, calendar_id)
    twice = [{"type": "email", "email": e} for e in ("Anna@example.org", "anna@example.org")]
    r = await put_attendees(client, made, twice, made["version"])
    assert r.status_code == 422 and r.json()["error"]["code"] == "event.attendee_duplicate"
    after = (await client.get(f"/api/events/{made['id']}")).json()
    assert after["version"] == made["version"]
    one = [{"type": "email", "email": "anna@example.org"}]
    assert (await put_attendees(client, made, one, made["version"])).status_code == 200
