"""The administration of linked calendars (plan M10 task 13c, `calendar.manage`): an
overview of the organisation's accounts without content, paginated, and the calendar
apps (Google's OAuth client), whose secret never comes back."""

import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import AccountState, CalendarAccount
from tests.factories_calendar_accounts import PASSWORD, Syncing, connect, link, syncing
from tests.factories_dms import People
from tests.factories_oauth import client_body
from tests.support.oauth_stub import OAuthStub

__all__ = ["syncing"]

OVERVIEW = "/api/admin/calendar/accounts"
APPS = "/api/admin/calendar/oauth-clients"


async def test_the_admin_overview_carries_no_content(
    syncing: Syncing, session: AsyncSession
) -> None:
    syncing.fake.calendar("cal-a", "Geheime Planung")
    mine = await connect(syncing.client)
    await link(syncing.client, mine["id"], "cal-a")
    await connect(syncing.admin_client, "https://admin-dav.example.com")
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(mine["id"]))
        .values(state=AccountState.FAILING, failures=5, last_code="calendar_sync.http_503")
    )
    session.add(
        CalendarSyncConflict(
            org_id=syncing.person.org_id,
            user_id=syncing.person.id,
            account_id=uuid.UUID(mine["id"]),
            remote_deleted=False,
            kept={"title": "Gehaltsgespräch"},
        )
    )
    await session.flush()

    refused = await syncing.client.get(OVERVIEW)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    first = await syncing.admin_client.get(OVERVIEW, params={"limit": 1})
    assert first.status_code == 200, first.text
    rest = await syncing.admin_client.get(
        OVERVIEW, params={"limit": 1, "cursor": first.json()["next_cursor"]}
    )
    assert rest.json()["next_cursor"] is None
    items = {i["id"]: i for i in first.json()["items"] + rest.json()["items"]}
    item = items[mine["id"]]
    assert set(item) == {
        "id",
        "user_id",
        "user_name",
        "provider",
        "state",
        "failures",
        "last_code",
        "next_sync_at",
        "links",
        "conflicts",
        "version",
    }
    assert (item["user_id"], item["state"], item["failures"], item["last_code"]) == (
        str(syncing.person.id),
        "failing",
        5,
        "calendar_sync.http_503",
    )
    assert (item["links"], item["conflicts"]) == (1, 1)
    assert item["user_name"] == syncing.person.name  # whose, never the provider's login
    text = first.text + rest.text
    for content in ("Geheime Planung", "Gehaltsgespräch", "dav.example.com", "anna", PASSWORD):
        assert content not in text


async def test_the_google_client_needs_calendar_manage_and_its_secret_is_never_returned(
    people: People, oauth_egress: OAuthStub, public_url: str, secret_key: None
) -> None:
    body = client_body(oauth_egress, name="Google", scopes="calendar", resource=None)
    refused = await people.alice.post(APPS, json=body)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    made = await people.admin.post(APPS, json=body)
    assert made.status_code == 201, made.text
    secret = oauth_egress.state.client_secret
    assert made.json()["has_client_secret"] is True and secret not in made.text
    app_id = made.json()["id"]
    assert made.json()["callback_url"].endswith(f"/api/ai/oauth/{app_id}/callback")
    listed = await people.admin.get(APPS)
    assert [a["id"] for a in listed.json()["items"]] == [app_id] and secret not in listed.text
    one = await people.admin.get(f"{APPS}/{app_id}")
    assert one.status_code == 200 and secret not in one.text
    assert (await people.alice.get(f"{APPS}/{app_id}")).status_code == 403
    mcp = await people.admin.get(f"/api/ai/oauth-clients/{app_id}")
    assert mcp.status_code == 404  # an MCP route never sees a calendar app
    renamed = await people.admin.patch(f"{APPS}/{app_id}", json={"name": "G", "version": 1})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == "G" and secret not in renamed.text
    gone = await people.admin.delete(f"{APPS}/{app_id}", params={"version": 2})
    assert gone.status_code == 204, gone.text
    assert (await people.admin.get(f"{APPS}/{app_id}")).status_code == 404
