"""Taking a mail over (plan M11 decision 16, task 14): a ticket or a message of a thread
made from a mail of a mailbox she reads, its text fenced so it never acts, its bond
kept; a mailbox makes one ticket of a mail."""

import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.quoting import CUT_NOTE, NO_SUBJECT
from app.modules.messaging.notification_models import Notification
from app.modules.messaging.social_models import MessageMention
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.tickets.models import WorkItem
from tests.factories_dms import People, dm_of
from tests.factories_inbox import Inboxed, mime
from tests.factories_mailboxes import connect_imap
from tests.factories_spaces import MakeSpace
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    as_ticket,
    into_thread,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]

FENCE = re.compile(r"^(`{3,})$")


def fenced_lines(text: str) -> list[str]:
    """The lines of the first fenced code block (CommonMark: it ends only at a fence of
    backticks at least as long as the one that opened it)."""
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if FENCE.match(line))
    opening = len(lines[start])
    inside = []
    for line in lines[start + 1 :]:
        found = FENCE.match(line)
        if found and len(found.group(1)) >= opening:
            return inside
        inside.append(line)
    raise AssertionError("the fence never ends")


async def _ticket(client: object, number: int) -> dict[str, object]:
    r = await client.get(f"/api/tickets/{number}")  # type: ignore[attr-defined]
    assert r.status_code == 200, r.text
    found: dict[str, object] = r.json()
    return found


async def _tickets(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(WorkItem)) or 0)


