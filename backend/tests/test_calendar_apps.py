"""The calendar apps a person may connect through (plan M10 task 17): with
`calendar.sync`, the organisation's calendar apps by id and name only, paginated, never
an MCP app, an endpoint, a client id or a secret."""

from tests.factories_calendar_accounts import Syncing, syncing
from tests.factories_purposes import sync_on

__all__ = ["syncing"]

APPS = "/api/calendar/apps"
GOOGLE = "/api/admin/calendar/oauth-clients/google"


def _google(name: str, client_id: str) -> dict[str, object]:
    return {"name": name, "client_id": client_id, "client_secret": {"value": "geheim-123"}}


async def test_people_who_sync_see_the_calendar_apps_by_name_only(syncing: Syncing) -> None:
    first = await syncing.admin_client.post(GOOGLE, json=_google("Google", "cid-1.apps"))
    second = await syncing.admin_client.post(GOOGLE, json=_google("Google Team", "cid-2.apps"))
    assert first.status_code == second.status_code == 201, first.text + second.text
    mcp = await syncing.admin_client.post(
        "/api/ai/oauth-clients",
        json={
            "name": "Nicht Kalender",
            "authorization_endpoint": "https://idp.example.com/authorize",
            "token_endpoint": "https://idp.example.com/token",
            "client_id": "mcp-client",
        },
    )
    assert mcp.status_code == 201, mcp.text

    one = await syncing.client.get(APPS, params={"limit": 1})
    assert one.status_code == 200, one.text
    rest = await syncing.client.get(APPS, params={"limit": 1, "cursor": one.json()["next_cursor"]})
    assert rest.json()["next_cursor"] is None
    items = one.json()["items"] + rest.json()["items"]
    assert items == [
        {"id": first.json()["id"], "name": "Google"},
        {"id": second.json()["id"], "name": "Google Team"},
    ]
    text = one.text + rest.text
    for hidden in ("cid-1.apps", "geheim-123", "accounts.google.com", "Nicht Kalender"):
        assert hidden not in text


async def test_without_calendar_sync_the_apps_are_refused(syncing: Syncing) -> None:
    await sync_on(syncing.admin_client, enabled=False)
    refused = await syncing.client.get(APPS)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
