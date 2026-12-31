"""Changes of boards live: one outbox event `board.changed` with the space's and the board's
id only, for the space's members alone (never by admin power, as the calendars). A browser
then asks for what came after the revision it holds."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Acting, Event, emit
from app.modules.boards.models import Board
from app.modules.messaging.live_events import BOARD, LIVE_CHANNEL, LiveEvent

CHANGED = "board.changed"
TYPES = (CHANGED,)


async def announce(session: AsyncSession, actor: Acting, board: Board) -> None:
    await emit(
        session,
        type=CHANGED,
        actor=actor,
        space_id=board.space_id,
        subject_type="board",
        subject_id=board.id,
        payload={"board_id": str(board.id)},
    )


async def publish(session: AsyncSession, event: Event) -> None:
    """Outbox handler: NOTIFY every API process. A second delivery costs one more look."""
    if event.space_id is None:
        return
    live = LiveEvent(
        name=BOARD,
        org_id=event.org_id,
        conversation_id=None,
        message_id=None,
        parent_id=None,
        user_id=None,
        space_id=event.space_id,
        board_id=uuid.UUID(str(event.payload["board_id"])),
    )
    await session.execute(select(func.pg_notify(LIVE_CHANNEL, live.payload())))
