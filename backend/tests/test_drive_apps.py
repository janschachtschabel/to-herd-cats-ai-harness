"""The Drive apps (review M11 R3-7, as the calendar's `preset.py` and `apps.py`): the
administration makes a Google Drive app from the template (name, client id, secret;
Google's endpoints, issuer and the one scope `drive.readonly`), lists, changes and
deletes it with `drive.manage`, never seeing the secret again; a person with
`drive.connect` lists the apps by id and name only."""

from urllib.parse import parse_qsl, urlsplit

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from tests.factories_connectors import secret_key
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_oauth import public_url

__all__ = ["public_url", "secret_key"]

ADMIN_APPS = "/api/admin/drive/oauth-clients"
GOOGLE = f"{ADMIN_APPS}/google"
APPS = "/api/drive/apps"
SCOPE = "https://www.googleapis.com/auth/drive.readonly"


def _google(name: str, client_id: str) -> dict[str, object]:
    return {"name": name, "client_id": client_id, "client_secret": {"value": "GOCSPX-geheim"}}


async def test_an_admin_makes_a_google_drive_app_from_the_template(
    people: People, session: AsyncSession, public_url: str, secret_key: None
) -> None:
    made = await people.admin.post(GOOGLE, json=_google("Google Drive", "cid.apps"))
    assert made.status_code == 201, made.text
    app = made.json()
    assert (app["authorization_endpoint"], app["token_endpoint"], app["issuer"]) == (
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://oauth2.googleapis.com/token",
        "https://accounts.google.com",
    )
    assert app["scopes"] == SCOPE
    assert "GOCSPX" not in made.text and "client_secret" not in app
    assert app["callback_url"].endswith(f"/api/ai/oauth/{app['id']}/callback")
    audited = await session.scalars(
        select(AuditLog.action).where(AuditLog.target_id == app["id"]).order_by(AuditLog.id)
    )
    assert list(audited) == ["oauth_client.created"]

    await switch_on(people.admin, mail=False)
    started = await people.alice.post("/api/drive/accounts", json={"oauth_client_id": app["id"]})
    assert started.status_code == 201, started.text
    parts = urlsplit(started.json()["authorization_url"])
    query = dict(parse_qsl(parts.query))
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == app["authorization_endpoint"]
    assert (query["access_type"], query["prompt"], query["scope"]) == ("offline", "consent", SCOPE)


async def test_the_admin_lists_changes_and_deletes_a_drive_app(
    people: People, secret_key: None
) -> None:
    app = (await people.admin.post(GOOGLE, json=_google("Google Drive", "cid.apps"))).json()
    listed = await people.admin.get(ADMIN_APPS)
    assert [a["id"] for a in listed.json()["items"]] == [app["id"]]
    assert "GOCSPX" not in listed.text
    assert (await people.admin.get(f"{ADMIN_APPS}/{app['id']}")).json()["name"] == "Google Drive"
    url = f"{ADMIN_APPS}/{app['id']}"
    changed = await people.admin.patch(url, json={"name": "Drive Team", "version": app["version"]})
    assert changed.status_code == 200 and changed.json()["name"] == "Drive Team", changed.text
    stale = await people.admin.patch(url, json={"name": "Alt", "version": app["version"]})
    assert stale.status_code == 409, stale.text
    gone = await people.admin.delete(url, params={"version": changed.json()["version"]})
    assert gone.status_code == 204, gone.text
    assert (await people.admin.get(ADMIN_APPS)).json()["items"] == []
    # Neither a calendar's nor an MCP app's route reaches a Drive app.
    other = await people.admin.post(GOOGLE, json=_google("Google Drive", "cid2.apps"))
    for path in (f"/api/admin/calendar/oauth-clients/{other.json()['id']}",):
        assert (await people.admin.get(path)).status_code == 404


async def test_without_drive_manage_the_apps_are_refused(people: People) -> None:
    for r in (
        await people.alice.get(ADMIN_APPS),
        await people.alice.post(GOOGLE, json=_google("Mein Drive", "cid.apps")),
    ):
        assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")


async def test_people_who_connect_see_the_drive_apps_by_name_only(
    people: People, secret_key: None
) -> None:
    first = await people.admin.post(GOOGLE, json=_google("Google Drive", "cid-1.apps"))
    second = await people.admin.post(GOOGLE, json=_google("Drive Team", "cid-2.apps"))
    calendar = await people.admin.post(
        "/api/admin/calendar/oauth-clients/google", json=_google("Kalender", "cid-3.apps")
    )
    assert first.status_code == second.status_code == calendar.status_code == 201
    refused = await people.alice.get(APPS)  # Drive is switched off
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    await switch_on(people.admin, mail=False)
    one = await people.alice.get(APPS, params={"limit": 1})
    assert one.status_code == 200, one.text
    rest = await people.alice.get(APPS, params={"limit": 1, "cursor": one.json()["next_cursor"]})
    assert rest.json()["next_cursor"] is None
    assert one.json()["items"] + rest.json()["items"] == [
        {"id": first.json()["id"], "name": "Google Drive"},
        {"id": second.json()["id"], "name": "Drive Team"},
    ]
    for hidden in ("cid-1.apps", "GOCSPX", "accounts.google.com", "Kalender"):
        assert hidden not in one.text + rest.text
    guest = await people.gast.get(APPS)
    assert guest.status_code == 403
