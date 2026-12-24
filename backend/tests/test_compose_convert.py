"""The role `convert` in Compose (review M5 task 8, RA8-5, RA8-9, RA8-10), judged on what
`docker compose config` makes of the files together: a network without a way out, the
attachments where the app keeps them, and no more of the database than it needs."""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

COMPOSE = Path(__file__).resolve().parents[2] / "deploy" / "compose"
CONVERT = "compose.convert.yml"
S3 = ("compose.s3.yml", CONVERT, "compose.convert.s3.yml")
ROLES = ("compose.roles.yml", CONVERT, "compose.convert.roles.yml")
SETS = {
    "convert": (CONVERT,),
    "nodes": ("compose.nodes.yml", CONVERT),
    "s3": S3,
    "roles": ROLES,
    "both": (S3[0], *ROLES, S3[2]),
}
SECRETS = (
    *("POSTGRES_PASSWORD", "HERD_BOOTSTRAP_ADMIN_PASSWORD", "HERD_INTERNAL_TOKEN"),
    *("HERD_S3_ACCESS_KEY_ID", "HERD_S3_SECRET_ACCESS_KEY", "HERD_APP_DB_PASSWORD"),
)

pytestmark = pytest.mark.skipif(
    shutil.which("docker") is None
    or subprocess.run(["docker", "compose", "version"], capture_output=True).returncode != 0,
    reason="no docker compose",
)


def _together(*names: str) -> dict[str, Any]:
    files = [part for name in ("compose.yml", *names) for part in ("-f", str(COMPOSE / name))]
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/")}
    ran = subprocess.run(
        ["docker", "compose", "--env-file", "/dev/null", *files, "config", "--format", "json"],
        env=env | {name: name.lower() for name in SECRETS},
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
    document: dict[str, Any] = json.loads(ran.stdout)
    return document


def _targets(service: dict[str, Any]) -> set[str]:
    return {mount["target"] for mount in service["volumes"]}


@pytest.mark.parametrize("names", SETS.values(), ids=SETS)
def test_convert_reaches_its_own_network_alone(names: tuple[str, ...]) -> None:
    document = _together(*names)
    services = document["services"]
    assert set(services["convert"]["networks"]) == {"convert"}
    assert document["networks"]["convert"]["internal"] is True
    inside = {name for name, s in services.items() if "convert" in (s.get("networks") or {})}
    store = {"s3"} if "compose.s3.yml" in names else set()
    assert inside == {"convert", "db"} | store
    for name in inside - {"convert"}:  # the rest of the installation still reaches them
        assert "default" in services[name]["networks"]
    # what fetches the models needs the internet, and holds no secret and no file
    fetch = services["fetch-docling-models"]
    assert set(fetch["networks"]) == {"default"} and _targets(fetch) == {"/models"}


def test_convert_reads_the_attachments_where_the_app_keeps_them() -> None:
    for names, kept in ((SETS["convert"], "local"), (S3, "s3"), (SETS["both"], "s3")):
        services = _together(*names)["services"]
        app, convert = (services[name]["environment"] for name in ("app", "convert"))
        assert app["HERD_STORAGE"] == convert["HERD_STORAGE"] == kept
        for name in (name for name in app if name.startswith("HERD_S3_")):
            assert convert[name] == app[name], name
        if kept == "s3":
            bucket = services["convert"]["depends_on"]["s3-bucket"]
            assert bucket["condition"] == "service_completed_successfully"


def test_with_separate_roles_convert_has_data_rights_only() -> None:
    for names in (ROLES, SETS["both"]):
        services = _together(*names)["services"]
        convert, app = services["convert"], services["app"]
        for name in ("HERD_DATABASE_URL", "HERD_DATABASE_PASSWORD"):
            assert convert["environment"][name] == app["environment"][name]
        assert "herd_app@" in convert["environment"]["HERD_DATABASE_URL"]
        assert convert["environment"]["HERD_DATABASE_PASSWORD_FILE"] == ""
        assert not [name for name in convert["environment"] if "MIGRATE" in name]
        assert _targets(convert) == {"/data", "/models"}  # no /secrets: the owner's password
        assert convert["depends_on"]["db-roles"]["condition"] == "service_completed_successfully"


@pytest.mark.parametrize("names", SETS.values(), ids=SETS)
def test_convert_writes_nothing_it_mounts(names: tuple[str, ...]) -> None:
    convert = _together(*names)["services"]["convert"]
    assert all(mount["read_only"] for mount in convert["volumes"]) and convert["read_only"]
