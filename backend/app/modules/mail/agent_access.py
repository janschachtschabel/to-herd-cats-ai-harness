"""What an agent's run may know of and reach in mail (plan M11 decision 19, reading
part, J6, J7; task 18's tools, `agents/toolbox/mail_reading.py`). Plain values in and
out: `mail` never imports `agents`.

- `mailboxes()`: the asking person's own personal mailboxes that she opened to her
  agents (`mailbox.ai_access`), only where the run works for her alone (`own_person`:
  alone with her or in her own automation, `agents/own_things.py`) and acts as her,
  while she holds `mail.connect`, while the mailbox is usable (state, provider,
  connector) and while her personal space's AI policy admits the run's data location.
  **Never a team mailbox** (J6): a space's mail reaches agents only as tickets and
  messages a person or the intake took over (`agents/outside_mark.py`). Any other id
  answers like an unknown one.
- `access(id)`: its `Access`, built in the transaction without a network call, with
  its plain `MailboxRef`; a code when it cannot be built now.
- `personal_space()`: what the run notes in `Reads.own_spaces` for what it read."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.errors import AppError
from app.core.principal import PrincipalType
from app.modules.ai.models import DataLocation
from app.modules.mail.access import USABLE, MailboxRef, connector_of, of_mailbox, ref_of
from app.modules.mail.agent_repository import AgentMailRepository
from app.modules.mail.models import Mailbox
from app.modules.mail.provider import Access
from app.modules.mail.providers import PROVIDERS


@dataclass(frozen=True, slots=True)
class Usable:
    """A mailbox as a run may know it: its id and the label its owner gave it."""

    mailbox_id: uuid.UUID
    label: str


@dataclass(frozen=True, slots=True)
class Reached:
    ref: MailboxRef
    access: Access


class AgentMail:
    def __init__(
        self,
        session: AsyncSession,
        actor: Actor,
        location: DataLocation,
        own_person: uuid.UUID | None,
    ) -> None:
        self.session = session
        self.actor = actor
        self.location = location
        mine = actor.principal.type == PrincipalType.USER and actor.principal.id == own_person
        self.own_person = own_person if mine else None
        self._repo = AgentMailRepository(session, actor.org_id)
        self._rows: list[Mailbox] | None = None

    async def _usable(self) -> list[Mailbox]:
        if self._rows is None:
            self._rows = []
            owner = self.own_person
            if (
                owner is not None
                and await can(self.session, self.actor, Action.MAIL_CONNECT)
                and await self._repo.personal_space_allows(owner, self.location) is not None
            ):
                rows = await self._repo.opened_to_agents(owner)
                self._rows = [
                    box
                    for box in rows
                    if box.owner_id == owner  # never a space's (J6)
                    and box.shown_state in USABLE
                    and box.kind in PROVIDERS
                    and box.connector_id is not None
                    and box.address is not None
                ]
        return self._rows

    async def mailboxes(self) -> list[Usable]:
        return [Usable(box.id, box.label) for box in await self._usable()]

    async def find(self, mailbox_id: uuid.UUID) -> Usable | None:
        for box in await self._usable():
            if box.id == mailbox_id:
                return Usable(box.id, box.label)
        return None

    async def access(self, mailbox_id: uuid.UUID) -> Reached | str:
        """The mailbox's access now, or the code why not (its connector gone, a
        credential that does not read: `mailbox.needs_reconnect`)."""
        box = next((b for b in await self._usable() if b.id == mailbox_id), None)
        if box is None:
            return "mailbox.not_found"
        connector = await connector_of(self.session, box)
        if connector is None:
            return "mailbox.needs_reconnect"
        try:
            return Reached(ref_of(box), await of_mailbox(self.session, box, connector))
        except AppError as refused:
            return refused.code

    async def personal_space(self) -> uuid.UUID | None:
        if self.own_person is None:
            return None
        return await self._repo.personal_space_allows(self.own_person, self.location)


async def for_call(
    session: AsyncSession, actor: Actor, location: DataLocation, *, own_person: uuid.UUID | None
) -> AgentMail:
    return AgentMail(session, actor, location, own_person)
