"""The fix wave of the review of M11 Task 15b: what the proofs of
`test_review_m11_task15b.py` leave out (R15b-2..R15b-4, R15b-7..R15b-9)."""

from datetime import timedelta

import pytest
from sqlalchemy.exc import DataError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import intake as intake_module
from app.modules.mail.mime.headers import read_head
from app.modules.mail.mime.reading import read
from app.modules.mail.provider import Listed, MailFailed
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_drafts import draft_row, reply_url
from tests.factories_mail_loop import ARRIVED, Hooked, Intake, incoming, intake, mailbox, tickets
from tests.factories_mailboxes import of
from tests.factories_spaces import MakeSpace
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)

__all__ = [
    "_mail_stubs",
    "intake",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
    "taking",
]


async def _titles(session: AsyncSession, made: Intake) -> list[str]:
    return [t.title for t in await tickets(session, made.taking.space.id)]


async def test_a_mail_a_person_took_under_its_remote_id_is_not_taken_again(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """A take-over by hand keys a mail without a Message-ID by `remote:<id>`; the
    intake, keying it by its bytes, still finds that ref (R15b-2)."""
    raw = incoming(1, message_id=None)
    remote = intake.put(raw)
    await take_ticket(people.bob, intake.taking.box, remote, intake.taking.space.id)
    box = await mailbox(session, intake.box_id)
    listed = Listed(remote, read_head(raw), len(raw), False, ARRIVED)
    taken = await intake_module.take(
        session, box, read(raw), listed, raw=raw, now=intake.clock.now()
    )
    assert taken is intake_module.Taken.DUPLICATE


async def test_a_reply_to_a_draft_sent_from_a_ticket_in_another_space_is_a_new_ticket(
    people: People, intake: Intake, session: AsyncSession, make_space: MakeSpace
) -> None:
    """R15b-4 for the replies a ticket sent: they too stay in the mailbox's space."""
    other = await make_space(
        SpaceKind.TEAM, "Anderswo", members=[(people.users["bob"], SpaceRole.EDITOR)]
    )
    remote = intake.put(incoming(1, subject="Frage"))
    taken = await take_ticket(people.bob, intake.taking.box, remote, other.id)
    r = await people.bob.post(
        reply_url(intake.box_id, remote), json={"mail_ref_id": taken["ref"]["id"]}
    )
    assert r.status_code == 201, r.text
    draft = await draft_row(session, r.json()["id"])
    assert draft is not None
    intake.put(incoming(2, subject="Re: Frage", in_reply_to=draft.message_id))
    assert await intake.round(session) == ["duplicate", "ticket"]
    assert await _titles(session, intake) == ["Re: Frage"]


@pytest.mark.parametrize("code", ["mail.unreachable", "mail.timeout", "mail.blocked"])
async def test_a_mailboxs_failure_on_a_fetch_never_counts_against_the_mail(
    intake: Intake, session: AsyncSession, code: str
) -> None:
    """R15b-3: the server down (or a timeout with no fetch of the poll answered) is the
    mailbox's failure; the mail is taken once the server answers again."""
    intake.put(incoming(1))
    left = [3]

    async def fetching(remote_id: str) -> None:
        if left[0]:
            left[0] -= 1
            raise MailFailed(code)

    hooked = Hooked(fetch=fetching)
    for _ in range(3):
        assert await intake.round(session, providers=hooked.providers) == ["failed"]
        box = await mailbox(session, intake.box_id)
        assert (box.stuck_remote_id, box.stuck_tries) == (None, 0)
        intake.clock.advance(timedelta(minutes=41))
    assert await intake.round(session, providers=hooked.providers) == ["ticket"]
    box = await mailbox(session, intake.box_id)
    assert (box.failures, box.state) == (0, "active")


async def test_a_protocol_failure_after_another_fetch_answered_counts_against_the_mail(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1))
    second = intake.put(incoming(2))
    left = [1]

    async def fetching(remote_id: str) -> None:
        if remote_id == second and left[0]:
            left[0] -= 1
            raise MailFailed("mail.protocol")

    hooked = Hooked(fetch=fetching)
    assert await intake.round(session, providers=hooked.providers) == ["ticket"]
    box = await mailbox(session, intake.box_id)
    assert (box.stuck_remote_id, box.stuck_tries, box.failures) == (second, 1, 0)
    assert box.next_poll_at == intake.clock.now()  # tried again at once
    assert await intake.round(session, providers=hooked.providers) == ["duplicate", "ticket"]
    box = await mailbox(session, intake.box_id)
    assert (box.stuck_remote_id, box.stuck_tries) == (None, 0)


async def test_the_skipped_mails_of_a_batch_are_kept_until_the_cursor_moves(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R15b-7: `poll_skipped` holds what was passed for good in the open batch."""
    real = intake_module.create_from_outside

    async def refusing(session: AsyncSession, *args: object, title: str, **kw: object) -> object:
        if title.startswith("Kaputt"):
            raise DataError("INSERT", None, Exception("refused"))
        return await real(session, *args, title=title, **kw)  # type: ignore[arg-type]

    monkeypatch.setattr(intake_module, "create_from_outside", refusing)
    first = intake.put(incoming(1, subject="Kaputt 1"))
    intake.put(incoming(2, subject="Kaputt 2"))
    intake.put(incoming(3, subject="Gut"))
    found: list[str] = []
    for _ in range(4):
        found += await intake.round(session)
    assert found == ["skipped"]
    box = await mailbox(session, intake.box_id)
    assert box.poll_skipped == [first] and box.stuck_tries == 1
    assert box.poll_cursor is None
    for _ in range(4):
        found += await intake.round(session)
    assert found == ["skipped", "skipped", "ticket"]
    box = await mailbox(session, intake.box_id)
    assert box.poll_skipped == [] and box.poll_cursor is not None


async def test_the_cap_is_lifted_by_the_poll_once_it_writes_again(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R15b-8: only the poll clears `mail.intake_limited`, when it writes again."""
    monkeypatch.setattr(intake_module, "HOURLY", 2)
    for n in (1, 2, 3):
        intake.put(incoming(n))
    assert await intake.round(session) == ["ticket", "ticket", "limited"]
    assert (await mailbox(session, intake.box_id)).last_code == "mail.intake_limited"
    intake.clock.advance(timedelta(minutes=61))
    assert await intake.round(session) == ["duplicate", "duplicate", "ticket"]
    assert (await mailbox(session, intake.box_id)).last_code is None


async def test_a_check_lets_a_dead_workers_lease_go(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """R15b-9 for „Prüfen“ (the switch's case is the proof's)."""
    box = await mailbox(session, intake.box_id)
    box.leased_until = intake.clock.now() + timedelta(minutes=9)
    await session.flush()
    r = await people.alice.post(f"{of(intake.box_id)}/check")
    assert r.status_code == 200, r.text
    assert (await mailbox(session, intake.box_id)).leased_until is None
