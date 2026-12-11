"""Module review M10b, area B: one remote calendar two people of the installation both
link (a shared team calendar at Google). Proof for M10b-B-1; fails on 85037bd."""

from app.modules.calendars.attendee_models import Response
from app.modules.calendars.sync.models import CalendarEventLink
from tests.factories_calendar_sync import clock, masters
from tests.factories_copies import (
    SINGLE,
    answer,
    google_for,
    invite,
    make_event,
    masters_in,
    synced,
    user_id,
)
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]

TEAM = "team@group.calendar.example.com"


async def test_b1_an_invitees_copy_is_never_the_organisers_own_remote_event(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Olga's event lives in her two-way link to the team calendar; Anna, invited, has
    the same remote calendar as her copy target. Both are woken by the one change, and
    both send under `remote_id_for(event, 0)`: whoever comes second meets the id held
    and takes the object for her own earlier attempt (I13). Anna's copy and Olga's
    event are then one remote object: Anna's decline deletes it at Google (with
    `sendUpdates=all`: the guest gets a cancellation), and Olga's next read deletes
    her event here."""
    olga = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    hers = await google_for(real_db, google_egress, oauth_stub, clock, olga, TEAM, target=False)
    copies = await google_for(real_db, google_egress, oauth_stub, clock, anna, TEAM)
    event_id = await make_event(real_db, hers.calendar_id, olga, "Kundentermin", SINGLE)
    await invite(real_db, event_id, [anna], emails=("gast@example.org",))
    rid = CalendarEventLink.remote_id_for(event_id, 0)

    # Anna's round reaches Google first (her read saw nothing of the event yet).
    assert (await synced(real_db, google_egress, copies, clock)).outcome == "synced"
    assert (await synced(real_db, google_egress, hers, clock)).outcome == "synced"
    held = masters_in(google_egress, TEAM)
    assert len(held) == 2, "the copy and the event are two objects at Google"
    assert rid in held

    await answer(real_db, event_id, anna, Response.DECLINED)
    await synced(real_db, google_egress, copies, clock)
    await synced(real_db, google_egress, hers, clock)
    assert [e.title for e in await masters(real_db, hers.calendar_id)] == ["Kundentermin"]


async def test_b1_two_invitees_with_one_remote_copy_target_do_not_share_a_copy(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Anna and Ben both chose the shared team calendar as the target of their copies,
    and one invitation wakes both accounts at once. Ben's round has read the calendar
    when Anna's copy arrives there; his own insert then meets her object under
    `remote_id_for(event, 0)`, takes it for his own lost attempt and "updates" it.
    Anna declines: her copy is withdrawn, the one object deleted; Ben's next read
    finds "his" copy deleted there, which counts as his decline."""
    from app.modules.calendars.sync.engine import sync_account
    from tests.factories_copies import local_calendar, new_person, response_of
    from tests.factories_google import provider_for

    olga = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    ben = await new_person(real_db, "ben")
    annas = await google_for(real_db, google_egress, oauth_stub, clock, anna, TEAM)
    bens = await google_for(real_db, google_egress, oauth_stub, clock, ben, TEAM)
    event_id = await make_event(
        real_db, await local_calendar(real_db, olga), olga, "Jour fixe", SINGLE
    )
    await invite(real_db, event_id, [anna, ben])

    inner = provider_for(google_egress)

    class AnnaInBetween:
        """Ben's provider: Anna's whole round runs after his read, before his send."""

        done = False

        def __getattr__(self, name: str) -> object:
            return getattr(inner, name)

        async def put(self, *args: object, **kwargs: object) -> object:
            if not self.done:
                self.done = True
                assert (await synced(real_db, google_egress, annas, clock)).outcome == "synced"
            return await inner.put(*args, **kwargs)  # type: ignore[arg-type]

    first = await sync_account(real_db.database, bens.account_id, AnnaInBetween(), clock)  # type: ignore[arg-type]
    assert first.outcome == "synced"
    await answer(real_db, event_id, anna, Response.DECLINED)
    for at in (annas, bens):
        await synced(real_db, google_egress, at, clock)
    assert await response_of(real_db, event_id, ben) == Response.NEEDS_ACTION  # he said nothing
