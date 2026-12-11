"""`mail.changed` (plan M11 decision 25, review M11 R16-5): a mailbox's state or
settings, a ref the intake or a take-over writes and a team mailbox's drafts are
announced live with ids only; a team mailbox's for the space's members who read mail
there (as the mailbox list, never more by admin power), a person's for her alone."""

import json
import uuid

from sqlalchemy import literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, member_space_ids, space_ids_with
from app.core.actor import Actor
from app.core.outbox import Event, EventOutbox
from app.core.principal import Principal, SystemRole
from app.modules.groups.repository import GroupRepository
from app.modules.mail import live
from app.modules.messaging.live_decode import decode
from app.modules.messaging.live_repository import _holds
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.users.models import User
from tests.factories_dms import People
from tests.factories_drafts import draft_url, make_draft
from tests.factories_inbox import Inboxed, inboxed, mime
from tests.factories_mailboxes import MAILBOXES
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)

__all__ = ["_mail_stubs", "inboxed", "mail_egress", "mail_stubs", "mailing", "secret_key"]
__all__ += ["taking"]


async def _announced(session: AsyncSession, mailbox_id: object) -> list[EventOutbox]:
    rows = await session.scalars(
        select(EventOutbox)
        .where(
            EventOutbox.type == live.CHANGED,
            EventOutbox.subject_id == uuid.UUID(str(mailbox_id)),
        )
        .order_by(EventOutbox.id)
    )
    return list(rows)


def _frame(row: EventOutbox) -> dict[str, object]:
    event = live.live_event(Event.of(row))
    assert event is not None
    again = decode(event.payload())
    assert again == event
    data: dict[str, object] = json.loads(event.frame().decode().split("data: ", 1)[1])
    return data


async def test_a_team_mailbox_is_announced_to_its_space(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    box = taking.box.box
    made = await _announced(session, box["id"])
    assert len(made) == 1  # connected
    r = await people.alice.patch(f"{MAILBOXES}/{box['id']}", json={"label": "Neu", "version": 1})
    assert r.status_code == 200, r.text
    rows = await _announced(session, box["id"])
    assert len(rows) == 2
    for row in rows:
        assert row.payload == {"mailbox_id": box["id"]}
        assert row.space_id == taking.space.id
        event = live.live_event(Event.of(row))
        assert event is not None and event.for_space and event.space_action == Action.MAIL_READ
        assert _frame(row) == {"mailbox_id": box["id"], "space_id": str(taking.space.id)}


async def test_a_personal_mailbox_is_announced_to_her_alone(
    people: People, inboxed: Inboxed, session: AsyncSession
) -> None:
    (row,) = await _announced(session, inboxed.id)
    alice = people.users["alice"].id
    assert row.space_id is None
    assert row.payload == {"mailbox_id": inboxed.id, "user_id": str(alice)}
    event = live.live_event(Event.of(row))
    assert event is not None and not event.for_space and event.user_id == alice
    assert _frame(row) == {"mailbox_id": inboxed.id, "space_id": None}


async def test_a_team_mailboxs_drafts_are_announced_a_persons_not(
    people: People, taking: Taking, inboxed: Inboxed, session: AsyncSession
) -> None:
    team = taking.box.id
    draft = await make_draft(people.bob, team)
    r = await people.bob.patch(draft_url(draft["id"]), json={"version": 1, "subject": "Neu"})
    assert r.status_code == 200, r.text
    r = await people.bob.delete(f"{draft_url(draft['id'])}?version=2")
    assert r.status_code == 204, r.text
    assert len(await _announced(session, team)) == 1 + 3  # connected, made, saved, discarded
    own = await make_draft(people.alice, inboxed.id)
    r = await people.alice.patch(draft_url(own["id"]), json={"version": 1, "subject": "Neu"})
    assert r.status_code == 200, r.text
    assert len(await _announced(session, inboxed.id)) == 1  # connected only


async def test_a_take_over_announces_its_mailbox(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    remote_id = taking.box.put(mime("Bestellung", "Bitte liefern"))
    before = len(await _announced(session, taking.box.id))
    await take_ticket(people.bob, taking.box, remote_id, taking.space.id)
    assert len(await _announced(session, taking.box.id)) == before + 1


async def _actor(session: AsyncSession, user: User) -> Actor:
    groups = await GroupRepository(session).group_ids_for(Principal.user(user.id))
    return Actor(user.org_id, Principal.user(user.id), SystemRole(user.system_role), groups)


async def test_who_hears_of_a_team_mailbox_is_who_lists_it(
    session: AsyncSession, make_user, make_space, make_group, owner_user: User
) -> None:
    """The recipients asked at once (`_holds`, `MAIL_READ`) are exactly those whose
    mailbox list holds the space's mailboxes (`member_space_ids` ∩ `mail.read`)."""
    people = {
        "owner": owner_user,
        "admin": await make_user(SystemRole.ADMIN),
        "admin_viewer": await make_user(SystemRole.ADMIN),
        "viewer": await make_user(),
        "editor": await make_user(),
        "grouped": await make_user(),
        "guest": await make_user(SystemRole.GUEST),
        "inactive": await make_user(),
    }
    group = await make_group(members=[people["grouped"]])
    team = await make_space(
        SpaceKind.TEAM,
        members=[
            (people["viewer"], SpaceRole.VIEWER),
            (people["editor"], SpaceRole.EDITOR),
            (group, SpaceRole.MODERATOR),
            (people["admin_viewer"], SpaceRole.VIEWER),
            (people["inactive"], SpaceRole.EDITOR),
            (people["guest"], SpaceRole.EDITOR),
        ],
    )
    open_ = await make_space(SpaceKind.OPEN, members=[(people["editor"], SpaceRole.EDITOR)])
    people["inactive"].is_active = False
    await session.flush()
    names = {user.id: name for name, user in people.items()}
    for space in (team, open_):
        stmt = select(User.id).where(_holds(literal(space.id), Action.MAIL_READ))
        at_once = {names[u] for u in (await session.scalars(stmt)).all() if u in names}
        for name, user in people.items():
            if not user.is_active:
                assert name not in at_once
                continue
            actor = await _actor(session, user)
            members = set((await session.scalars(member_space_ids(actor))).all())
            readers = set((await session.scalars(space_ids_with(actor, Action.MAIL_READ))).all())
            assert (space.id in members & readers) == (name in at_once), (space.name, name)
    stmt = select(User.id).where(_holds(literal(team.id), Action.MAIL_READ))
    team_readers = {names[u] for u in (await session.scalars(stmt)).all() if u in names}
    assert {"viewer", "admin", "owner"}.isdisjoint(team_readers)
    assert {"editor", "grouped"} <= team_readers
