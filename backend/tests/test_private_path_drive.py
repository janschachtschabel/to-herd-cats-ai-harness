"""The private path of Drive links (plan M11 task 4, I1, I4): a file's name reaches no
outbox event, live payload, audit entry or ticket timeline, only its link's row and
the answers to whoever reads the target; a link outlives its connection as its title;
two requests never both add a target's fiftieth link (real database); browsing and the
search (task 5) leave no name behind."""

import asyncio
import json
import logging
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event, EventOutbox
from app.core.principal import Principal
from app.modules.audit.models import AuditLog
from app.modules.connectors.models import AuthKind, Connector, ConnectorScope, Purpose
from app.modules.drive import live
from app.modules.drive.link_models import MAX_PER_TARGET, DriveLink, Target, TargetKind
from app.modules.drive.links import LinkStore
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.remote import RemoteFile
from app.modules.integrations.models import IntegrationSetting
from app.modules.spaces.models import Space, SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from app.modules.tickets.handlers import entries
from app.modules.tickets.models import TicketStatus, WorkItem
from app.modules.users.models import User
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drive import LINKS, REPORT, REPORT_NAME, LinkedFile, linked_file
from tests.factories_drive_accounts import (
    ACCOUNTS,
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_tickets import ticket_row
from tests.real_db import RealDb, waiting_for_locks
from tests.support.google_drive_stub import DriveStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]


