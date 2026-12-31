"""Every administration route refuses people without the right, and no route is missed:
the table below must list exactly the app's `/api/admin` routes."""

from fastapi.routing import APIRoute, iter_route_contexts
from httpx import AsyncClient
from uuid_utils.compat import uuid7

from app.modules.groups.models import Group
from app.modules.users.models import User
from app.web.public import create_public_app

# The demo's routes answer like an unknown backup (404 `backup.not_found`), never 403:
# `tests/test_demo_load_refusals.py` proves that.
ANSWER_LIKE_A_BACKUP = "/api/admin/demo"
# The operator's settings answer 404 `system.not_found` without `audit.read`
# (`test_system_info.py`, `test_route_hiding.py`).
ANSWER_LIKE_NOTHING = ("/api/admin/system", "/api/admin/assistant")


def _admin_routes() -> set[tuple[str, str]]:
    found = set()
    for context in iter_route_contexts(create_public_app().routes):
        route = context.original_route
        path = context.path
        if path.startswith((ANSWER_LIKE_A_BACKUP, *ANSWER_LIKE_NOTHING)):
            continue
        if isinstance(route, APIRoute) and path.startswith("/api/admin"):
            found |= {(method, context.path) for method in route.methods}
    return found


def _table(user: User, group: Group) -> list[tuple[str, str, str, dict[str, object] | None]]:
    """(method, template, concrete path, valid body)."""
    new_user = {"email": "neu@example.com", "name": "Neu", "password": "a-long-password"}
    users, groups, inspect = "/api/admin/users", "/api/admin/groups", "/api/admin/dm-inspect"
    grant = {"conversation_id": str(uuid7()), "reason": "a reason of some length"}
    member_ref = {"member_type": "user", "member_id": str(user.id)}
    providers = "/api/admin/oidc-providers"
    calendar = "/api/admin/calendar-settings"
    boards = "/api/admin/board-settings"
    integrations = "/api/admin/integration-settings"
    drive_accounts = "/api/admin/drive-accounts"
    mailboxes = "/api/admin/mailboxes"
    sync_accounts = "/api/admin/calendar/accounts"
    calendar_apps = "/api/admin/calendar/oauth-clients"
    drive_apps = "/api/admin/drive/oauth-clients"
    mail_apps = "/api/admin/mail/oauth-clients"
    calendar_app = {
        "name": "X",
        "authorization_endpoint": "https://accounts.example.com/o/auth",
        "token_endpoint": "https://oauth.example.com/token",
        "client_id": "x",
        "scopes": "calendar",
    }
    google_app = {"name": "G", "client_id": "x", "client_secret": {"value": "s"}}
    new_provider = {"kind": "google", "client_id": "c", "client_secret": {"value": "s"}}
    return [
        ("GET", "/api/admin/audit", "/api/admin/audit", None),
        ("GET", users, users, None),
        ("POST", users, users, new_user),
        ("PATCH", f"{users}/{{user_id}}", f"{users}/{user.id}", {"name": "X", "version": 1}),
        ("POST", f"{users}/{{user_id}}/deactivate", f"{users}/{user.id}/deactivate", None),
        ("POST", f"{users}/{{user_id}}/reactivate", f"{users}/{user.id}/reactivate", None),
        ("POST", f"{users}/{{user_id}}/sign-out", f"{users}/{user.id}/sign-out", None),
        ("POST", f"{users}/{{user_id}}/totp/reset", f"{users}/{user.id}/totp/reset", None),
        ("GET", f"{users}/pending/count", f"{users}/pending/count", None),
        ("POST", f"{users}/{{user_id}}/approve", f"{users}/{user.id}/approve", {"version": 1}),
        ("POST", f"{users}/{{user_id}}/reject", f"{users}/{user.id}/reject", {"version": 1}),
        ("GET", f"{users}/{{user_id}}/identities", f"{users}/{user.id}/identities", None),
        (
            "DELETE",
            f"{users}/{{user_id}}/identities/{{identity_id}}",
            f"{users}/{user.id}/identities/{uuid7()}",
            None,
        ),
        ("GET", providers, providers, None),
        ("POST", providers, providers, new_provider),
        ("GET", f"{providers}/{{provider_id}}", f"{providers}/{uuid7()}", None),
        (
            "PATCH",
            f"{providers}/{{provider_id}}",
            f"{providers}/{uuid7()}",
            {"name": "X", "version": 1},
        ),
        (
            "DELETE",
            f"{providers}/{{provider_id}}",
            f"{providers}/{uuid7()}?version=1",
            None,
        ),
        ("POST", f"{providers}/{{provider_id}}/check", f"{providers}/{uuid7()}/check", None),
        ("GET", groups, groups, None),
        ("POST", groups, groups, {"name": "Neu"}),
        ("GET", f"{groups}/{{group_id}}", f"{groups}/{group.id}", None),
        ("PATCH", f"{groups}/{{group_id}}", f"{groups}/{group.id}", {"name": "Y", "version": 1}),
        ("DELETE", f"{groups}/{{group_id}}", f"{groups}/{group.id}", None),
        ("GET", f"{groups}/{{group_id}}/members", f"{groups}/{group.id}/members", None),
        ("POST", f"{groups}/{{group_id}}/members", f"{groups}/{group.id}/members", member_ref),
        (
            "DELETE",
            f"{groups}/{{group_id}}/members/{{member_type}}/{{member_id}}",
            f"{groups}/{group.id}/members/user/{user.id}",
            None,
        ),
        ("GET", calendar, calendar, None),
        ("PUT", calendar, calendar, {"sync_enabled": True, "version": 1}),
        ("GET", boards, boards, None),
        ("PUT", boards, boards, {"enabled": False, "version": 1}),
        ("GET", integrations, integrations, None),
        ("PUT", integrations, integrations, {"mail_enabled": True, "version": 1}),
        ("GET", drive_accounts, drive_accounts, None),
        (
            "POST",
            f"{drive_accounts}/{{account_id}}/disconnect",
            f"{drive_accounts}/{uuid7()}/disconnect",
            None,
        ),
        ("GET", mailboxes, mailboxes, None),
        (
            "POST",
            f"{mailboxes}/{{mailbox_id}}/disconnect",
            f"{mailboxes}/{uuid7()}/disconnect",
            None,
        ),
        ("GET", sync_accounts, sync_accounts, None),
        ("GET", calendar_apps, calendar_apps, None),
        ("POST", calendar_apps, calendar_apps, calendar_app),
        ("POST", f"{calendar_apps}/google", f"{calendar_apps}/google", google_app),
        ("GET", f"{calendar_apps}/{{client_id}}", f"{calendar_apps}/{uuid7()}", None),
        (
            "PATCH",
            f"{calendar_apps}/{{client_id}}",
            f"{calendar_apps}/{uuid7()}",
            {"name": "X", "version": 1},
        ),
        (
            "DELETE",
            f"{calendar_apps}/{{client_id}}",
            f"{calendar_apps}/{uuid7()}?version=1",
            None,
        ),
        ("GET", drive_apps, drive_apps, None),
        ("POST", f"{drive_apps}/google", f"{drive_apps}/google", google_app),
        ("GET", f"{drive_apps}/{{client_id}}", f"{drive_apps}/{uuid7()}", None),
        (
            "PATCH",
            f"{drive_apps}/{{client_id}}",
            f"{drive_apps}/{uuid7()}",
            {"name": "X", "version": 1},
        ),
        ("DELETE", f"{drive_apps}/{{client_id}}", f"{drive_apps}/{uuid7()}?version=1", None),
        ("GET", mail_apps, mail_apps, None),
        ("POST", f"{mail_apps}/google", f"{mail_apps}/google", google_app),
        ("GET", f"{mail_apps}/{{client_id}}", f"{mail_apps}/{uuid7()}", None),
        (
            "PATCH",
            f"{mail_apps}/{{client_id}}",
            f"{mail_apps}/{uuid7()}",
            {"name": "X", "version": 1},
        ),
        ("DELETE", f"{mail_apps}/{{client_id}}", f"{mail_apps}/{uuid7()}?version=1", None),
        ("GET", inspect, f"{inspect}?user_id={user.id}", None),
        ("POST", inspect, inspect, grant),
        (
            "GET",
            f"{inspect}/{{inspection_id}}/messages",
            f"{inspect}/{uuid7()}/messages",
            None,
        ),
    ]


