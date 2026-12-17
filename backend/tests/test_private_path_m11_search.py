"""Plan M11 decision 25, task 20: the internal search finds neither mail nor Drive
content, only what was taken over, and that with the rights of where it went: a mail
in a mailbox is found by nobody, its copy in a ticket or a channel by who reads that
ticket or channel (an admin too, by her power over team spaces, as for any ticket); a
Drive link's title and an attached file's text by nobody, a file taken over as a page
by who sees that page."""

from typing import Any

from httpx import AsyncClient

from tests.factories_dms import People
from tests.factories_drive import LinkedFile, linked_file
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_inbox import mime
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    into_thread,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)
from tests.factories_wiki import publish
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_takeover import attached, take

__all__ = [
    "_drive_stub",
    "_mail_stubs",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "oauth_stub",
    "public_url",
    "secret_key",
    "taking",
]

READERS = ("alice", "bob", "carol")  # members of the space („Post“ or „Nord“)
OUTSIDERS = ("gast",)  # no member, no admin: reads nothing there
EVERYONE = (*READERS, *OUTSIDERS, "admin")  # the admin reads team spaces by her power


async def found(client: AsyncClient, q: str) -> list[dict[str, Any]]:
    r = await client.get("/api/search", params={"q": q})
    assert r.status_code == 200, r.text
    items: list[dict[str, Any]] = r.json()["items"]
    return items


async def _mail(people: People, taking: Taking) -> None:
    left = taking.box.put(mime("Quellwasserkarpfen", "Sumpfohreule im Postfach"))
    taken = taking.box.put(mime("Zinnoberfasan", "Kranichzug im Ticket"))
    ticket = await take_ticket(people.bob, taking.box, taken, taking.space.id)
    r = await into_thread(people.bob, taking.box, taken, taking.channel_id)
    assert r.status_code == 201, r.text

    for name in EVERYONE:  # what stays in the mailbox: nobody finds it
        client = getattr(people, name)
        for word in ("Quellwasserkarpfen", "Sumpfohreule", left):
            assert await found(client, word) == [], (name, word)
    for name in READERS:  # what was taken over: the ticket and the channel's readers
        hits = await found(getattr(people, name), "Kranichzug")
        assert {hit["type"] for hit in hits} == {"ticket", "message"}, (name, hits)
        numbers = [hit["number"] for hit in hits if hit["type"] == "ticket"]
        assert numbers == [ticket["ticket_number"]], name
    for name in OUTSIDERS:
        assert await found(getattr(people, name), "Kranichzug") == [], name
        assert await found(getattr(people, name), "Zinnoberfasan") == [], name


async def _drive(people: People, files: LinkedFile, stub: DriveStub) -> None:
    await attached(people, files, stub, "t-left", "text/plain", content=b"Eisvogelbrut")
    link = await attached(people, files, stub, "t-taken", "text/plain", content=b"Silberreiher")
    r = await take(people, link, files.space.id)
    assert r.status_code == 201, r.text
    page = r.json()["page"]
    await publish(people.alice, page)

    for name in EVERYONE:  # titles and text of what is only linked
        client = getattr(people, name)
        for word in ("Quartalsbericht", "t-left", "Eisvogelbrut"):
            assert await found(client, word) == [], (name, word)
    for name in READERS:  # the page taken over, by who sees the page
        hits = await found(getattr(people, name), "Silberreiher")
        assert [(hit["type"], hit["id"]) for hit in hits] == [("page", page["id"])], name
    for name in OUTSIDERS:
        assert await found(getattr(people, name), "Silberreiher") == [], name


async def test_the_search_finds_no_mail_and_no_drive_title(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    await _drive(people, linked_file, drive_google)


async def test_the_search_finds_no_mail_only_what_was_taken_over(
    people: People, taking: Taking
) -> None:
    await _mail(people, taking)
