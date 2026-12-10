"""Taking mail over (plan M11 task 14): `taking` is a team space („Post“: Alice
moderator, Bob editor, Carol viewer) with a channel and a team mailbox Alice connected
to the mail stubs; helpers name the routes and take a mail over. Test modules import
the fixtures (`__all__`)."""

from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient, Response

from app.modules.spaces.models import Space, SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_inbox import Inboxed
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import (
    _mail_stubs,
    connect_imap,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.factories_spaces import MakeSpace

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]


@dataclass
class Taking:
    space: Space
    box: Inboxed  # the team mailbox
    channel_id: str


def taken_url(mailbox_id: object, remote_id: str, what: str) -> str:
    return f"/api/mailboxes/{mailbox_id}/messages/{remote_id}/{what}"


def refs_url(number: object) -> str:
    return f"/api/tickets/{number}/mail-refs"


async def as_ticket(
    client: AsyncClient, box: Inboxed, remote_id: str, space_id: object
) -> Response:
    url = taken_url(box.id, remote_id, "ticket")
    return await client.post(url, json={"space_id": str(space_id)})


async def take_ticket(
    client: AsyncClient, box: Inboxed, remote_id: str, space_id: object
) -> dict[str, Any]:
    r = await as_ticket(client, box, remote_id, space_id)
    assert r.status_code == 201, r.text
    assert r.headers["cache-control"] == "no-store"
    found: dict[str, Any] = r.json()
    return found


async def into_thread(
    client: AsyncClient, box: Inboxed, remote_id: str, conversation_id: object, **extra: Any
) -> Response:
    body = {"conversation_id": str(conversation_id), **{k: str(v) for k, v in extra.items()}}
    return await client.post(taken_url(box.id, remote_id, "thread"), json=body)


@pytest.fixture
async def taking(people: People, mailing: MailStubs, make_space: MakeSpace) -> Taking:
    users = people.users
    space = await make_space(
        SpaceKind.TEAM,
        "Post",
        members=[
            (users["alice"], SpaceRole.MODERATOR),
            (users["bob"], SpaceRole.EDITOR),
            (users["carol"], SpaceRole.VIEWER),
        ],
    )
    box = await connect_imap(people.alice, mailing, space_id=space.id)
    r = await people.alice.post(f"/api/spaces/{space.id}/channels", json={"name": "post"})
    assert r.status_code == 201, r.text
    return Taking(space, Inboxed(mailing, box), str(r.json()["id"]))
