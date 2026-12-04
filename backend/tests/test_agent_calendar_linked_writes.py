"""Task 19 with the M10b rules for linked calendars (review "Interplay with
m10b-fix-a", items 2 and 5): the writing tools judge a linked calendar by
`linked_writes.write_refusal` (her own `two_way` link that is `ok`, else
`calendar.read_only`), and `invite_external` adds addresses where Google tells them
(`DeliveryRepository.delivery`: `provider`, or `pending` until the next round), never
where nothing sends them (`not_sent`)."""

from dataclasses import replace

import pytest
from pydantic import SecretStr

from app.core.config import get_settings
from app.modules.agents.toolbox.calendar_write_checks import NOT_DELIVERED
from app.modules.calendars.models import Calendar
from app.modules.calendars.sync.models import LinkStatus
from tests.factories_agent_calendar import ctx_in
from tests.factories_agents import Bench
from tests.factories_calendar import new_event
from tests.factories_calendar_writing import by_run, create, invite_external
from tests.factories_linked_google import google_event, link_of, linked
from tests.factories_purposes import sync_on

TOO_LARGE = "Refused (calendar.read_only)."


async def _unsent(bench: Bench) -> tuple[Calendar, str]:
    """Her two-way linked calendar and an event there not yet sent to Google."""
    await sync_on(bench.people.admin)
    with pytest.MonkeyPatch.context() as patch:  # its connector's secret is stored `enc:`
        patch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))
        calendar = await linked(bench.session, bench.people.users["alice"])
    made = await new_event(bench.people.alice, calendar.id, title="Noch nicht gesendet")
    return calendar, made["id"]


async def test_alone_and_released_a_run_writes_her_two_way_linked_calendar(
    bench: Bench,
) -> None:
    """Item 5: written as her (M10b-A-4 compares the principal, the narrowed actor
    keeps hers); the same call where the link turned `too_large` is read-only
    (M10b-A-5), and so is one before her release."""
    calendar, _ = await google_event(bench)
    ctx = await ctx_in(bench)  # alone with Alice
    released = replace(ctx, released=True)
    done = await create(released, calendar.id, title="Vom Agenten")
    assert not done.failed, done.text
    [row] = await by_run(bench.session, ctx.run.id)
    assert row.calendar_id == calendar.id
    assert row.organizer_id == bench.people.users["alice"].id
    link = await link_of(bench.session, calendar)
    link.state = LinkStatus.TOO_LARGE
    await bench.session.flush()
    assert (await create(released, calendar.id, title="Zweiter")).text == TOO_LARGE
    assert [r.title for r in await by_run(bench.session, ctx.run.id)] == ["Vom Agenten"]


async def test_invite_external_adds_addresses_google_tells_now_or_with_its_next_round(
    bench: Bench,
) -> None:
    """Item 2: an event not yet sent (`pending`) takes the addresses (Google tells them
    with its next round); the same calendar's link `too_large` sends nothing
    (`not_sent`): refused."""
    calendar, event_id = await _unsent(bench)
    released = replace(await ctx_in(bench), released=True)
    done = await invite_external(released, event_id, 1, "gast@example.org")
    assert not done.failed, done.text
    items = (await bench.people.alice.get(f"/api/events/{event_id}/attendees")).json()["items"]
    assert [(a["email"], a["delivery"]) for a in items] == [("gast@example.org", "pending")]
    link = await link_of(bench.session, calendar)
    link.state = LinkStatus.TOO_LARGE
    await bench.session.flush()
    version = int(done.text.split("version ")[1].rstrip(")."))
    refused = await invite_external(released, event_id, version, "zweite@example.org")
    assert refused.text == NOT_DELIVERED
