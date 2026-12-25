"""The people of the organisation as they present themselves to the team: name,
position, introduction, picture (`users/profile.py` is where each changes their own).

Needs `directory.read` (everyone but guests; a guest sees only themselves), else 403 for
every id alike. Never an e-mail address or a role. Of a deactivated person only the name
is left; who waits for approval, and an unknown id, is 404 `people.not_found`. Agents and
`/mcp` read none of it: no tool names this module."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import NotFound
from app.core.pagination import Page, decode_key_cursor, encode_key_cursor
from app.modules.groups.models import Group
from app.modules.people.repository import PeopleRepository
from app.modules.people.schemas import PeopleQuery
from app.modules.users.models import User
from app.modules.users.photo_repository import PhotoRepository


class PeopleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.people = PeopleRepository(session)

    async def search(self, actor: Actor, query: PeopleQuery) -> Page[User]:
        await require(self.session, actor, Action.DIRECTORY_READ)
        after = decode_key_cursor(query.cursor) if query.cursor else None
        rows = await self.people.search(
            actor.org_id, query.q.strip(), after, query.limit + 1, team_id=query.team_id
        )
        items = rows[: query.limit]
        last = items[-1] if len(rows) > query.limit else None
        return Page[User](
            items=[user for user, _ in items],
            next_cursor=encode_key_cursor(last[1], last[0].id) if last else None,
        )

    async def teams_of(self, actor: Actor, people: Sequence[User]) -> dict[uuid.UUID, list[Group]]:
        """The teams of people the actor just read."""
        return await self.people.teams_of(actor.org_id, [p.id for p in people])

    async def get(self, actor: Actor, user_id: uuid.UUID) -> User:
        if user_id != actor.principal.id:
            await require(self.session, actor, Action.DIRECTORY_READ)
        user = await self.people.get(actor.org_id, user_id)
        if user is None:
            raise NotFound(code="people.not_found")
        return user

    async def photo(self, actor: Actor, user_id: uuid.UUID) -> tuple[bytes, str]:
        """The picture and its tag; 404 `people.no_photo` without one."""
        user = await self.get(actor, user_id)
        data = None
        if user.is_active and user.photo_tag is not None:
            data = await PhotoRepository(self.session).get(actor.org_id, user.id)
        if data is None or user.photo_tag is None:
            raise NotFound(code="people.no_photo")
        return data, user.photo_tag
