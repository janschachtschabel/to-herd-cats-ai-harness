"""Where the calendar's measurements write (plan M10 Task 23): only the installation's
organisation signs in, so the subcommands run in any order on one database (review
R23-9), and only a database named for measuring is written without asking (R23-8)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.repository import OrganizationRepository
from scripts import measure_calendar_app as app_of
from scripts import measure_calendar_people as people_of
from scripts import measure_calendar_seed as stock_of

AT = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


async def test_a_run_of_its_own_never_becomes_the_installation(session: AsyncSession) -> None:
    """On an empty database a run of its own (reminders, sync) first makes the
    installation's organisation, so a later stock or import still signs in there."""
    org_id, _ = await people_of.organisation(session, "Erinnerungen", 1, AT)
    installation = await OrganizationRepository(session).get_default()
    assert installation is not None and installation.id != org_id
    signed, (person,) = await people_of.organisation(session, "Import", 1, AT, signs_in=True)
    assert signed == installation.id and person.user.org_id == installation.id
    again, _ = await people_of.organisation(session, "Abgleich", 1, AT)
    assert again not in (org_id, installation.id)


async def test_the_stock_is_looked_up_in_the_installation(session: AsyncSession) -> None:
    await people_of.organisation(session, "Erinnerungen", 1, AT)
    assert await stock_of.find(session) is None  # no stock yet, whatever ran before


@pytest.mark.parametrize(
    ("url", "own", "refused"),
    [
        ("postgresql+asyncpg://u:p@localhost:5433/herd_measure_a", False, False),
        ("postgresql+asyncpg://u:p@localhost:5433/m10t23_measure", False, False),
        ("postgresql+asyncpg://u:p@localhost:5433/herd", False, True),
        ("postgresql+asyncpg://u:p@localhost:5433/herd_test", False, True),
        ("postgresql+asyncpg://u:p@localhost:5433/herd", True, False),
        ("postgresql+asyncpg://u:p@measure.example:5433/herd", False, True),  # the name counts
    ],
)
def test_only_a_measurement_database_is_taken_without_asking(
    url: str, own: bool, refused: bool
) -> None:
    environ = {"HERD_MEASURE_DATABASE_URL": url}
    if refused:
        with pytest.raises(SystemExit, match="measure"):
            app_of.database_url(environ, own_database=own)
    else:
        assert app_of.database_url(environ, own_database=own) == url


def test_the_url_comes_from_the_environment_only() -> None:
    with pytest.raises(SystemExit, match="HERD_MEASURE_DATABASE_URL"):
        app_of.database_url({}, own_database=False)
