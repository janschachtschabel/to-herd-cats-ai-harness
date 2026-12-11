"""The private path of a mailbox's notice (plan M11 decision 25, task 15a): the activity
lists `mail_paused` to the mailbox's owner, or to the people who moderate its space now,
and to nobody else (an admin outside the space neither); the entry names the mailbox's
label, state, space and last code, never its address, a password, a connector or any
word of a mail in it."""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.modules.connectors.models import Connector
from app.modules.mail import backoff
from app.modules.mail.provider import NotAuthorized
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_dms import People
from tests.factories_mail import PASSWORD, PRIVATE_MAIL, USER, MailStubs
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


async def entries(client: AsyncClient) -> list[dict[str, Any]]:
    r = await client.get("/api/activity", params={"include_done": True})
    assert r.status_code == 200, r.text
    return [e for e in r.json()["items"] if e["reason"] == "mail_paused"]


async def refuse(session: AsyncSession, mailbox_id: object) -> None:
    """A call's credentials refused (`backoff.after_call`, as the inbox and a send)."""
    box = await row(session, mailbox_id)
    assert box is not None
    await backoff.after_call(session, box.id, NotAuthorized(), NOW, route_version=box.route_version)


async def test_the_activity_shows_a_paused_mailbox_only_to_its_owner_or_who_moderates_now(
    people: People, mailing: MailStubs, session: AsyncSession, make_space: MakeSpace
) -> None:
    alice, bob, carol = (people.users[n] for n in ("alice", "bob", "carol"))
    team = await make_space(
        SpaceKind.TEAM,
        members=[
            (alice, SpaceRole.EDITOR),
            (bob, SpaceRole.MODERATOR),
            (carol, SpaceRole.MODERATOR),
        ],
    )
    spaces = await connect_imap(people.bob, mailing, space_id=team.id, label="Team")
    hers = await connect_imap(people.alice, mailing, label="Privat")
    mail = PRIVATE_MAIL
    mail.put(mailing.imap["tls"].state.box)
    for made in (spaces, hers):
        await refuse(session, made["id"])
    seen = {
        name: await entries(getattr(people, name))
        for name in ("alice", "bob", "carol", "gast", "admin")
    }
    assert [e["mailbox"]["id"] for e in seen["alice"]] == [hers["id"]]
    for name in ("bob", "carol"):
        assert [e["mailbox"]["id"] for e in seen[name]] == [spaces["id"]]
    assert seen["gast"] == [] and seen["admin"] == []
    assert seen["bob"][0]["mailbox"] == {
        "id": spaces["id"],
        "label": "Team",
        "space_id": str(team.id),
        "state": "needs_reconnect",
        "last_code": "mail.auth_failed",
    }
    assert seen["bob"][0]["author"] is None and seen["bob"][0]["snippet"] == ""
    text = json.dumps(seen)
    secrets = [USER, PASSWORD, *mail.words]
    for connector in await session.scalars(select(Connector)):
        secrets += [str(connector.id), connector.secret_ref]
    for secret in secrets:
        if secret:
            assert secret not in text, secret
    # Carol no longer moderates: the notice is no longer hers.
    await SpaceRepository(session).set_member(team.id, Principal.user(carol.id), SpaceRole.EDITOR)
    assert await entries(people.carol) == []
    assert len(await entries(people.bob)) == 1
    # Disconnected, it goes with its mailbox.
    box = await row(session, spaces["id"])
    assert box is not None
    r = await people.bob.delete(of(spaces["id"]), params={"version": box.version})
    assert r.status_code == 204, r.text
    assert await entries(people.bob) == []
    assert uuid.UUID(hers["id"])
