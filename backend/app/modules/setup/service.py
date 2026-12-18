"""The setup wizard's rules (plan Einrichtungsassistent, decisions 6 to 10).

Only who has the code: wrong codes count per sending address (`FailureLimiter`, the
sign-in's per-address limit, 429 `setup.limited`); there is no limit across addresses
(it would let anyone lock the operator out; 100 bits are not guessed online). The
password is hashed only once the code was right. Completing takes the start's advisory
lock `bootstrap` and asks again whether the wizard is open: the loser of two at once
gets 409 `setup.completed`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import actor_for
from app.core.config import Settings
from app.core.errors import Conflict, Forbidden, RateLimited, ValidationFailed
from app.core.failure_limit import FailureLimiter
from app.core.ratelimit import limit_key
from app.core.repository import advisory_xact_lock
from app.modules.audit.recorder import record
from app.modules.auth.context import AuthContext
from app.modules.calendars import zones
from app.modules.orgs.service import found_installation
from app.modules.setup import state
from app.modules.setup.catch_up import catch_up
from app.modules.setup.code import matches, setup_code
from app.modules.setup.repository import SetupRepository
from app.modules.setup.schemas import SetupIn
from app.modules.users.models import User

COMPLETED = "setup.completed"


class SetupService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings

    async def is_open(self) -> bool:
        """Open or not; a process that started before the migration judges it afresh
        here first (the setup routes alone, never an ordinary request; review SU-1)."""
        if state.waiting():
            await catch_up(self.session, self.settings)
        return await state.is_open(self.session, self.settings)

    async def check_code(self, given: str, address: str | None) -> None:
        """403 `setup.code_invalid` (counted) or 429 `setup.limited`; a right code
        leaves nothing behind. Commits."""
        limiter = FailureLimiter(
            self.session,
            f"setup-code-fail-addr:{limit_key(address)}",
            limit=self.settings.login_ip_rate_limit_per_minute,
        )
        attempt = await limiter.begin()
        if attempt is None:
            raise RateLimited(code="setup.limited")
        if not await self._right(given):
            await limiter.fail(attempt)
            raise Forbidden(code="setup.code_invalid")
        await limiter.end(attempt)
        await self.session.commit()

    async def complete(self, body: SetupIn, address: str | None) -> User:
        """The organisation, its first owner and the mark, in the caller's transaction
        (the caller opens her session and commits)."""
        await self.check_code(body.code, address)
        if body.time_zone is not None and body.time_zone not in zones.names():
            raise ValidationFailed(code="users.invalid_time_zone")
        await advisory_xact_lock(self.session, "bootstrap")
        if not await state.is_open(self.session, self.settings):
            raise Conflict(code=COMPLETED)
        owner = await found_installation(
            self.session,
            org_name=body.org_name,
            email=str(body.email),
            name=body.name,
            password=body.password,
            locale=body.locale,
            time_zone=body.time_zone,
        )
        actor = await actor_for(self.session, AuthContext(user=owner))
        await record(self.session, actor, COMPLETED, "user", owner.id, {"via": "wizard"})
        return owner

    async def _right(self, given: str) -> bool:
        key = self.settings.secret_key
        row = await SetupRepository(self.session).row()
        if key is None or row is None:
            return False
        return matches(given, setup_code(key.get_secret_value(), row.nonce))
