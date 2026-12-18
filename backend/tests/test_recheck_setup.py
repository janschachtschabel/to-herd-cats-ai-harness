"""Re-check of the setup wizard's last fix wave (reviews SB-1..6, SU-1..5)."""

from httpx import AsyncClient
from sqlalchemy import func, select

from app.modules.orgs.service import ensure_bootstrap
from app.modules.setup.state import Standing
from app.modules.users.models import User
from tests.factories_setup import Fresh, settings_with
from tests.test_setup_state import ENV
from tests.test_setup_unmigrated import _hide, _migrate, app_env

__all__ = ["app_env"]

CSRF = {"X-Requested-With": "herd"}


async def test_rs1_the_variables_owner_signs_in_once_migrated_without_a_browser(
    fresh: Fresh, client: AsyncClient, app_env: None
) -> None:
    """RS-1: a process that started before the migration makes the HERD_BOOTSTRAP_*
    owner only when someone asks a setup route (the sign-in *page* does). A client that
    signs in through the API alone (a script, a smoke test, `demo_seed`, `/mcp` set-up)
    never asks one: the installation is ready, nobody exists, and the configured
    owner's sign-in is 401 until a browser opens the sign-in page or the pod restarts.
    Seen on the real app (`HERD_ROLE=api` before `HERD_ROLE=migrate`): `/ready` 200,
    `app_user` 0 rows, sign-in 401; after one `GET /api/setup/status`, 200."""
    session = fresh.session
    await _hide(session, "installation_setup", "app_user")
    assert await ensure_bootstrap(session, settings_with(**ENV)) is Standing.WAITING
    await _migrate(session, "installation_setup", "app_user")

    answer = await client.post(
        "/api/auth/login",
        json={"email": ENV["bootstrap_admin_email"], "password": "lantern-orbit-73-q"},
        headers=CSRF,
    )

    assert await session.scalar(select(func.count()).select_from(User)) == 1
    assert answer.status_code == 200
