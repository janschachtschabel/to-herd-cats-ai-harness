"""Review of the setup wizard's backend (plan Einrichtungsassistent, Tasks 1 and 2).

SB-1: decision 10 wants `org_name` 1–120 and the name 1–120. The schema counts the
characters as sent, the service strips them afterwards: names of blanks only pass and
the installation is founded with an organisation named "" and an owner named "". No
route renames an organisation, and replacing the installation from a backup is
confirmed by typing that name (the administration wants at least one character, the
command line refuses an empty `--confirm`): such an installation can never be replaced
from an archive, and the wizard is closed for good."""

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.modules.orgs.models import Organization
from app.modules.users.models import User
from tests.factories_setup import Fresh, setup_body

CSRF = {"X-Requested-With": "herd"}


@pytest.mark.parametrize("field", ["org_name", "name"])
@pytest.mark.parametrize("blank", ["   ", "\t", "\u00a0\u2003"])
async def test_a_name_of_blanks_only_founds_nothing(
    fresh: Fresh, client: AsyncClient, field: str, blank: str
) -> None:
    body = setup_body(fresh.code, **{field: blank})
    response = await client.post("/api/setup", json=body, headers=CSRF)
    assert response.status_code == 422, response.text
    for model in (Organization, User):
        made = await fresh.session.scalar(select(func.count()).select_from(model))
        assert made == 0, model.__name__
    assert (await client.get("/api/setup/status")).json() == {"open": True}
