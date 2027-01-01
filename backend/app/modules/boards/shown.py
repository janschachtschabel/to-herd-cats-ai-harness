"""What lies on a board as its reader is told: with the authors' names and the votes."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.principal import PrincipalType
from app.modules.boards.item_schemas import BoardItemOut, BoardItemsOut
from app.modules.boards.items import Contents
from app.modules.boards.vote_repository import VoteRepository
from app.modules.directory.repository import DirectoryRepository


async def shown(session: AsyncSession, actor: Actor, found: Contents) -> BoardItemsOut:
    authors = {(item.author_type, item.author_id) for item in found.items}
    names = await DirectoryRepository(session).names(
        actor.org_id,
        [id_ for kind, id_ in authors if kind == PrincipalType.USER],
        [id_ for kind, id_ in authors if kind == PrincipalType.AGENT],
        viewer=actor.principal.id,
        assistant=True,
    )
    votes = await VoteRepository(session, actor.org_id).counted(
        [item.id for item in found.items], actor.principal.id
    )
    items = [
        BoardItemOut.of(item, names.get((item.author_type, item.author_id)), votes.get(item.id, ()))
        for item in found.items
    ]
    return BoardItemsOut(items=items, revision=found.revision, more=found.more)
