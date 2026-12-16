"""The fixes of the module review M11b (e-mail) MB-2 to MB-5; MB-1's proof is
`test_review_m11b.py`. Each test failed before its fix."""

import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import sending
from app.modules.mail.draft_models import SEND_STALE
from app.modules.mail.models import INTAKE_LIMITED, MailboxState, PauseCode
from app.modules.oauth.models import OAuthClient
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drafts import draft_clock, drafting, inboxed, make_draft
from tests.factories_inbox import Inboxed
from tests.factories_mail import PASSWORD
from tests.factories_mail_loop import ARRIVED, Intake, incoming, intake, mailbox, tickets
from tests.factories_mailboxes import of, row
from tests.factories_mailboxes_gmail import (
    _gmail_stub,
    _oauth_stub,
    connect_gmail,
    consent,
    gmail_mailing,
    gmail_stub,
    mail_app,
    oauth_stub,
    public_url,
)
from tests.factories_spaces import MakeSpace
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)
from tests.support.clock import SettableClock
from tests.support.gmail_stub import GmailStub
from tests.support.imap_stub_box import Mail
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_gmail_stub",
    "_mail_stubs",
    "_oauth_stub",
    "draft_clock",
    "drafting",
    "gmail_mailing",
    "gmail_stub",
    "inboxed",
    "intake",
    "mail_app",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "oauth_stub",
    "public_url",
    "secret_key",
    "taking",
]


async def test_mb2_a_fresh_gmail_consent_resumes_a_mailbox_paused_by_failures(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    """Decision 3: "Prüfen" and "Neu verbinden" both resume a pause by failures; a pause
    by the switch or a deactivation stays."""
    space = await make_space(
        SpaceKind.TEAM, "Post", members=[(people.users["alice"], SpaceRole.MODERATOR)]
    )
    made = await connect_gmail(people.alice, oauth_stub, mail_app, space_id=space.id)
    box_id = made.mailbox["id"]
    stored = await mailbox(session, box_id)
    r = await people.alice.patch(of(box_id), json={"version": stored.version, "intake": True})
    assert r.status_code == 200, r.text
    for code, resumed in ((PauseCode.FAILURES, True), (PauseCode.SWITCH_OFF, False)):
        stored = await mailbox(session, box_id)
        stored.state, stored.pause_code, stored.failures = MailboxState.PAUSED, code, 5
        stored.next_poll_at = None
        await session.flush()
        r = await people.alice.post(f"{of(box_id)}/reconnect", json={"version": stored.version})
        assert r.status_code == 200, r.text
        status = await consent(people.alice, oauth_stub, r.json()["authorization_url"])
        assert status == "connected"
        after = await row(session, box_id)
        assert after is not None
        if resumed:
            assert (after.state, after.pause_code, after.failures) == ("active", None, 0)
            assert after.next_poll_at is not None and after.leased_until is None
        else:
            assert (after.state, after.pause_code) == ("paused", "switch_off")


async def test_mb3_a_mailbox_is_not_disconnected_while_a_send_runs(
    people: People, drafting: Inboxed, session: AsyncSession, draft_clock: SettableClock
) -> None:
    """The mail would leave and its draft go with the mailbox, so the sender heard 404
    and no `mail.sent` were written: owner and admin hear 409 `mailbox.sending`, as a
    route change does, until no send can still run."""
    box_id = drafting.id
    running = await make_draft(people.alice, box_id)
    actor = await actor_of(session, people.users["alice"])
    await sending.begin(session, actor.org_id, uuid.UUID(running["id"]), 1, by=actor)
    version = (await mailbox(session, box_id)).version
    r = await people.alice.delete(of(box_id), params={"version": version})
    assert r.status_code == 409 and r.json()["error"]["code"] == "mailbox.sending", r.text
    r = await people.admin.post(f"/api/admin/mailboxes/{box_id}/disconnect")
    assert r.status_code == 409 and r.json()["error"]["code"] == "mailbox.sending", r.text
    draft_clock.advance(SEND_STALE)  # no send can still run for it
    r = await people.alice.delete(of(box_id), params={"version": version})
    assert r.status_code == 204, r.text


async def test_mb4_a_check_never_clears_the_intakes_cap(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """R15b-8: only the poll clears `mail.intake_limited`; else the next limited round
    tells the moderators again within the hour."""
    stored = await mailbox(session, intake.box_id)
    stored.last_code = INTAKE_LIMITED
    await session.flush()
    r = await people.alice.post(f"{of(intake.box_id)}/check")
    assert r.status_code == 200, r.text
    assert r.json()["last_code"] == INTAKE_LIMITED


async def test_mb5_a_new_imap_server_reads_from_the_move_on(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """The mailbox moves to another server whose inbox has the same UIDVALIDITY (the
    stubs' both have 7) and holds mail from before the move: the old cursor would take
    every UID above it, whatever its age. A new host, port or user name reads from the
    move on, as switching the intake on does."""
    intake.put(incoming(1))
    assert await intake.round(session) == ["ticket"]
    intake.clock.advance(timedelta(hours=3))  # 11:00
    moved_to = intake.taking.box.stubs.imap["starttls"]
    for n in (2, 3, 4):  # mail from before the move, carried over to the new server
        moved_to.state.box.put(Mail(incoming(n), ARRIVED + timedelta(minutes=30)), None)
    stored = await mailbox(session, intake.box_id)
    r = await people.alice.patch(
        of(intake.box_id),
        json={
            "version": stored.version,
            "imap_port": moved_to.port,
            "imap_security": "starttls",
            "password": PASSWORD,
        },
    )
    assert r.status_code == 200, r.text
    after = await mailbox(session, intake.box_id)
    assert after.intake_since == intake.clock.now()
    assert (after.poll_cursor, after.stuck_remote_id, after.poll_skipped) == (None, None, [])
    moved_to.state.box.put(Mail(incoming(5), intake.clock.now() + timedelta(minutes=30)), None)
    intake.clock.advance(timedelta(minutes=40))
    assert await intake.round(session) == ["ticket"]
    titles = [t.title for t in await tickets(session, intake.taking.space.id)]
    assert titles == ["Anfrage 1", "Anfrage 5"]