async def test_no_title_in_outbox_live_or_audit(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    drive_google.state.files[REPORT].name = "Neuer Name.pdf"
    url = f"{LINKS}/{linked_file.link['id']}"
    r = await people.alice.post(f"{url}/title", json={"version": 1})
    assert r.status_code == 200, r.text
    r = await people.bob.patch(url, json={"no_ai": True, "version": 2})
    assert r.status_code == 200, r.text
    assert (await people.bob.delete(url)).status_code == 204
    rows = list(
        await session.scalars(
            select(EventOutbox)
            .where(EventOutbox.type.like("drive_link.%"))
            .order_by(EventOutbox.id)  # review M11a MA-6: a fixed order
        )
    )
    assert [r.type for r in rows] == [
        "drive_link.created",
        "drive_link.updated",
        "drive_link.updated",
        "drive_link.deleted",
    ]
    for row in rows:
        assert row.payload == {"link_id": str(uuid.UUID(linked_file.link["id"]))}
        changed = live.live_event(Event.of(row))
        assert changed is not None
        assert (changed.name, changed.space_id) == ("drive.changed", linked_file.space.id)
        assert json.loads(changed.frame().decode().split("data: ", 1)[1]) == {
            "space_id": str(linked_file.space.id)
        }
    texts = [json.dumps(r.payload) for r in await session.scalars(select(EventOutbox))]
    texts += [json.dumps(a.details) for a in await session.scalars(select(AuditLog))]
    for name in (REPORT_NAME, "Neuer Name"):
        assert not any(name in t for t in texts)
    changes = await session.scalars(
        select(EventOutbox).where(EventOutbox.type == "ticket.updated").order_by(EventOutbox.id)
    )
    timeline = [body for row in changes for _, body in entries(Event.of(row))]
    assert [body["key"] for body in timeline] == ["ticket.drive_linked", "ticket.drive_unlinked"]


async def test_disconnecting_keeps_links_as_titles(
    people: People, linked_file: LinkedFile, session: AsyncSession
) -> None:
    r = await people.alice.delete(f"{ACCOUNTS}/{linked_file.alice_account}", params={"version": 2})
    assert r.status_code == 204, r.text
    listed = (
        await people.carol.get(f"/api/tickets/{linked_file.ticket['number']}/drive-links")
    ).json()["items"]
    assert [(i["id"], i["title"]) for i in listed] == [(linked_file.link["id"], REPORT_NAME)]
    stored = await session.scalar(
        select(DriveLink)
        .where(DriveLink.id == uuid.UUID(linked_file.link["id"]))
        .execution_options(populate_existing=True)
    )
    assert stored is not None and stored.account_id is None
    found = (await people.alice.get(f"{LINKS}/{linked_file.link['id']}")).json()
    assert (found["access"], found["file"]) == (False, None)


async def test_two_sessions_cannot_both_add_the_fifty_first_link(real_db: RealDb) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        member = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert member is not None
        session.add(IntegrationSetting(org_id=real_db.org_id, drive_enabled=True))
        spaces = SpaceRepository(session)
        space = await spaces.add(Space(org_id=real_db.org_id, kind=SpaceKind.TEAM, name="Nord"))
        await spaces.set_member(space.id, Principal.user(member.id), SpaceRole.EDITOR)
        status = TicketStatus(
            org_id=real_db.org_id, space_id=space.id, name="Offen", position=0, category="open"
        )
        session.add(status)
        await session.flush()
        ticket = await ticket_row(session, space, member, status_id=status.id)
        connector = Connector(  # only its being there is read (`shown_state`)
            org_id=real_db.org_id,
            scope=ConnectorScope.PERSONAL,
            owner_id=member.id,
            name=f"drive:{uuid.uuid4()}",
            auth_kind=AuthKind.HEADER,
            header_name="Authorization",
            secret_ref="enc:test",
            purpose=Purpose.DRIVE,
        )
        session.add(connector)
        await session.flush()
        account = DriveAccount(
            org_id=real_db.org_id,
            owner_id=member.id,
            connector_id=connector.id,
            state=AccountState.ACTIVE,
        )
        session.add(account)
        await session.flush()
        for n in range(MAX_PER_TARGET - 1):
            session.add(
                DriveLink(
                    org_id=real_db.org_id,
                    space_id=space.id,
                    ticket_id=ticket.id,
                    account_id=account.id,
                    file_id=f"f-{n}",
                    title=f"Datei {n}",
                    mime="text/plain",
                    added_by_type="user",
                    added_by_id=member.id,
                )
            )
        target = Target(TargetKind.TICKET, ticket.number)

    async def add(file_id: str) -> str:
        async with real_db.database.session_factory() as session, session.begin():
            actor = await actor_of(session, member)
            file = RemoteFile(file_id, file_id, "text/plain", False, 1, None, ())
            try:
                await LinkStore(session).store(actor, target, account.id, file, below=False)
            except Exception as refused:  # noqa: BLE001 (the code is what is compared)
                return getattr(refused, "code", type(refused).__name__)
            return "made"

    async with real_db.database.session_factory() as holder, holder.begin():
        await holder.execute(select(WorkItem).where(WorkItem.id == ticket.id).with_for_update())
        made = [asyncio.create_task(add(f"f-new-{n}")) for n in range(2)]
        await waiting_for_locks(real_db, 2)
    answers = await asyncio.gather(*made)
    assert sorted(answers) == ["drive.link_limit", "made"]
    async with real_db.database.session_factory() as session:
        count = await session.scalar(
            select(func.count()).select_from(DriveLink).where(DriveLink.ticket_id == ticket.id)
        )
        assert count == MAX_PER_TARGET


SECRET = "Geheimplan Fusion"


async def test_browsing_and_searching_leave_no_name_behind_and_reach_no_one_else(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Task 5: names come back to whoever may open the folder and go nowhere else: no
    log line of ours, outbox payload, audit entry or error carries one; who does not
    read the link gets the answer of an unknown id or nothing."""
    caplog.set_level(logging.DEBUG)
    from tests.test_drive_browse import team_folder  # noqa: PLC0415

    link = await team_folder(people, linked_file, drive_google)
    for file_id in ("d-sub", "f-deep", "f-in", "d-other", "f-secret"):
        drive_google.state.files[file_id].name = f"{SECRET} {file_id}"
        drive_google.state.files[file_id].content = b"Quartal"
    children = f"{LINKS}/{link['id']}/children"
    shown = await people.carol.get(children)
    assert shown.status_code == 200 and SECRET in shown.text
    found = await people.carol.get("/api/drive/search", params={"q": "Quartal"})
    assert found.status_code == 200 and SECRET in found.text
    assert "f-secret" not in found.text  # never what was not linked
    walked = await people.alice.post(f"{LINKS}/{link['id']}/walk", json={"version": 1})
    assert walked.status_code == 200, walked.text
    refused = await people.carol.get(children, params={"path": ["d-other"]})
    assert refused.status_code == 404 and SECRET not in refused.text
    # Nobody outside the space: an unknown link, an empty search, and Google not asked.
    before = len(drive_google.state.requests())
    for client in (people.gast, people.admin):
        r = await client.get("/api/drive/search", params={"q": "Quartal"})
        assert r.json()["items"] == [] and SECRET not in r.text
    r = await people.gast.get(children)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.link_not_found")
    assert len(drive_google.state.requests()) == before
    texts = [json.dumps(r.payload) for r in await session.scalars(select(EventOutbox))]
    texts += [json.dumps(a.details) for a in await session.scalars(select(AuditLog))]
    texts += [str(r.__dict__) for r in caplog.records if r.name.startswith("app")]
    assert not any(SECRET in t for t in texts)