async def test_every_admin_route_is_listed(member: User, group: Group) -> None:
    listed = {(method, template) for method, template, _, _ in _table(member, group)}
    assert listed == _admin_routes()


async def test_every_admin_route_needs_its_right(
    member_client: AsyncClient, guest_client: AsyncClient, member: User, group: Group
) -> None:
    for client in (member_client, guest_client):
        for method, _, path, body in _table(member, group):
            response = await client.request(method, path, json=body)
            assert response.status_code == 403, (method, path, response.text)
            assert response.json()["error"]["code"] == "auth.permission_denied"


async def test_unknown_ids_do_not_reveal_anything_to_the_unprivileged(
    member_client: AsyncClient,
) -> None:
    """The right is checked before the id is looked up: 403, never 404."""
    for path in (f"/api/admin/users/{uuid7()}/deactivate", f"/api/admin/groups/{uuid7()}"):
        method = "POST" if path.endswith("deactivate") else "GET"
        assert (await member_client.request(method, path)).status_code == 403


async def test_patch_bodies_cannot_set_protected_fields(
    owner: AsyncClient, member: User, group: Group, team_space
) -> None:
    """Fields a PATCH does not offer are refused (422), never silently applied."""
    targets = (
        (f"/api/admin/users/{member.id}", member.version, ("is_active", "email", "org_id", "id")),
        (f"/api/admin/groups/{group.id}", group.version, ("org_id", "id")),
        (f"/api/spaces/{team_space.id}", team_space.version, ("kind", "org_id", "owner_user_id")),
    )
    for path, version, fields in targets:
        for field in fields:
            r = await owner.patch(path, json={field: str(uuid7()), "version": version})
            assert r.status_code == 422, (path, field)
    r = await owner.patch(
        f"/api/admin/users/{member.id}",
        json={"password_hash": "x", "version": member.version},
    )
    assert r.status_code == 422
