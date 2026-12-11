"""Proof of the review of M11 Task 15b against a Gmail team mailbox (R15b-6); fails at
19796c6."""

from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import intake_switch, metrics
from app.modules.oauth.models import OAuthClient
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.worker.mail_poll import MailPoll
from tests.factories_dms import People
from tests.factories_mail_loop import ARRIVED, T0, Beside, incoming, mailbox, tickets
from tests.factories_mailboxes import of, row
from tests.factories_mailboxes_gmail import (
    _gmail_stub,
    _oauth_stub,
    connect_gmail,
    gmail_mailing,
    gmail_stub,
    mail_app,
    oauth_stub,
    public_url,
)
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock
from tests.support.gmail_stub import GmailStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_gmail_stub",
    "_oauth_stub",
    "gmail_mailing",
    "gmail_stub",
    "mail_app",
    "oauth_stub",
    "public_url",
]


async def test_r15b_6_a_mail_gmail_dated_just_before_the_last_poll_survives_an_expired_history(
    people: People,
    gmail_mailing: GmailStub,
    oauth_stub: OAuthStub,
    mail_app: OAuthClient,
    make_space: MakeSpace,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Gmail dates a mail when it accepts it (`internalDate`, Google's clock) and lists it
    in the history when it is delivered; `last_polled_at` is the worker's clock. A mail
    Gmail dated a moment before the last whole poll began, delivered after it, is new."""
    clock = SettableClock(T0)
    monkeypatch.setattr(intake_switch, "CLOCK", clock)
    counted: list[str] = []
    original = metrics.took

    def took(outcome: str) -> None:
        counted.append(outcome)
        original(outcome)

    monkeypatch.setattr(metrics, "took", took)
    space = await make_space(
        SpaceKind.TEAM, "Post", members=[(people.users["alice"], SpaceRole.MODERATOR)]
    )
    made = await connect_gmail(people.alice, oauth_stub, mail_app, space_id=space.id)
    assert made.status == "connected", made.status
    box_id = made.mailbox["id"]
    stored = await row(session, box_id)
    assert stored is not None
    r = await people.alice.patch(of(box_id), json={"version": stored.version, "intake": True})
    assert r.status_code == 200, r.text
    state = gmail_mailing.state
    loop = MailPoll(Beside(session), clock=clock, paused=lambda: False)  # type: ignore[arg-type]
    state.put(incoming(1), arrived=ARRIVED)
    clock.set(ARRIVED + timedelta(minutes=5))
    await loop.round()
    assert counted == ["ticket"]
    polled = (await mailbox(session, box_id)).last_polled_at
    assert polled == clock.now()
    # accepted by Google two seconds before that poll began, delivered after it
    state.put(incoming(2), arrived=polled - timedelta(seconds=2))
    state.expire_history()  # e.g. the mailbox rested for more than a week
    clock.advance(timedelta(days=8))
    await loop.round()
    assert [t.title for t in await tickets(session, space.id)] == ["Anfrage 1", "Anfrage 2"]
