"""The setup code in the start's output (plan Einrichtungsassistent, decision 5).

While the wizard is open, each start of an API process prints two lines on stdout,
German and English like `app.stack init`: where the wizard is and its code. Never
through the logging (no JSON record, no OTLP export), never after the wizard closed,
in no error, audit or answer: the one reasoned exception to "no secrets in logs"
(`docs/SICHERHEIT.md`). The code opens nothing once someone exists."""

import sys
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import TextIO

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.setup import state
from app.modules.setup.code import setup_code
from app.modules.setup.repository import SetupRepository
from app.modules.setup.state import Standing

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


async def announce(
    standing: Standing,
    settings: Settings,
    session_factory: SessionFactory,
    out: TextIO | None = None,
) -> None:
    if standing is not Standing.OPEN or settings.secret_key is None:
        return
    async with session_factory() as session:
        await announce_in(session, settings, out)


async def announce_in(session: AsyncSession, settings: Settings, out: TextIO | None = None) -> None:
    """The two lines, read with the caller's session, while the wizard is open (also
    when a process that waited for its migration judged it open, review SU-1)."""
    if settings.secret_key is None or not await state.is_open(session, settings):
        return  # another node finished meanwhile
    row = await SetupRepository(session).row()
    if row is None:
        return
    shown = setup_code(settings.secret_key.get_secret_value(), row.nonce)
    out = out if out is not None else sys.stdout
    print(_where(settings.public_url), file=out, flush=True)
    print(f"setup: Einrichtungscode / setup code: {shown}", file=out, flush=True)


def _where(public_url: str | None) -> str:
    """The wizard's address; without HERD_PUBLIC_URL the path in words (review SB-6)."""
    if public_url:
        return f"setup: Einrichtung offen / setup is open: {public_url}/setup"
    return (
        "setup: Einrichtung offen unter /setup der Adresse dieser Installation"
        " / setup is open at /setup of this installation's address"
    )
