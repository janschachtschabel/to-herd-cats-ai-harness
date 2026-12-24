"""Audit AU3-7: claiming a ticket while its status is deleted. The deletion locks the
status and then its tickets; the claim must not hold the ticket while it waits for the
status."""

import asyncio
import uuid
from typing import Any

import pytest
from sqlalchemy import select

from app.core.access import Actor
from app.core.errors import Conflict
from app.core.principal import Principal
from app.modules.tickets.claiming import TicketClaims
from app.modules.tickets.status_repository import StatusRepository
from app.modules.tickets.statuses import StatusService
from app.modules.users.models import User
from tests.factories import login
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks


async def test_au3_7_a_claim_and_a_deletion_of_the_status_do_not_deadlock(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = await make_real_client()
    await login(client, real_db.owner_email)
    space = (await client.post("/api/spaces", json={"name": "T", "kind": "team"})).json()
    url = f"/api/spaces/{space['id']}/ticket-statuses"
    status = (await client.post(url, json={"name": "Eingang", "category": "open"})).json()
    other = next(
        s
        for s in (await client.get(url)).json()["items"]
        if s["category"] == "open" and s["id"] != status["id"]
    )
    r = await client.post(
        f"/api/spaces/{space['id']}/tickets", json={"title": "T", "status_id": status["id"]}
    )
    ticket = r.json()
    assert ticket["status"]["id"] == status["id"], r.text
    async with real_db.database.session_factory() as session:
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        actor = Actor(owner.org_id, Principal.user(owner.id), owner.system_role, frozenset())

    async def claim() -> Any:
        async with real_db.database.session_factory() as session, session.begin():
            agent = Principal.agent(uuid.uuid4())
            return await TicketClaims(session).claim(actor, ticket["number"], 1, agent, None)  # type: ignore[arg-type]

    claims: list[asyncio.Task[Any]] = []
    original = StatusRepository.in_space

    async def in_space(self: StatusRepository, space_id: uuid.UUID) -> Any:
        """The deletion holds the status now; its tickets come next."""
        claims.append(asyncio.create_task(claim()))
        await waiting_for_locks(real_db, 1)
        return await original(self, space_id)

    monkeypatch.setattr(StatusRepository, "in_space", in_space)
    async with real_db.database.session_factory() as session, session.begin():
        moved = await StatusService(session).delete(
            actor, uuid.UUID(status["id"]), status["version"], uuid.UUID(other["id"])
        )
    assert [str(ticket_id) for ticket_id, _ in moved] == [ticket["id"]]
    with pytest.raises(Conflict) as refused:  # the ticket changed: read it again
        await claims[0]
    assert refused.value.code == "ticket.version_conflict"
