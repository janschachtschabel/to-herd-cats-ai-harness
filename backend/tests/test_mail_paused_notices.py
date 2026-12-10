"""Plan M11 task 15a (decision 25): who is told `mail_paused`, and when. Only on the
turn: a refused call or "Prüfen" turns a usable mailbox `needs_reconnect` (once, not
again while it stays so), a moved mail app takes the access, a resumed mailbox comes
back waiting for a new password (review M11 R3-3), and the intake's pause after
failures (task 15b) through `notifications.paused`."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.mail import backoff, ending, notifications
from app.modules.mail.models import MailboxState, PauseCode
from app.modules.mail.provider import NotAuthorized
from app.modules.messaging.notification_models import Notification
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_mail import USER, MailStubs
from tests.factories_mailboxes import (
    _mail_stubs,
    connect_imap,
    mail_egress,
    mail_stubs,
    mailing,
    of,
    row,
    secret_key,
)
from tests.factories_spaces import MakeSpace

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


async def told(session: AsyncSession, mailbox_id: object) -> list[tuple[object, str]]:
    rows = await session.execute(
        select(Notification.user_id, Notification.reason)
        .where(Notification.mailbox_id == mailbox_id)
        .order_by(Notification.user_id)
    )
    return [(u, r) for u, r in rows.all()]


async def test_a_refused_call_tells_the_owner_once_on_the_turn(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await row(session, (await connect_imap(people.alice, mailing))["id"])
    assert box is not None
    for _ in range(2):
        await backoff.after_call(
            session, box.id, NotAuthorized(), NOW, route_version=box.route_version
        )
    assert await told(session, box.id) == [(people.users["alice"].id, "mail_paused")]
    (notice,) = (
        await session.scalars(select(Notification).where(Notification.mailbox_id == box.id))
    ).all()
    (event,) = (
        await session.scalars(
            select(EventOutbox).where(
                EventOutbox.type == "notification.created", EventOutbox.subject_id == notice.id
            )
        )
    ).all()
    assert event.actor_type == "system" and USER not in str(event.payload)


async def test_a_refusal_of_an_old_route_tells_nobody(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await row(session, (await connect_imap(people.alice, mailing))["id"])
    assert box is not None
    stale = box.route_version - 1
    await backoff.after_call(session, box.id, NotAuthorized(), NOW, route_version=stale)
    assert await told(session, box.id) == []


async def test_checking_a_refused_password_tells_the_spaces_moderators(
    people: People, mailing: MailStubs, session: AsyncSession, make_space: MakeSpace
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.EDITOR), (bob, SpaceRole.MODERATOR)]
    )
    made = await connect_imap(people.bob, mailing, space_id=team.id, label="Team")
    del mailing.imap["tls"].state.users[USER]
    for _ in range(2):
        r = await people.bob.post(f"{of(made['id'])}/check")
        assert r.status_code == 200, r.text
        assert r.json()["state"] == "needs_reconnect"
    assert await told(session, made["id"]) == [(bob.id, "mail_paused")]


async def test_a_moved_app_and_the_intakes_pause_tell(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await row(session, (await connect_imap(people.alice, mailing))["id"])
    assert box is not None
    await ending.access_lost(session, [box])
    assert (box.state, box.last_code) == ("needs_reconnect", ending.ACCESS_LOST)
    assert await told(session, box.id) == [(people.users["alice"].id, "mail_paused")]
    other = await row(session, (await connect_imap(people.alice, mailing))["id"])
    assert other is not None
    other.state, other.pause_code = MailboxState.PAUSED.value, PauseCode.FAILURES.value
    assert await notifications.paused(session, other, "mail.unreachable") == 1
    assert other.last_code == "mail.unreachable"


async def test_a_mailbox_resumed_waiting_for_a_password_tells_then(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    waiting = await row(session, (await connect_imap(people.alice, mailing))["id"])
    fine = await row(session, (await connect_imap(people.alice, mailing))["id"])
    assert waiting is not None and fine is not None
    await switch_on(people.admin, drive=None, mail=False)
    await session.refresh(waiting)
    waiting.last_code = "mail.auth_failed"  # refused before the pause: noted, not told
    await session.flush()
    assert await told(session, waiting.id) == []
    await switch_on(people.admin, drive=None, mail=True)
    assert await told(session, waiting.id) == [(people.users["alice"].id, "mail_paused")]
    assert await told(session, fine.id) == []
