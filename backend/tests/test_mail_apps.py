"""The mail apps (plan M11 task 10, as Drive's `test_drive_apps.py`): the
administration makes a Gmail app from the template (name, client id, secret; Google's
endpoints and issuer, the scopes `gmail.readonly` and `gmail.send`), lists, changes and
deletes it with `mail.manage`, never seeing the secret again; a person with
`mail.connect` lists the apps by id and name only and connects a Gmail mailbox
through one."""

from urllib.parse import parse_qsl, urlsplit

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.mail.gmail.preset import SCOPES
from tests.factories_connectors import secret_key
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_oauth import public_url

__all__ = ["public_url", "secret_key"]

ADMIN_APPS = "/api/admin/mail/oauth-clients"
GOOGLE = f"{ADMIN_APPS}/google"
APPS = "/api/mail/apps"


def _google(name: str, client_id: str) -> dict[str, object]:
    return {"name": name, "client_id": client_id, "client_secret": {"value": "GOCSPX-geheim"}}


async def test_an_admin_makes_a_gmail_app_from_the_template(
    people: People, session: AsyncSession, public_url: str, secret_key: None
) -> None:
    made = await people.admin.post(GOOGLE, json=_google("Gmail", "cid.apps"))
    assert made.status_code == 201, made.text
    app = made.json()
    assert (app["authorization_endpoint"], app["token_endpoint"], app["issuer"]) == (
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://oauth2.googleapis.com/token",
        "https://accounts.google.com",
    )
    assert (
        app["scopes"]
        == SCOPES
        == (
            "https://www.googleapis.com/auth/gmail.readonly "
            "https://www.googleapis.com/auth/gmail.send"
        )
    )
    assert "GOCSPX" not in made.text and "client_secret" not in app
    assert app["callback_url"].endswith(f"/api/ai/oauth/{app['id']}/callback")
    audited = await session.scalars(
        select(AuditLog.action).where(AuditLog.target_id == app["id"]).order_by(AuditLog.id)
    )
    assert list(audited) == ["oauth_client.created"]

    await switch_on(people.admin, drive=False)
    started = await people.alice.post(
        "/api/mailboxes", json={"kind": "gmail", "oauth_client_id": app["id"]}
    )
    assert started.status_code == 201, started.text
    parts = urlsplit(started.json()["authorization_url"])
    query = dict(parse_qsl(parts.query))
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == app["authorization_endpoint"]
    assert (query["access_type"], query["prompt"], query["scope"]) == ("offline", "consent", SCOPES)


async def test_the_admin_lists_changes_and_deletes_a_mail_app(
    people: People, secret_key: None
) -> None:
    app = (await people.admin.post(GOOGLE, json=_google("Gmail", "cid.apps"))).json()
    listed = await people.admin.get(ADMIN_APPS)
    assert [a["id"] for a in listed.json()["items"]] == [app["id"]]
    assert "GOCSPX" not in listed.text
    assert (await people.admin.get(f"{ADMIN_APPS}/{app['id']}")).json()["name"] == "Gmail"
    url = f"{ADMIN_APPS}/{app['id']}"
    changed = await people.admin.patch(url, json={"name": "Gmail Team", "version": app["version"]})
    assert changed.status_code == 200 and changed.json()["name"] == "Gmail Team", changed.text
    stale = await people.admin.patch(url, json={"name": "Alt", "version": app["version"]})
    assert stale.status_code == 409, stale.text
    gone = await people.admin.delete(url, params={"version": changed.json()["version"]})
    assert gone.status_code == 204, gone.text
    assert (await people.admin.get(ADMIN_APPS)).json()["items"] == []
    # Neither a Drive app's nor a calendar app's route reaches a mail app, nor the reverse.
    other = await people.admin.post(GOOGLE, json=_google("Gmail", "cid2.apps"))
    drive = await people.admin.post(
        "/api/admin/drive/oauth-clients/google", json=_google("Drive", "cid3.apps")
    )
    for path in (
        f"/api/admin/drive/oauth-clients/{other.json()['id']}",
        f"/api/admin/calendar/oauth-clients/{other.json()['id']}",
        f"{ADMIN_APPS}/{drive.json()['id']}",
    ):
        assert (await people.admin.get(path)).status_code == 404, path


async def test_without_mail_manage_the_apps_are_refused(people: People) -> None:
    for r in (
        await people.alice.get(ADMIN_APPS),
        await people.alice.post(GOOGLE, json=_google("Mein Gmail", "cid.apps")),
    ):
        assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")


async def test_people_who_connect_see_the_mail_apps_by_name_only(
    people: People, secret_key: None
) -> None:
    first = await people.admin.post(GOOGLE, json=_google("Gmail", "cid-1.apps"))
    second = await people.admin.post(GOOGLE, json=_google("Gmail Team", "cid-2.apps"))
    drive = await people.admin.post(
        "/api/admin/drive/oauth-clients/google", json=_google("Ablage", "cid-3.apps")
    )
    assert first.status_code == second.status_code == drive.status_code == 201
    refused = await people.alice.get(APPS)  # mail is switched off
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    await switch_on(people.admin, drive=False)
    one = await people.alice.get(APPS, params={"limit": 1})
    assert one.status_code == 200, one.text
    rest = await people.alice.get(APPS, params={"limit": 1, "cursor": one.json()["next_cursor"]})
    assert rest.json()["next_cursor"] is None
    assert one.json()["items"] + rest.json()["items"] == [
        {"id": first.json()["id"], "name": "Gmail"},
        {"id": second.json()["id"], "name": "Gmail Team"},
    ]
    for hidden in ("cid-1.apps", "GOCSPX", "accounts.google.com", "Ablage"):
        assert hidden not in one.text + rest.text
    guest = await people.gast.get(APPS)
    assert guest.status_code == 403
