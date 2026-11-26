"""What a calendar feed holds (plan M10 task 8a, decisions 3 and 11): what its person
may list at every fetch (never admin power), "Meine Termine" across calendars, busy
times alone for a busy-only feed, deleted events as cancelled, an occurrence one is
invited to alone as that occurrence."""

import re
import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import Principal
from app.modules.calendars import feed_event_repository, feed_serving
from app.modules.calendars.feed_auth import Resolved
from app.modules.calendars.feed_event_repository import FeedEventRepository
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.ical import reading
from app.modules.users.models import User
from tests.factories import MakeUser, login
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_feeds import feeds_on, fetch, new_feed, unfolded
from tests.factories_spaces import MakeSpace, personal_space_of

BUSY_UID = re.compile(r"^UID:([0-9a-f]{32}@busy\.invalid)\r?$", re.M)


async def _feed_text(client: AsyncClient, feed: dict[str, Any]) -> str:
    got = await fetch(client, feed["id"], feed["secret"])
    assert got.status_code == 200, got.text
    return unfolded(got)


async def _attendees(client: AsyncClient, event: dict[str, Any], people: list[User]) -> None:
    current = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    body = {"version": current, "attendees": [{"type": "user", "id": str(p.id)} for p in people]}
    r = await client.put(f"/api/events/{event['id']}/attendees", json=body)
    assert r.status_code == 200, r.text


async def test_a_feed_follows_its_persons_rights_at_every_call(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_user: MakeUser,
    make_space: MakeSpace,
    make_client: Any,
    client: AsyncClient,
) -> None:
    await feeds_on(owner)
    organiser = await make_user()
    team = await make_space("team", members=[(member, "viewer"), (organiser, "moderator")])
    elsewhere = await make_space("team", members=[(organiser, "moderator")])
    theirs = await logged_in(make_client, organiser)
    calendar = await new_calendar(theirs, team.id, "Team")
    hidden = await new_calendar(theirs, elsewhere.id, "Dort")
    await new_event(theirs, calendar["id"], title="Planung")
    invite = await new_event(theirs, hidden["id"], title="Einladung")
    team_feed = await new_feed(member_client, calendar_id=calendar["id"])
    mine = await new_feed(member_client)

    text = await _feed_text(client, team_feed)
    assert "SUMMARY:Planung" in text and "X-WR-CALNAME:Team" in text
    assert "Einladung" not in text and "Einladung" not in await _feed_text(client, mine)

    await _attendees(theirs, invite, [member])  # invited: in "Meine Termine" now
    assert "SUMMARY:Einladung" in await _feed_text(client, mine)
    assert "Einladung" not in await _feed_text(client, team_feed)

    left = await owner.delete(f"/api/spaces/{team.id}/members/user/{member.id}")
    assert left.status_code == 204, left.text
    text = await _feed_text(client, team_feed)  # no longer a member: nothing of it
    assert "VEVENT" not in text and "Team" not in text
    await _attendees(theirs, invite, [])
    assert "VEVENT" not in await _feed_text(client, mine)


async def test_an_admins_feed_holds_only_their_own_calendars(
    owner: AsyncClient,
    owner_user: User,
    make_user: MakeUser,
    make_space: MakeSpace,
    make_client: Any,
    client: AsyncClient,
    secret_key: None,
) -> None:
    await feeds_on(owner)
    organiser = await make_user()
    shared = await make_space("team", members=[(owner_user, "viewer"), (organiser, "moderator")])
    other = await make_space("team", members=[(organiser, "moderator")])
    theirs = await logged_in(make_client, organiser)
    calendar = await new_calendar(theirs, shared.id, "Gemeinsam")
    foreign = await new_calendar(theirs, other.id, "Fremd")
    await new_event(theirs, calendar["id"], title="Offen")
    await new_event(theirs, calendar["id"], title="Vertraulich", visibility="private")
    await new_event(theirs, foreign["id"], title="Anderswo")
    text = await _feed_text(client, await new_feed(owner, calendar_id=calendar["id"]))
    assert "SUMMARY:Offen" in text
    assert "Vertraulich" not in text and len(BUSY_UID.findall(text)) == 1  # busy, as anyone's
    assert "Anderswo" not in text
    assert "VEVENT" not in await _feed_text(client, await new_feed(owner))


async def test_a_busy_only_feed_carries_no_content(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    session: AsyncSession,
    client: AsyncClient,
    secret_key: None,
) -> None:
    await feeds_on(owner)
    space = await personal_space_of(session, member)
    calendar = await new_calendar(member_client, space.id, "Privat")
    made = await new_event(
        member_client, calendar["id"], title="Arzt", location="Praxis", rrule="FREQ=DAILY;COUNT=3"
    )
    busy = await new_feed(member_client, calendar_id=calendar["id"], busy_only=True)
    text = await _feed_text(client, busy)
    assert "Arzt" not in text and "Praxis" not in text and made["uid"] not in text
    assert "CLASS:PRIVATE" in text and "RRULE:FREQ=DAILY;COUNT=3" in text
    [uid] = BUSY_UID.findall(text)
    assert BUSY_UID.findall(await _feed_text(client, busy)) == [uid]  # stable
    other = await new_feed(member_client, busy_only=True)  # "Meine Termine": she organises
    assert BUSY_UID.findall(await _feed_text(client, other)) not in ([uid], [])
    export = await member_client.get(f"/api/calendars/{calendar['id']}/export.ics")
    assert uid not in export.text  # never joinable with her export
    full = await _feed_text(client, await new_feed(member_client, calendar_id=calendar["id"]))
    assert "SUMMARY:Arzt" in full and made["uid"] in full


