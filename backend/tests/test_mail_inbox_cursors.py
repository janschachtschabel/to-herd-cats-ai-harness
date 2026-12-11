"""Hostile cursors on a mailbox's lists (plan M11 tasks 12 and 13): every cursor that does not
open answers 422 `validation_failed` before the server is contacted; an empty one is the
first page."""

from tests.factories_dms import People
from tests.factories_drafts import drafts_of, make_draft
from tests.factories_inbox import (
    Inboxed,
    _mail_stubs,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    messages,
    mime,
    secret_key,
)

__all__ = ["_mail_stubs", "inboxed", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def test_hostile_cursors_on_mail_lists(people: People, inboxed: Inboxed) -> None:
    from tests.test_hostile_cursors import HOSTILE, MAIL_LISTS, _list_endpoints  # noqa: PLC0415

    assert {p for p in _list_endpoints() if "/mailboxes/" in p} == MAIL_LISTS
    inboxed.put(mime("Angebot", "x"))
    await make_draft(people.alice, inboxed.id, subject="Angebot")
    paths = [messages(inboxed.id), f"{messages(inboxed.id)}/search", drafts_of(inboxed.id)]
    before = inboxed.contacts()
    for path in paths:
        for name, cursor in HOSTILE.items():
            if name == "empty":
                continue
            r = await people.alice.get(path, params={"cursor": cursor, "q": "Angebot"})
            assert (r.status_code, r.json()["error"]["code"]) == (422, "validation_failed"), (
                path,
                name,
            )
    assert inboxed.contacts() == before
    for path in paths:
        first = await people.alice.get(path, params={"cursor": "", "q": "Angebot"})
        assert first.status_code == 200, (path, first.text)
        assert [m["subject"] for m in first.json()["items"]] == ["Angebot"]
