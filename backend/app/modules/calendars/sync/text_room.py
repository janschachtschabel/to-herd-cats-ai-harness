"""How much CalDAV text a link keeps (review M10b-B-2, re-check RC-M10b-7):
`calendar_event_link.remote_text` is the resource as last read or written, so a push
merges into it. Each text is at most `merge.MAX_BASE_BYTES` (256 KiB, `caldav/
changes.py`); a link keeps at most `LINK_TEXT_BYTES` (32 MiB) in sum. Beyond it:

- a read (`keep_read`) keeps no text and the event is read lossily (`lossy`: it takes
  only `busy` here, and a push of that writes TRANSP alone over the resource as it is
  read then, `caldav/writes.py`);
- a write (`keep_written`) keeps no text: the next push reads the resource first.

Only a `two_way` link keeps any (a busy-only one keeps times alone). Each round sums a
link's texts once (`EventLinkRepository.text_bytes`) and counts on from there, each
event link's own stored length taken off what it replaces; the sum may run high within
a round (a page rolled back, a text dropped), never low.
"""

import uuid
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.models import CalendarEventLink, LinkMode

LINK_TEXT_BYTES = 32 * 1024 * 1024


@dataclass
class TextRoom:
    """One round's sums of the texts its links keep."""

    sums: dict[uuid.UUID, int] = field(default_factory=dict)

    async def _kept(self, session: AsyncSession, known: CalendarEventLink, text: str) -> bool:
        repo = EventLinkRepository(session, known.org_id)
        if known.link_id not in self.sums:
            self.sums[known.link_id] = await repo.text_bytes(known.link_id)
        before = await repo.text_bytes(known.link_id, known.id) if known.id else 0
        total = self.sums[known.link_id] - before + len(text.encode())
        if total > LINK_TEXT_BYTES:
            return False
        self.sums[known.link_id] = total
        return True

    async def keep_read(
        self, session: AsyncSession, mode: str, known: CalendarEventLink, text: str | None
    ) -> None:
        """The text a read took, kept where there is room; else the event is lossy."""
        if mode != LinkMode.TWO_WAY or text is None:
            known.remote_text = None
        elif await self._kept(session, known, text):
            known.remote_text = text
        else:
            known.remote_text, known.lossy = None, True

    async def keep_written(
        self, session: AsyncSession, known: CalendarEventLink, text: str | None
    ) -> None:
        """The text a push wrote, kept where there is room."""
        kept = text is not None and await self._kept(session, known, text)
        known.remote_text = text if kept else None
