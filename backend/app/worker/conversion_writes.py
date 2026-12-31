"""What the conversion loop's last transaction writes on a row (`worker/conversion.py`),
each with the word its metric counts (`herd_conversions_total`), None for nothing to
count. The rules are `wiki/conversion_outcome.py`'s."""

from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.conversion.registry import Markdown
from app.modules.wiki import conversion_outcome
from app.modules.wiki.conversion_models import AttachmentConversion

Write = Callable[[AsyncSession, AttachmentConversion, datetime], Awaitable[str | None]]

TOO_LARGE, TOO_COSTLY, EMPTY, PROTECTED = "too_large", "too_costly", "empty", "protected"
_CODES = {
    TOO_LARGE: conversion_outcome.TOO_LARGE,
    TOO_COSTLY: conversion_outcome.TOO_COSTLY,
    EMPTY: conversion_outcome.EMPTY,
    PROTECTED: conversion_outcome.PROTECTED,
}


def failed(outcome: str) -> Write:
    async def write(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
        conversion_outcome.failed(row, _CODES[outcome], now=now)
        return outcome

    return write


def done(markdown: Markdown) -> Write:
    async def write(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
        await conversion_outcome.done(session, row, markdown, now)
        return "done"

    return write


async def again(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
    return "unavailable" if conversion_outcome.again(row, now) else "retried"


async def error(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
    failed = conversion_outcome.again(row, now, code=conversion_outcome.ERROR)
    return "error" if failed else "retried"


async def released(session: AsyncSession, row: AttachmentConversion, now: datetime) -> None:
    conversion_outcome.released(row, now)


async def stopped(session: AsyncSession, row: AttachmentConversion, now: datetime) -> None:
    conversion_outcome.released(row, now, wait=timedelta(0))
