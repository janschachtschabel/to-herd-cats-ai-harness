"""Whether an installation is fresh (plan Schlusspaket decision 4): no ticket, no
message a person wrote, no team or open space but the shipped „Allgemein“ and no page
outside personal spaces. Personal spaces, system entries and default calendars do not
count. A fresh one loads the demo on a confirmation; any other only on the typed word
and after a backup."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.demo.repository import DemoRepository


@dataclass(frozen=True, slots=True)
class Standing:
    fresh: bool
    tickets: int
    messages: int
    spaces: int
    pages: int


async def standing(session: AsyncSession, org_id: uuid.UUID) -> Standing:
    repo = DemoRepository(session)
    tickets = await repo.tickets(org_id)
    messages = await repo.messages(org_id)
    spaces = await repo.spaces(org_id)
    pages = await repo.pages(org_id)
    fresh = not (tickets or messages or spaces or pages)
    return Standing(fresh, tickets, messages, spaces, pages)
