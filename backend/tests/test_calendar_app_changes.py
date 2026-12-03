"""Review M10b-C-4: the administration changes a calendar app (a new client secret,
name, client id, scopes) at its version and never sees the secret again; an app still
in use is not removed, and the refusal says by how many accounts."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.oauth.models import OAuthClient
from tests.factories_calendar_accounts import ACCOUNTS, Syncing, syncing

__all__ = ["syncing"]

APPS = "/api/admin/calendar/oauth-clients"


async def _app(syncing: Syncing) -> dict[str, object]:
    made = await syncing.admin_client.post(
        f"{APPS}/google",
        json={"name": "Google", "client_id": "cid-1.apps", "client_secret": {"value": "alt-1"}},
    )
    assert made.status_code == 201, made.text
    body: dict[str, object] = made.json()
    return body


async def test_a_calendar_app_takes_a_new_secret_and_its_other_fields(
    syncing: Syncing, session: AsyncSession
) -> None:
    app = await _app(syncing)
    changed = await syncing.admin_client.patch(
        f"{APPS}/{app['id']}",
        json={
            "version": app["version"],
            "name": "Google Firma",
            "client_id": "cid-2.apps",
            "client_secret": {"value": "neu-2"},
            "scopes": "openid https://www.googleapis.com/auth/calendar.events",
        },
    )
    assert changed.status_code == 200, changed.text
    body = changed.json()
    assert (body["name"], body["client_id"], body["has_client_secret"]) == (
        "Google Firma",
        "cid-2.apps",
        True,
    )
    assert body["version"] == app["version"] + 1  # type: ignore[operator]
    assert "neu-2" not in changed.text and "alt-1" not in changed.text
    stored = await session.scalar(select(OAuthClient).where(OAuthClient.id == app["id"]))
    assert stored is not None and (stored.client_secret_ref or "").startswith("enc:")
    assert "neu-2" not in (stored.client_secret_ref or "")
    stale = await syncing.admin_client.patch(
        f"{APPS}/{app['id']}", json={"version": app["version"], "name": "Wieder"}
    )
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "oauth_client.version_conflict",
    )


async def test_an_app_in_use_is_kept_and_the_refusal_counts_its_accounts(
    syncing: Syncing,
) -> None:
    app = await _app(syncing)
    for _ in range(2):
        r = await syncing.client.post(
            ACCOUNTS, json={"provider": "google", "oauth_client_id": app["id"]}
        )
        assert r.status_code == 201, r.text
    refused = await syncing.admin_client.delete(
        f"{APPS}/{app['id']}", params={"version": app["version"]}
    )
    assert refused.status_code == 409, refused.text
    error = refused.json()["error"]
    assert (error["code"], error["details"]) == ("oauth_client.in_use", {"accounts": 2})
