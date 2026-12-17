"""Review of the setup wizard, Tasks 3 to 6 and the fix wave (report
`.superpowers/sdd/final/review-setup-ui.md`). Each test proves one finding: it fails
now and should pass once the finding is fixed."""

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text

from app.modules.orgs.service import ensure_bootstrap
from app.modules.setup import state
from app.modules.users.models import User
from tests.factories_setup import Fresh, settings_with
from tests.test_setup_state import ENV


@pytest.mark.parametrize("env", [True, False])
async def test_su1_an_empty_installation_started_before_the_migration_keeps_a_way_in(
    fresh: Fresh, client: AsyncClient, env: bool
) -> None:
    """SU-1: the chart's bundled PostgreSQL lets an API pod start while the migrate job
    still runs. Before the SB-4 fix that start ended on the missing table and the pod
    came back after the migration (`job-migrate.yaml` still says so). Now it goes on
    serving, counts the wizard as closed for the life of the process and skips
    HERD_BOOTSTRAP_ADMIN_*: on an installation with nobody in it, no owner is ever made
    and no wizard opens until someone restarts the pod. Either the start must end (the
    container starts again), or the process must offer the way in once the table is
    there."""
    session = fresh.session
    await session.execute(text("ALTER TABLE installation_setup RENAME TO setup_not_yet"))
    settings = settings_with(**ENV) if env else settings_with()
    ended = False
    try:
        async with session.begin_nested():
            await ensure_bootstrap(session, settings)
    except Exception:
        ended = True  # the start ends; the container is started again after the migration
    await session.execute(text("ALTER TABLE setup_not_yet RENAME TO installation_setup"))
    try:
        if ended:
            return
        # The process went on serving; the migration has run meanwhile.
        people = await session.scalar(select(func.count()).select_from(User))
        if env:
            assert people == 1, "HERD_BOOTSTRAP_ADMIN_* made nobody and nothing will"
        else:
            assert (await client.get("/api/setup/status")).json() == {"open": True}
    finally:
        state.forget()
