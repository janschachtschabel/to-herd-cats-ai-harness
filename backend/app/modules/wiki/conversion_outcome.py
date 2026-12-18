"""What a conversion leaves on its row (plan M5 rest, decision 6), written in the
conversion loop's last transaction, with the row locked.

- Only the worker whose lease and claimed version are still the row's, and whose
  lease has not run out by the loop's clock, writes anything (`held`): one that
  outlived its lease (taken over or not), a row queued again meanwhile ("Neu umwandeln":
  its lease let go, its version raised) or a row gone with its attachment takes no
  result (as `calendars/subscription_outcome.held`).
- `done`: the text, whether it was cut, when; `failed`: one of `CODES`, at once (a file
  too large, too costly, without text, or the storage failing for the fifth time);
  `again`: a passing failure of the storage, due again after `BACKOFF` doubling to
  `LONGEST`, the fifth `conversion.unavailable`; `released`: the lease given back,
  nothing counted (the process's child slots were full). Each raises `version` but
  `released`, and lets the lease go.
"""

import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.conversion.registry import Markdown
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversion_repository import ConversionRepository

TOO_LARGE = "conversion.too_large"
TOO_COSTLY = "conversion.too_costly"
EMPTY = "conversion.empty"
UNAVAILABLE = "conversion.unavailable"
CODES = frozenset({TOO_LARGE, TOO_COSTLY, EMPTY, UNAVAILABLE})

BACKOFF = timedelta(minutes=1)
LONGEST = timedelta(hours=1)
MAX_ATTEMPTS = 5
BUSY_WAIT = timedelta(minutes=1)


async def held(
    session: AsyncSession,
    attachment_id: uuid.UUID,
    lease: datetime,
    version: int,
    now: datetime,
) -> AttachmentConversion | None:
    """The row locked, while it is still leased to `lease` at `version` and the lease
    runs; else None (nothing to write)."""
    if lease <= now:
        return None
    row = await ConversionRepository(session).get(attachment_id, lock=True)
    if row is None or row.leased_until != lease or row.version != version:
        return None
    return row


def done(row: AttachmentConversion, markdown: Markdown, now: datetime) -> None:
    row.state = ConversionState.DONE
    row.markdown = markdown.text
    row.truncated = markdown.truncated
    row.converted_at = now
    row.error_code = None
    _settled(row)


def failed(row: AttachmentConversion, code: str) -> None:
    if code not in CODES:
        raise ValueError("an unknown code")
    row.state = ConversionState.FAILED
    row.error_code = code
    row.markdown = None
    _settled(row)


def again(row: AttachmentConversion, now: datetime) -> bool:
    """A passing failure: due again after the backoff; the fifth fails the row
    (`conversion.unavailable`). Whether it failed."""
    row.attempts += 1
    if row.attempts >= MAX_ATTEMPTS:
        failed(row, UNAVAILABLE)
        return True
    row.next_attempt_at = now + min(BACKOFF * 2 ** (row.attempts - 1), LONGEST)
    _settled(row)
    return False


def released(row: AttachmentConversion, now: datetime) -> None:
    row.next_attempt_at = now + BUSY_WAIT
    row.leased_until = None


def _settled(row: AttachmentConversion) -> None:
    row.leased_until = None
    row.version += 1
