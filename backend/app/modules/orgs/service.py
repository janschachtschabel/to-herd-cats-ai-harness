"""Installation bootstrap: the organisation and its first owner, from the environment
(`ensure_bootstrap`) or the setup wizard (`modules/setup`), both through
`found_installation`, which also closes the wizard for good.

The owner's password passes the checks every password passes (`core/password_check.py`,
module review M9a, N6): a breached one or one holding a context word (product,
organisation, the address) refuses the bootstrap (`BootstrapRefused`, nothing created)
and the start fails (`launch.bootstrap`)."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ValidationFailed
from app.core.models_base import utcnow
from app.core.password_check import context_words, refuse_guessable
from app.core.principal import SystemRole
from app.core.repository import advisory_xact_lock
from app.core.security import hash_password_async
from app.modules.messaging.channels import ChannelService
from app.modules.orgs.models import Organization
from app.modules.orgs.repository import OrganizationRepository
from app.modules.setup import state
from app.modules.setup.repository import SetupRepository
from app.modules.setup.state import Standing
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User
from app.modules.users.repository import UserRepository

logger = logging.getLogger(__name__)


class BootstrapRefused(Exception):  # noqa: N818 (a verdict)
    """HERD_BOOTSTRAP_ADMIN_PASSWORD is easy to guess; `code` says why (never the
    password)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


async def found_installation(
    session: AsyncSession,
    *,
    org_name: str,
    email: str,
    name: str,
    password: str,
    locale: str = "de",
    time_zone: str | None = None,
    marked: bool = True,
) -> User:
    """The organisation (unless one exists: it is kept as it is), its first owner, her
    personal space, the open space „Allgemein“ with its channel `#allgemein`, and the
    setup mark: the wizard is closed for good in the same transaction.

    Raises the password checks' `ValidationFailed` before anything is written. The
    caller holds the advisory lock `bootstrap`, has made sure nobody exists, and
    commits. `marked=False` only before the migration that makes the mark's table (it
    sets the mark, as a person exists then; review SU-1)."""
    await refuse_guessable(password, context_words(org_name=org_name, email=email, name=name))
    orgs = OrganizationRepository(session)
    org = await orgs.get_default()
    if org is None:
        org = await orgs.add(Organization(name=org_name))
    owner = await UserRepository(session).add(
        User(
            org_id=org.id,
            email=email.lower(),
            name=name,
            system_role=SystemRole.OWNER,
            password_hash=await hash_password_async(password),
            locale=locale,
            time_zone=time_zone,
        )
    )
    spaces = SpaceService(session)
    await spaces.create_personal(owner)
    if (general := await spaces.create_general(org.id)) is not None:
        await ChannelService(session).create_general(org.id, general.id)
    if marked:
        await SetupRepository(session).complete(utcnow())
    return owner


async def ensure_bootstrap(session: AsyncSession, settings: Settings) -> Standing:
    """While nobody exists and the installation was never set up: the first owner from
    HERD_BOOTSTRAP_* (`found_installation`), or, without them, the setup wizard opened
    (its row made) when the switch is on and a secret key is set.

    Someone exists: the setup mark is set if missing (a process of an older release
    made the owner), nothing else. The mark set: nothing, even when nobody exists
    (invariant E2; with HERD_BOOTSTRAP_* set, one warning `setup.closed_without_people`,
    review SB-5). Idempotent and safe when several replicas start at once: they queue on
    an advisory lock. The caller commits.

    Started before the migration (reviews SB-4, SU-1; warning `setup.not_migrated`): with
    people, closed; with nobody and HERD_BOOTSTRAP_* the owner is made at once when only
    the wizard's table is missing (the migration then sets the mark); on a schema still
    at the release before, making her writes columns it lacks, so the start fails and
    the process comes back until the migration ran (review RS-3); with no table at all,
    or nobody and no variables, `WAITING`, judged afresh once the tables exist by the
    setup routes, the password sign-in and an OIDC sign-in's start
    (`setup/catch_up.py`), with no restart.
    """
    await advisory_xact_lock(session, "bootstrap")
    setup = SetupRepository(session)
    migrated = await setup.present()
    if not migrated:
        logger.warning("setup.not_migrated")
        if not await setup.present("app_user"):
            # Nothing migrated yet: not even who exists can be read.
            state.wait_for_migration()
            return Standing.WAITING
    users = UserRepository(session)
    if await users.exists_any():
        if migrated:
            await setup.complete(utcnow())
        else:
            state.remember_closed()
        return Standing.CLOSED
    row = await setup.row() if migrated else None
    email = settings.bootstrap_admin_email
    password = settings.bootstrap_admin_password.get_secret_value()
    if row is not None and row.completed_at is not None:
        if email or password:
            # Set up once, and nobody is left (review SB-5): the variables make nobody.
            logger.warning("setup.closed_without_people")
        return Standing.CLOSED
    if email and password:
        await _found_from_env(session, settings, email, password, marked=migrated)
        return Standing.CLOSED
    if not migrated:
        state.wait_for_migration()
        return Standing.WAITING
    if (reason := state.unavailable_reason(settings)) is not None:
        # Nobody can log in yet; the operator has to set the variables and restart.
        logger.warning("setup.unavailable", extra={"reason": reason})
        logger.warning("bootstrap.skipped", extra={"reason": "credentials_not_configured"})
        return Standing.UNAVAILABLE
    await setup.ensure_row()
    return Standing.OPEN


async def _found_from_env(
    session: AsyncSession, settings: Settings, email: str, password: str, *, marked: bool
) -> None:
    org = await OrganizationRepository(session).get_default()
    try:
        owner = await found_installation(
            session,
            org_name=org.name if org is not None else settings.bootstrap_org_name,
            email=email,
            name=email.split("@")[0],
            password=password,
            marked=marked,
        )
    except ValidationFailed as refused:
        # Logged by the caller: a start ends (`launch.bootstrap`), a waiting process
        # says it once (`setup/catch_up.py`).
        raise BootstrapRefused(refused.code) from None
    logger.info("bootstrap.created", extra={"org_id": str(owner.org_id), "user_id": str(owner.id)})
