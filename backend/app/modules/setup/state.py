"""Whether the setup wizard is open (plan Einrichtungsassistent, decisions 1 and 2).

Open exactly when all hold: `HERD_SETUP_ENABLED` is on, `HERD_SECRET_KEY` is set, the
row `installation_setup` carries no `completed_at`, and nobody exists (active or not).
The mark alone is not enough: a process of an older release may make the first owner
without setting it, so people close it too, and the next start sets the mark.

"Closed" is final, so a process remembers it and asks the database no more; "open" is
read again every time. A process that started before the migration (review SU-1)
*waits*: closed while it waits, and the setup routes, the password sign-in and an OIDC
sign-in's start judge it afresh once the tables exist (`setup/catch_up.py`). `forget()`
exists for tests only."""

from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.setup.repository import SetupRepository
from app.modules.users.repository import UserRepository


class Standing(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    UNAVAILABLE = "unavailable"  # nobody exists, but the switch is off or no key is set
    WAITING = "waiting"  # started before the migration, nobody made yet (review SU-1)


_closed = False
_waiting = False
_refused = False


def closed_for_good() -> bool:
    """Whether this process has seen the wizard closed (then it never asks again)."""
    return _closed


def forget() -> None:
    """Tests only: a new database may be empty again."""
    global _closed, _waiting, _refused
    _closed = False
    _waiting = False
    _refused = False


def waiting() -> bool:
    """Whether this process started before the migration and has not judged since."""
    return _waiting


def wait_for_migration() -> None:
    global _waiting
    _waiting = True


def first_refusal() -> bool:
    """True the first time a waiting process meets a guessable bootstrap password, so
    it logs the refusal once however often it judges again (review RS-2)."""
    global _refused
    first = not _refused
    _refused = True
    return first


def caught_up() -> None:
    global _waiting
    _waiting = False


def remember_closed() -> None:
    global _closed
    _closed = True


def unavailable_reason(settings: Settings) -> str | None:
    """Why the wizard cannot open whatever the database says, or None."""
    if not settings.setup_enabled:
        return "disabled"
    key = settings.secret_key
    if key is None or not key.get_secret_value():
        return "secret_key_missing"
    return None


async def is_open(session: AsyncSession, settings: Settings) -> bool:
    if _closed or _waiting or unavailable_reason(settings) is not None:
        return False
    row = await SetupRepository(session).row()
    if row is None:  # not made yet (the start makes it): closed in doubt
        return False
    if row.completed_at is not None or await UserRepository(session).exists_any():
        remember_closed()
        return False
    return True
