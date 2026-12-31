"""What a conversion leaves on its row (plan M5 rest, decision 6), written in the
conversion loop's last transaction, with the row locked.

- Only the worker whose lease and claimed version are still the row's, and whose
  lease has not run out by the loop's clock, writes anything (`held`): one that
  outlived its lease (taken over or not), a row queued again meanwhile ("Neu umwandeln":
  its lease let go, its version raised) or a row gone with its attachment takes no
  result (as `calendars/subscription_outcome.held`).
- `done`: the text, whether it was cut, when, and how much of it the search column
  covers (`search_chars`, review M5 RA3-1): PostgreSQL refuses a full-text vector over
  1 MiB (SQLSTATE 54000), which a text within the page's 200,000 characters can pass
  (many distinct short words, each with a German and a simple lexeme), so the write is
  tried in a savepoint and, refused, again with `SEARCH_SHRINK` of the characters,
  down to none: a `done` row is always written, its search covering a prefix only
  where the whole would not fit. A vector that fits, but beyond `SEARCH_BYTES` (3/4
  of the bound, as PostgreSQL counts it), is shrunk the same way (module review M5
  MA5-5): the column is generated, so a restore reckons it again, maybe under
  another stemmer, and one row over the bound would fail the whole restore.
- `failed`: one of `CODES`, at once (a file too large, too costly, without text), when
  (`converted_at`: when its outcome was written).
- `begun`: the attempt counted before the file is read, in the transaction that copies
  what to read (review M5 RA8-7): a file that takes the whole process down is counted
  too, and one begun `MAX_ATTEMPTS` times without an outcome is given up
  (`conversion.error`, `GivenUp`).
- `again`: a passing failure, due again after `BACKOFF` doubling to `LONGEST`; the
  fifth fails the row with its code: `conversion.unavailable` for the storage,
  `conversion.error` for anything unexpected (review M5 RA3-1: no row is taken for
  ever, and a failing one moves behind the rows due before its next attempt).
- `released`: the lease and the attempt given back (the process's child slots were
  full, or it stops in good order).

Each raises `version` but `released`, and lets the lease go.
"""

import uuid
from datetime import datetime, timedelta

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_errors import sqlstate_of
from app.modules.conversion.registry import Markdown
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversion_repository import ConversionRepository, ToConvert

TOO_LARGE = "conversion.too_large"
TOO_COSTLY = "conversion.too_costly"
EMPTY = "conversion.empty"
PROTECTED = "conversion.protected"
UNAVAILABLE = "conversion.unavailable"
ERROR = "conversion.error"
CODES = frozenset({TOO_LARGE, TOO_COSTLY, EMPTY, PROTECTED, UNAVAILABLE, ERROR})

BACKOFF = timedelta(minutes=1)
LONGEST = timedelta(hours=1)
MAX_ATTEMPTS = 5
BUSY_WAIT = timedelta(minutes=1)
SEARCH_SHRINK = (3, 4)  # a refused vector is tried again with 3/4 of the characters
SEARCH_BYTES = 786_432  # 3/4 of PostgreSQL's 1 MiB for one vector (MA5-5)
_PROGRAM_LIMIT = "54000"  # "string is too long for tsvector"


class GivenUp:
    """`begun` found the attempts used up and failed the row."""


async def begun(
    session: AsyncSession, attachment_id: uuid.UUID, lease: datetime, version: int, now: datetime
) -> ToConvert | GivenUp | None:
    """One attempt more on the row still held (`held`), and what to read; None for a row
    changed or taken over since the claim. `version` stays: the outcome asks for it."""
    row = await held(session, attachment_id, lease, version, now)
    if row is None:
        return None
    if row.attempts >= MAX_ATTEMPTS:
        failed(row, ERROR, now=now)
        return GivenUp()
    found = await ConversionRepository(session).to_convert(attachment_id, lease, version)
    if found is not None:
        row.attempts += 1
    return found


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


async def done(
    session: AsyncSession, row: AttachmentConversion, markdown: Markdown, now: datetime
) -> None:
    """The row `done` with its text; its search column over as much of the text as
    PostgreSQL's vector takes with a margin (the whole, or a prefix)."""
    chars = len(markdown.text)
    conversions = ConversionRepository(session)
    while True:
        try:
            async with session.begin_nested():
                _done(row, markdown, now, chars)
                await session.flush()
                if chars and await conversions.search_bytes(row.attachment_id) > SEARCH_BYTES:
                    raise _TooNear
            return
        except _TooNear:
            pass
        except DBAPIError as exc:
            if chars == 0 or sqlstate_of(exc) != _PROGRAM_LIMIT:
                raise
        await session.refresh(row)  # the savepoint's changes are gone
        chars = chars * SEARCH_SHRINK[0] // SEARCH_SHRINK[1]


class _TooNear(Exception):
    """The vector fits, but within the margin of PostgreSQL's bound."""


def _done(row: AttachmentConversion, markdown: Markdown, now: datetime, chars: int) -> None:
    row.state = ConversionState.DONE
    row.markdown = markdown.text
    row.search_chars = chars
    row.truncated = markdown.truncated
    row.converted_at = now
    row.error_code = None
    _settled(row)


def failed(row: AttachmentConversion, code: str, *, now: datetime) -> None:
    if code not in CODES:
        raise ValueError("an unknown code")
    row.state = ConversionState.FAILED
    row.error_code = code
    row.markdown = None
    row.search_chars = 0
    row.converted_at = now
    _settled(row)


def again(row: AttachmentConversion, now: datetime, *, code: str = UNAVAILABLE) -> bool:
    """A passing failure, counted when it was begun: due again after the backoff; the
    fifth fails the row with `code`. Whether it failed."""
    if row.attempts >= MAX_ATTEMPTS:
        failed(row, code, now=now)
        return True
    row.next_attempt_at = now + min(BACKOFF * 2 ** (row.attempts - 1), LONGEST)
    _settled(row)
    return False


def released(row: AttachmentConversion, now: datetime, *, wait: timedelta = BUSY_WAIT) -> None:
    row.attempts = max(row.attempts - 1, 0)
    row.next_attempt_at = now + wait
    row.leased_until = None


def _settled(row: AttachmentConversion) -> None:
    row.leased_until = None
    row.version += 1
