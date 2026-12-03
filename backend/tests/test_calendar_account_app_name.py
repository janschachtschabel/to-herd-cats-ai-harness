"""Which calendar app a Google account connects through (review R17-10): `app_name` on
every account answer, so two Google accounts can be told apart; null for CalDAV, never
an app of another organisation's or anything of its endpoints or secret."""

from tests.factories_calendar_accounts import ACCOUNTS, Syncing, connect, syncing

__all__ = ["syncing"]

GOOGLE = "/api/admin/calendar/oauth-clients/google"


async def _app(syncing: Syncing, name: str, client_id: str) -> str:
    r = await syncing.admin_client.post(
        GOOGLE,
        json={"name": name, "client_id": client_id, "client_secret": {"value": "geheim-123"}},
    )
    assert r.status_code == 201, r.text
    made: str = r.json()["id"]
    return made


async def test_each_account_names_its_app(syncing: Syncing) -> None:
    first = await _app(syncing, "Google", "cid-1.apps")
    second = await _app(syncing, "Google Team", "cid-2.apps")
    made = []
    for app_id in (first, second):
        r = await syncing.client.post(
            ACCOUNTS, json={"provider": "google", "oauth_client_id": app_id}
        )
        assert r.status_code == 201, r.text
        made.append(r.json())
    assert [m["app_name"] for m in made] == ["Google", "Google Team"]
    caldav = await connect(syncing.client)
    assert caldav["app_name"] is None

    listed = await syncing.client.get(ACCOUNTS)
    assert listed.status_code == 200, listed.text
    names = {a["id"]: a["app_name"] for a in listed.json()["items"]}
    assert names == {
        made[0]["id"]: "Google",
        made[1]["id"]: "Google Team",
        caldav["id"]: None,
    }
    one = await syncing.client.get(f"{ACCOUNTS}/{made[1]['id']}")
    assert one.json()["app_name"] == "Google Team"
    synced = await syncing.client.post(f"{ACCOUNTS}/{caldav['id']}/sync")
    assert synced.status_code == 202, synced.text
    assert synced.json()["app_name"] is None
    for hidden in ("cid-1.apps", "geheim-123", "accounts.google.com"):
        assert hidden not in listed.text
