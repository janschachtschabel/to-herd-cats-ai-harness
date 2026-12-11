"""A change of a calendar itself is announced live (review M10c-C-4): making, changing
and archiving a calendar (also through a subscription or a link), letting a linked
calendar go with its events kept and a link's new mode each write one outbox event,
ids only (the space's and the calendar's), which goes out as `calendar.changed` to the
space's members (`live.TYPES`)."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event, EventOutbox
from app.modules.calendars.live import TYPES, live_event
from tests.factories import MakeUser
from tests.factories_calendar_accounts import LINKS, Syncing, connect, link, syncing
from tests.factories_invitations import team
from tests.factories_spaces import MakeSpace
from tests.factories_subscriptions_api import Moderated, subscribe

__all__ = ["syncing"]


async def _kinds(session: AsyncSession, calendar_id: object) -> list[str]:
    rows = await session.scalars(
        select(EventOutbox)
        .where(EventOutbox.subject_id == uuid.UUID(str(calendar_id)))
        .order_by(EventOutbox.id)
    )
    found = []
    for row in rows.all():
        assert row.payload == {"calendar_id": str(calendar_id)}  # ids only
        live = live_event(Event.of(row))
        assert live is not None and (live.name, live.space_id, live.calendar_id) == (
            "calendar.changed",
            row.space_id,
            row.subject_id,
        )
        found.append(row.type)
    return found


async def test_making_changing_and_archiving_a_calendar_go_out_live(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    t = await team(make_client, make_user, make_space)
    url = f"/api/calendars/{t.calendar['id']}"
    same = await t.organiser_client.patch(
        url, json={"name": "Team", "version": t.calendar["version"]}
    )
    assert same.status_code == 200, same.text  # changes nothing: nothing announced
    renamed = await t.organiser_client.patch(
        url, json={"name": "Neu", "color": "green", "version": t.calendar["version"]}
    )
    assert renamed.status_code == 200, renamed.text
    gone = await t.organiser_client.delete(url, params={"version": renamed.json()["version"]})
    assert gone.status_code == 204, gone.text
    assert await _kinds(session, t.calendar["id"]) == [
        "calendar.created",
        "calendar.updated",
        "calendar.archived",
    ]
    assert {"calendar.created", "calendar.updated", "calendar.archived"} <= set(TYPES)


async def test_a_subscription_made_and_removed_goes_out_live(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    base = f"/api/calendar-subscriptions/{made['id']}"
    now = (await moderated.client.get(base)).json()
    gone = await moderated.client.delete(base, params={"version": now["version"]})
    assert gone.status_code == 204, gone.text
    assert await _kinds(session, made["calendar_id"]) == ["calendar.created", "calendar.archived"]


async def test_linking_a_mode_and_letting_go_with_the_events_go_out_live(
    syncing: Syncing, session: AsyncSession
) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    r = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "read_only", "version": linked["version"]}
    )
    assert r.status_code == 200, r.text
    gone = await syncing.client.delete(f"{LINKS}/{linked['id']}", params={"keep_events": True})
    assert gone.status_code == 204, gone.text
    assert await _kinds(session, linked["calendar_id"]) == [
        "calendar.created",
        "calendar.updated",  # the mode: what the calendar offers changed
        "calendar.updated",  # kept as a local calendar: writable now
    ]
