"""`GET /api/admin/system` (plan Schlusspaket Task 8, decision 15, invariant S6): what
the operator configured, read only, from a fixed list; secrets only as set or unset."""

import json
from typing import Any, cast

from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import SecretStr

from app.core.config import Settings, get_settings
from app.modules.system_info.listing import EXEMPT, GROUPS, SHOWN, Show, env_name
from app.modules.system_info.service import system_info
from app.version import app_version

# Every part of a name that may hold a secret or a credential (invariant S6).
SECRET_PARTS = ("key", "secret", "password", "token", "_file", "url")
SECRETS = {
    "secret_key": "k" * 40 + "-the-secret-key",
    "secret_key_previous": "p" * 40 + "-the-previous-key",
    "internal_token": "t" * 40 + "-the-internal-token",
    "internal_token_previous": "q" * 40 + "-the-old-token",
    "s3_secret_access_key": "s3-secret-access-value",
    "s3_access_key_id": "s3-access-key-id-value",
    "backup_offsite_password": "offsite-password-value",
    "backup_offsite_repository": "s3:https://user:repo-pass@store.example/bucket",
    "ai_egress_proxy": "http://proxy-user:proxy-pass@proxy.example:3128",
    "migrate_database_url": "postgresql://owner:migrate-pass@db/herd",
    "migrate_database_password": "migrate-password-value",
    "database_password": "database-password-value",
    "clamav_address": "clamd.internal.example:3310",
    "bootstrap_admin_password": "bootstrap-password-value",
}


def _app(client: AsyncClient) -> FastAPI:
    return cast(FastAPI, cast(Any, client._transport).app)


def test_every_settings_field_is_listed_or_exempt() -> None:
    names = {env_name(field) for field in Settings.model_fields}
    listed = set(SHOWN)
    exempt = set(EXEMPT)
    assert not listed & exempt, listed & exempt
    assert names - listed - exempt == set(), "neither shown nor exempt"
    assert (listed | exempt) - names == set(), "names no setting has"
    assert all(reason.strip() for reason in EXEMPT.values())
    grouped = [name for _, names_of in GROUPS for name in names_of]
    assert sorted(grouped) == sorted(listed), "every shown name in exactly one group"


def test_no_secret_is_ever_a_value() -> None:
    for name, show in SHOWN.items():
        if any(part in name.lower() for part in SECRET_PARTS):
            assert show in (Show.SET_ONLY, Show.ORIGIN), name
    values: dict[str, Any] = {key: SecretStr(v) for key, v in SECRETS.items()}
    plain_fields = ("backup_offsite_repository", "migrate_database_url", "clamav_address")
    for plain in (*plain_fields, "s3_access_key_id"):
        values[plain] = SECRETS[plain]
    values["database_runtime_role"] = "herd_app"
    values["public_url"] = "https://someone:url-pass@wiki.example"
    values["s3_endpoint"] = "https://s3user:endpoint-pass@s3.example:9000/path"
    settings = Settings(**values)
    text = system_info(settings).model_dump_json()
    for secret in [*SECRETS.values(), "url-pass", "someone", "endpoint-pass", "s3user"]:
        assert secret not in text, secret
    shown = {s.name: s for g in system_info(settings).groups for s in g.settings}
    assert shown["HERD_SECRET_KEY"].shown == "set"
    assert shown["HERD_SECRET_KEY"].value is None
    assert shown["HERD_PUBLIC_URL"].value == "https://wiki.example"
    assert shown["HERD_S3_ENDPOINT"].value == "https://s3.example:9000"


async def test_only_admins_see_it(
    owner: AsyncClient, member_client: AsyncClient, guest_client: AsyncClient
) -> None:
    for client in (member_client, guest_client):
        response = await client.get("/api/admin/system")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "system.not_found"
    assert (await owner.get("/api/admin/system")).status_code == 200


async def test_the_answer_names_the_variable_and_whether_it_is_the_default(
    owner: AsyncClient,
) -> None:
    settings = Settings(mail_poll_minutes=7, secret_key=SecretStr("x" * 40))
    _app(owner).dependency_overrides[get_settings] = lambda: settings
    try:
        body = (await owner.get("/api/admin/system")).json()
    finally:
        _app(owner).dependency_overrides.pop(get_settings)
    assert body["version"] == app_version()
    assert [g["key"] for g in body["groups"]] == [key for key, _ in GROUPS]
    shown = {s["name"]: s for g in body["groups"] for s in g["settings"]}
    assert shown["HERD_MAIL_POLL_MINUTES"] == {
        "name": "HERD_MAIL_POLL_MINUTES",
        "value": 7,
        "shown": "value",
        "default": False,
        "reader": "worker",
    }
    assert shown["HERD_CALENDAR_SYNC_MINUTES"]["default"] is True
    assert shown["HERD_SECRET_KEY"] == {
        "name": "HERD_SECRET_KEY",
        "value": None,
        "shown": "set",
        "default": False,
        "reader": "api",
    }
    assert shown["HERD_CLAMAV_ADDRESS"]["shown"] == "unset"
    assert shown["HERD_CLAMAV_ADDRESS"]["default"] is True
    assert "x" * 40 not in json.dumps(body)