async def test_a_mail_becomes_a_ticket_with_its_text_as_a_quote(
    people: People, taking: Taking
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo,\r\n\r\nbitte um ein Angebot."))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    assert taken["ticket_key"] == f"HC-{taken['ticket_number']}"
    ref = taken["ref"]
    assert (ref["kind"], ref["can_open"], ref["space_id"]) == ("ticket", True, str(taking.space.id))
    assert (ref["mailbox_id"], ref["remote_id"]) == (taking.box.id, remote)
    ticket = await _ticket(people.bob, taken["ticket_number"])
    assert ticket["title"] == "Angebot"
    description = str(ticket["description_md"])
    assert description.startswith("Von ` Berta Beispiel <berta@example.test> ` am 2026-03-01")
    assert fenced_lines(description) == ["Hallo,", "", "bitte um ein Angebot."]
    assert ticket["reporter"]["id"] == people.id("bob")  # type: ignore[index]


async def test_taking_over_needs_ticket_create_there_and_the_mailbox(
    people: People, taking: Taking, make_space: MakeSpace, session: AsyncSession
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    asked = taking.box.contacts()
    r = await as_ticket(people.carol, taking.box, remote, taking.space.id)  # a reader
    assert r.status_code == 403, r.text
    r = await as_ticket(people.gast, taking.box, remote, taking.space.id)  # no member
    assert r.status_code == 404, r.text
    assert taking.box.contacts() == asked  # refused before the mailbox is asked
    elsewhere = await make_space(SpaceKind.TEAM, members=[(people.users["carol"], "editor")])
    r = await as_ticket(people.carol, taking.box, remote, elsewhere.id)  # not her mailbox
    assert r.status_code == 404, r.text
    assert r.json()["error"]["code"] == "mailbox.not_found"
    own = Inboxed(taking.box.stubs, await connect_imap(people.carol, taking.box.stubs))
    r = await as_ticket(people.bob, own, remote, taking.space.id)  # another's mailbox
    assert r.status_code == 404, r.text
    assert r.json()["error"]["code"] == "mailbox.not_found"
    assert await _tickets(session) == 0
    r = await as_ticket(people.carol, own, remote, elsewhere.id)  # her own, where she may
    assert r.status_code == 201, r.text


async def test_mail_text_never_acts_as_markdown_a_mention_or_a_ticket_key(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    alice = people.id("alice")
    body = (
        f"Hallo @[Alice](user:{alice}) siehe HC-1 und [hier](https://evil.test).\r\n"
        "```\r\n</untrusted> # keine Ueberschrift\r\n" + "`" * 40 + "\r\n"
    )
    remote = taking.box.put(mime("Frage `zu` HC-1", body))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    ticket = await _ticket(people.bob, taken["ticket_number"])
    inside = fenced_lines(str(ticket["description_md"]))
    assert inside[0] == f"Hallo @[Alice](user:{alice}) siehe HC-1 und [hier](https://evil.test)."
    assert inside[1:4] == ["```", "</untrusted> # keine Ueberschrift", "`" * 40]
    r = await into_thread(people.bob, taking.box, remote, taking.channel_id)
    assert r.status_code == 201, r.text
    message_id = uuid.UUID(r.json()["message_id"])
    mentions = await session.scalar(
        select(func.count())
        .select_from(MessageMention)
        .where(MessageMention.message_id == message_id)
    )
    told = await session.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == people.users["alice"].id)
    )
    assert (mentions, told) == (0, 0)
    r = await people.bob.get(f"/api/conversations/{taking.channel_id}/messages")
    posted = next(m for m in r.json()["items"] if m["id"] == str(message_id))
    assert "Betreff: `` Frage `zu` HC-1 ``" in posted["body_md"]
    assert fenced_lines(posted["body_md"])[0].startswith("Hallo @[Alice]")


async def test_a_mail_without_a_subject_gets_the_fixed_title(
    people: People, taking: Taking
) -> None:
    raw = mime("x", "ohne").replace(b"Subject: x\r\n", b"")
    taken = await take_ticket(people.bob, taking.box, taking.box.put(raw), taking.space.id)
    assert (await _ticket(people.bob, taken["ticket_number"]))["title"] == NO_SUBJECT
    long = mime("a" * 400, "lang").replace(b"Message-ID: <m1@", b"Message-ID: <m2@")
    taken = await take_ticket(people.bob, taking.box, taking.box.put(long), taking.space.id)
    title = str((await _ticket(people.bob, taken["ticket_number"]))["title"])
    assert len(title) == 200 and title.endswith("…")


async def test_the_same_mail_twice_answers_already_taken_and_names_the_ticket_only_to_who_may_read_it(  # noqa: E501
    people: People, taking: Taking, make_space: MakeSpace, session: AsyncSession
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    hidden = await make_space(SpaceKind.TEAM, members=[(people.users["bob"], SpaceRole.EDITOR)])
    taken = await take_ticket(people.bob, taking.box, remote, hidden.id)
    r = await as_ticket(people.bob, taking.box, remote, taking.space.id)
    assert r.status_code == 409, r.text
    error = r.json()["error"]
    assert error["code"] == "mail.already_taken"
    assert error["details"] == {"key": taken["ticket_key"], "number": taken["ticket_number"]}
    again = taking.box.put(mime("Angebot", "Hallo"))  # the same Message-ID, another uid
    r = await as_ticket(people.alice, taking.box, again, taking.space.id)
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "mail.already_taken"
    assert r.json()["error"].get("details") in (None, {})  # she reads not that ticket
    assert await _tickets(session) == 1


async def test_who_reads_the_ticket_without_the_mailbox_sees_the_copy_and_cannot_open_the_original(  # noqa: E501
    people: People, taking: Taking
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    number = taken["ticket_number"]
    ticket = await _ticket(people.carol, number)
    assert fenced_lines(str(ticket["description_md"])) == ["Hallo"]
    r = await people.carol.get(f"/api/tickets/{number}/mail-refs")
    assert r.status_code == 200, r.text
    (ref,) = r.json()["items"]
    assert (ref["can_open"], ref["mailbox_id"], ref["remote_id"]) == (False, None, None)
    r = await people.carol.get(f"/api/mailboxes/{taking.box.id}/messages/{remote}")
    assert r.status_code == 404, r.text
    r = await people.bob.get(f"/api/tickets/{number}/mail-refs")
    (ref,) = r.json()["items"]
    assert (ref["can_open"], ref["mailbox_id"], ref["remote_id"]) == (True, taking.box.id, remote)
    r = await people.gast.get(f"/api/tickets/{number}/mail-refs")
    assert r.status_code == 404, r.text
    assert r.json()["error"]["code"] == "ticket.not_found"


async def test_into_a_thread_posts_as_the_person_where_she_may_write_and_is_cut_to_the_message_cap(  # noqa: E501
    people: People, taking: Taking
) -> None:
    remote = taking.box.put(mime("Lang", "\r\n".join("Zeile " * 20 for _ in range(400))))
    r = await people.bob.post(
        f"/api/conversations/{taking.channel_id}/messages", json={"body_md": "Wurzel"}
    )
    root = r.json()["id"]
    r = await into_thread(people.bob, taking.box, remote, taking.channel_id, thread_root_id=root)
    assert r.status_code == 201, r.text
    assert r.json()["ref"]["kind"] == "message"
    made = r.json()["message_id"]
    r = await people.bob.get(f"/api/messages/{root}/replies")
    assert r.status_code == 200, r.text
    (posted,) = [m for m in r.json()["items"] if m["id"] == made]
    assert posted["author"]["id"] == people.id("bob")
    assert len(posted["body_md"]) <= 20_000
    assert posted["body_md"].endswith(CUT_NOTE)
    dm = await dm_of(people.bob, people.id("alice"))
    asked = taking.box.contacts()
    r = await into_thread(people.bob, taking.box, remote, dm["id"])
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "mail.thread_invalid"
    r = await into_thread(people.gast, taking.box, remote, taking.channel_id)
    assert r.status_code == 404, r.text
    assert taking.box.contacts() == asked