async def test_a_deleted_event_goes_as_cancelled(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    session: AsyncSession,
    client: AsyncClient,
) -> None:
    await feeds_on(owner)
    space = await personal_space_of(session, member)
    calendar = await new_calendar(member_client, space.id, "Privat")
    gone = await new_event(member_client, calendar["id"], title="Abgesagt")
    kept = await new_event(member_client, calendar["id"], title="Bleibt")
    r = await member_client.delete(f"/api/events/{gone['id']}", params={"version": gone["version"]})
    assert r.status_code == 204, r.text
    feed = await new_feed(member_client, calendar_id=calendar["id"])
    parsed = reading.parse(
        (await fetch(client, feed["id"], feed["secret"])).content, default_zone="UTC", limit=10
    )
    by_uid = {e.uid: e for e in parsed.events}
    assert by_uid[gone["uid"]].content.status == "cancelled"
    assert by_uid[gone["uid"]].content.title == ""  # times only
    assert by_uid[kept["uid"]].content.title == "Bleibt"


async def test_an_occurrence_one_is_invited_to_alone_goes_as_that_occurrence(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    session: AsyncSession,
    make_user: MakeUser,
    make_space: MakeSpace,
    make_client: Any,
    client: AsyncClient,
) -> None:
    await feeds_on(owner)
    organiser = await make_user()
    space = await make_space("team", members=[(organiser, "moderator")])
    theirs = await logged_in(make_client, organiser)
    calendar = await new_calendar(theirs, space.id, "Reihe")
    series = await new_event(theirs, calendar["id"], title="Woche", rrule="FREQ=WEEKLY;COUNT=4")
    changed = await theirs.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        json={"title": "Diese Woche", "version": series["version"]},
    )
    assert changed.status_code == 200, changed.text
    await _attendees(theirs, changed.json()["event"], [member])
    text = await _feed_text(client, await new_feed(member_client))
    assert text.count("BEGIN:VEVENT") == 1 and "SUMMARY:Diese Woche" in text
    assert "RECURRENCE-ID;TZID=Europe/Berlin:20261130T100000" in text
    assert f"UID:{series['uid']}" in text and "RRULE:FREQ=WEEKLY" not in text

    # It is lone only while its series is not in the feed (the NOT EXISTS, R8a-4).
    actor = Actor(member.org_id, Principal.user(member.id), member.system_role, frozenset())
    rule = feed_serving.rule_of(Resolved(actor, CalendarFeed(user_id=member.id)))
    lone = FeedEventRepository(session, member.org_id)
    assert [e.id for e, _, _ in await lone.lone_page(rule, None)] == [
        uuid.UUID(changed.json()["event"]["id"])
    ]
    await _attendees(theirs, series, [member])
    assert await lone.lone_page(rule, None) == []
    text = await _feed_text(client, await new_feed(member_client))
    assert text.count("BEGIN:VEVENT") == 2 and "RRULE:FREQ=WEEKLY" in text


async def test_a_feed_streams_page_by_page(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    session: AsyncSession,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await feeds_on(owner)
    monkeypatch.setattr(feed_event_repository, "FEED_PAGE", 2)
    space = await personal_space_of(session, member)
    calendar = await new_calendar(member_client, space.id, "Viele")
    titles = [f"Termin {n}" for n in range(5)]
    for title in titles:
        await new_event(member_client, calendar["id"], title=title)
    text = await _feed_text(client, await new_feed(member_client, calendar_id=calendar["id"]))
    assert text.count("BEGIN:VEVENT") == 5
    assert all(f"SUMMARY:{t}" in text for t in titles)


async def test_a_feed_streams_on_its_own_session(
    real_db: Any, make_real_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On the production boundary: the request's session (the token check) ends before
    the body is sent, the stream reads on a session of its own, a page at a time."""
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    await feeds_on(owner)
    member = await make_real_client(csrf=True)
    await login(member, real_db.member_email)
    [mine] = (await member.get("/api/calendars")).json()["items"]
    for n in range(3):
        await new_event(member, mine["id"], title=f"Termin {n}")
    monkeypatch.setattr(feed_event_repository, "FEED_PAGE", 2)
    feed = await new_feed(member, calendar_id=mine["id"])
    anonymous = await make_real_client()
    text = await _feed_text(anonymous, feed)
    assert text.count("BEGIN:VEVENT") == 3 and text.endswith("END:VCALENDAR\r\n")
