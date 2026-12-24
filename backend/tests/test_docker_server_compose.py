"""The root docker-compose.yml keeps to Jan's Hostinger rules (plan M9 task 19,
/docs/DOCKER-SERVER.md): a first deploy without any variable, no external network, no
ports but those of the optional profile services, no build or bind mounts, plain YAML for web editors, prefixed Traefik names,
secrets only through files. Static: no Docker needed (CI also runs the stack)."""

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from app.stack.init import DB_PASSWORD, GENERATED, PASSWORD_FILE

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.yml"
ENV_EXAMPLE = ROOT / ".env.example"


# Every redeploy takes the newest release (Jan, 18 Dec 2026): `latest` by default, which
# release.yml publishes besides X.Y.Z and X.Y; HERD_IMAGE_TAG pins another.
IMAGE = "ghcr.io/janschachtschabel/to-herd-cats-ai:${HERD_IMAGE_TAG:-latest}"
# Caddy for the optional profiles, pinned like the database.
CADDY = "caddy:2@sha256:"
# The optional services and their profile (COMPOSE_PROFILES in .env names them).
PROFILED = {"caddy": ["caddy"], "port": ["port"]}
# Read by Compose itself from .env, never interpolated in the YAML.
COMPOSE_OWN = {"COMPOSE_PROFILES"}
PREFIX = "herd-"
# Services that run once per deploy and end with exit 0.
ONE_SHOT = {"init", "db-owner"}
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)([^}]*)\}")


@pytest.fixture(scope="module")
def text() -> str:
    return COMPOSE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def stack(text: str) -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load(text)
    return loaded


@pytest.fixture(scope="module")
def services(stack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = stack["services"]
    return found


def test_plain_yaml_for_web_editors(text: str) -> None:
    assert "\t" not in text
    for event in yaml.parse(text):
        assert not isinstance(event, yaml.AliasEvent), "no aliases"
        assert getattr(event, "anchor", None) is None, "no anchors"
    assert "<<:" not in text, "no merge keys"
    assert not re.search(r"\$\{[^}]*\$\{", text), "no nested variables"
    assert "$$" not in text, "no shell scripts in the YAML"


def test_every_variable_has_a_default_and_none_is_required(text: str) -> None:
    for match in re.finditer(r"\$\{?[A-Za-z_]", text):
        assert text[match.start() + 1] == "{", "variables are written ${NAME:-default}"
    for name, rest in _VARIABLE.findall(text):
        assert rest.startswith(":-"), f"${{{name}{rest}}} needs a :- default"


def test_every_variable_is_explained_and_empty_in_env_example(text: str) -> None:
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    assigned = {
        line.split("=", 1)[0]: (index, line.split("=", 1)[1])
        for index, line in enumerate(lines)
        if line and not line.startswith("#")
    }
    for name, (index, value) in assigned.items():
        assert value == "", f"{name} must be empty in .env.example"
        before = lines[index - 1]
        assert before.startswith("#") or lines[index - 1].split("=", 1)[0] in assigned, name
    used = {name for name, _ in _VARIABLE.findall(text)}
    assert used | COMPOSE_OWN == set(assigned)


def test_no_build_no_ports_and_one_image(services: dict[str, dict[str, Any]]) -> None:
    for name, service in services.items():
        assert "build" not in service, name
        if "profiles" not in service:
            assert "ports" not in service, (
                f"{name}: Traefik serves 80 and 443, nothing is published"
            )
        if name == "db":
            assert "@sha256:" in service["image"]
        elif name in PROFILED:
            assert service["image"].startswith(CADDY), name
        else:
            assert service["image"] == IMAGE, name


def test_only_the_profile_services_publish_ports_and_only_when_asked(
    services: dict[str, dict[str, Any]],
) -> None:
    """A first deploy (no .env, so no COMPOSE_PROFILES) starts no service with a port:
    Hostinger's Traefik holds 80 and 443."""
    profiled = {name: s["profiles"] for name, s in services.items() if "profiles" in s}
    assert profiled == PROFILED
    for name in PROFILED:
        service = services[name]
        assert service["depends_on"]["app"] == {"condition": "service_healthy"}, name
        assert service["cap_drop"] == ["ALL"], name
        assert "no-new-privileges:true" in service["security_opt"], name
        assert service["read_only"] is True, name
        command = service["command"]
        assert command[:2] == ["caddy", "reverse-proxy"], name
        assert command[command.index("--to") + 1] == "app:8080", name


def test_caddy_serves_the_domain_with_https_on_ports_of_choice(
    stack: dict[str, Any], services: dict[str, dict[str, Any]]
) -> None:
    caddy = services["caddy"]
    assert caddy["command"][caddy["command"].index("--from") + 1] == "${DOMAIN:-localhost}"
    assert caddy["ports"] == ["${HTTP_PORT:-80}:80", "${HTTPS_PORT:-443}:443"]
    assert caddy["cap_add"] == ["NET_BIND_SERVICE"], "ports below 1024 without other rights"
    certificates = {m.split(":", 1)[0] for m in caddy["volumes"]}
    assert certificates == {"caddy-data", "caddy-config"} <= set(stack["volumes"])


def test_port_publishes_the_app_as_http_on_localhost_by_default(
    services: dict[str, dict[str, Any]],
) -> None:
    port = services["port"]
    assert port["command"][port["command"].index("--from") + 1] == ":8080"
    assert port["ports"] == ["${APP_BIND:-127.0.0.1}:${APP_PORT:-8080}:8080"]
    # 8080 needs no capability, but the image's /usr/bin/caddy carries
    # cap_net_bind_service=+ep: without it in the bounding set the kernel refuses to run
    # the binary at all (audit 5, AU5-1). Nothing beyond it.
    assert port["cap_add"] == ["NET_BIND_SERVICE"]


def test_port_keeps_the_visitors_address_and_scheme(services: dict[str, dict[str, Any]]) -> None:
    """Caddy alone would replace X-Forwarded-For by the address it was reached from (the
    proxy in front, often Docker's gateway), so every visitor would share one address
    and its sign-in limit (review: port profile). Checked against Caddy 2.11.9: a
    header set here replaces Caddy's own."""
    command = services["port"]["command"]
    ups = [command[i + 1] for i, part in enumerate(command) if part == "--header-up"]
    assert ups == [
        "X-Forwarded-For: {http.request.header.X-Forwarded-For}, {http.request.remote.host}",
        "X-Forwarded-Proto: {http.request.header.X-Forwarded-Proto}",
    ]


def test_only_named_volumes(stack: dict[str, Any], services: dict[str, dict[str, Any]]) -> None:
    named = set(stack["volumes"])
    for name, service in services.items():
        for mount in service.get("volumes", []):
            source = mount.split(":", 1)[0] if isinstance(mount, str) else mount["source"]
            assert source in named, f"{name}: {source} is a bind mount"


def test_the_network_is_named_and_never_external(stack: dict[str, Any]) -> None:
    networks = stack["networks"]
    assert networks["default"] == {"name": "${TRAEFIK_NETWORK:-herd-web}"}
    for name, network in networks.items():
        assert not (network or {}).get("external"), name


def test_everything_waits_for_init(services: dict[str, dict[str, Any]]) -> None:
    for name, service in services.items():
        if name == "init":
            assert service["restart"] == "no"
            continue
        assert service["restart"] == ("no" if name in ONE_SHOT else "unless-stopped"), name
        assert service["depends_on"]["init"] == {
            "condition": "service_completed_successfully",
            "restart": True,
        }, name


def test_traefik_names_are_the_projects_own(services: dict[str, dict[str, Any]]) -> None:
    labels = [label for s in services.values() for label in s.get("labels", [])]
    assert "traefik.enable=true" in labels
    assert "traefik.docker.network=${TRAEFIK_NETWORK:-herd-web}" in labels
    named = 0
    for label in labels:
        parts = label.split("=", 1)[0].split(".")
        if parts[0] == "traefik" and len(parts) > 3 and parts[1] in ("http", "tcp"):
            assert parts[3].startswith(PREFIX), label
            named += 1
    assert named >= 4
    assert "traefik.http.routers.herd-app.rule=Host(`${DOMAIN:-}`)" in labels


def test_secrets_reach_the_app_only_as_files(services: dict[str, dict[str, Any]]) -> None:
    """Every secret is a file init writes; no env value of a running service holds one."""
    written = {f"/db-secret/{DB_PASSWORD}", f"/secrets/{PASSWORD_FILE}"}
    written |= {f"/secrets/{name}" for name in GENERATED}
    for name in ("app", "backup"):
        for key, value in services[name]["environment"].items():
            if re.search("PASSWORD|SECRET|TOKEN|KEY_", key) and "KEEP" not in key:
                assert key.endswith("_FILE"), f"{name}: {key}"
                assert value in written, f"{name}: {key}"
    assert services["db"]["environment"]["POSTGRES_PASSWORD_FILE"].endswith(f"/{DB_PASSWORD}")
    assert services["app"]["environment"]["HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE"] in written


def test_every_deploy_pulls_the_app_image(services: dict[str, dict[str, Any]]) -> None:
    """Compose's default (`missing`) would keep an old :1.0 on a redeploy (review R8)."""
    for name, service in services.items():
        if service["image"] == IMAGE:
            assert service.get("pull_policy") == "always", name


def test_no_long_running_service_of_the_image_disables_its_check(
    services: dict[str, dict[str, Any]],
) -> None:
    """The image has a HEALTHCHECK; `disable: true` fails `up --wait` ("no healthcheck
    configured"). Only the services that end (init, db-owner) may disable it."""
    for name, service in services.items():
        if service["image"] == IMAGE and name not in ONE_SHOT:
            check = service.get("healthcheck", {})
            assert not check.get("disable"), name
    backup = services["backup"]["healthcheck"]["test"]
    assert "HERD_BACKUP_DIR" in " ".join(backup) and "os.W_OK" in " ".join(backup)


def test_the_app_never_connects_as_the_superuser(services: dict[str, dict[str, Any]]) -> None:
    """Review M9b final, F2-1: an archive's dump runs as the app's role, and a superuser
    may run programs on the database host. db-owner makes herd_owner (owner of the
    database, no superuser) as the superuser before app and backup on every deploy;
    they connect as herd_owner and never see the superuser's password."""
    superuser = services["db"]["environment"]["POSTGRES_USER"]
    owner = services["db-owner"]
    assert owner["command"][0] == "db-owner"
    assert owner["depends_on"]["db"] == {"condition": "service_healthy"}
    assert f"/db-secret/{DB_PASSWORD}" in owner["command"]
    assert "/secrets/db_owner_password" in owner["command"]
    for name in ("app", "backup"):
        service = services[name]
        url = service["environment"]["HERD_DATABASE_URL"]
        assert url.startswith("postgresql+asyncpg://herd_owner@"), name
        assert superuser != "herd_owner"
        assert service["environment"]["HERD_DATABASE_PASSWORD_FILE"] == (
            "/secrets/db_owner_password"
        ), name
        mounts = [m.split(":", 1)[0] for m in service["volumes"]]
        assert "db-secret" not in mounts, f"{name} sees the superuser's password"
        assert service["depends_on"]["db-owner"] == {
            "condition": "service_completed_successfully"
        }, name


# Jan's rules (vorgaben/hostinger-docker.md), the ones the tests above did not hold yet
# (plan Schlusspaket Task 11, Step 2).

# Every file `docker compose` reads by itself in the project folder besides ours: a root
# compose.yml would win over docker-compose.yml, an override file would be merged in.
OTHER_COMPOSE_FILES = (
    "compose.yaml",
    "compose.yml",
    "docker-compose.yaml",
    "compose.override.yaml",
    "compose.override.yml",
    "docker-compose.override.yaml",
    "docker-compose.override.yml",
)
# The backup plan app reads to show it (Verwaltung → Sicherung, System), the same as the
# backup service's (module review fix wave): one variable, one default.
BACKUP_PLAN = (
    "HERD_BACKUP_SCHEDULE",
    "HERD_BACKUP_KEEP_DAILY",
    "HERD_BACKUP_KEEP_WEEKLY",
    "HERD_BACKUP_KEEP_MONTHLY",
)


def test_the_root_holds_the_one_compose_file() -> None:
    """Rule 1: Hostinger takes the root's docker-compose.yml; other variants live
    elsewhere (deploy/compose/), never as a file compose would pick or merge."""
    assert COMPOSE.is_file()
    for name in OTHER_COMPOSE_FILES:
        assert not (ROOT / name).exists(), name


def test_the_router_uses_hostingers_entrypoint_resolver_and_the_apps_port(
    stack: dict[str, Any], services: dict[str, dict[str, Any]]
) -> None:
    """Rule 5: the entrypoint and resolver Hostinger's Traefik names (websecure,
    letsencrypt) by default, the app's public port, and the network named on every
    service Traefik routes to that hangs in more than one network."""
    labels = services["app"]["labels"]
    assert "traefik.http.routers.herd-app.entrypoints=${TRAEFIK_ENTRYPOINT:-websecure}" in labels
    assert (
        "traefik.http.routers.herd-app.tls.certresolver=${TRAEFIK_CERTRESOLVER:-letsencrypt}"
        in labels
    )
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    port = re.search(r"HERD_PUBLIC_PORT=(\d+)", dockerfile)
    assert port is not None
    assert f"traefik.http.services.herd-app.loadbalancer.server.port={port[1]}" in labels
    network = f"traefik.docker.network={stack['networks']['default']['name']}"
    for name, service in services.items():
        routed = "traefik.enable=true" in service.get("labels", [])
        if routed and len(service.get("networks", ["default"])) > 1:
            assert network in service["labels"], name


def test_no_service_runs_a_shell_script(text: str, services: dict[str, dict[str, Any]]) -> None:
    """Rule 7: logic lives in the image (`python -m app.stack`, `app.ops`), not in
    multi-line shell scripts in the YAML a web editor shows."""
    assert not re.search(r":\s*[|>][-+]?\s*$", text, re.M), "no block scalars"
    shells = {"sh", "bash", "/bin/sh", "/bin/bash"}
    for name, service in services.items():
        for key in ("entrypoint", "command"):
            value = service.get(key, [])
            words = value.split() if isinstance(value, str) else value
            assert not shells & set(words), f"{name}: {key}"
            assert all("\n" not in str(word) for word in words), f"{name}: {key}"


def test_the_app_shows_the_backup_services_plan(services: dict[str, dict[str, Any]]) -> None:
    """The app reads the backup plan only to show it; it must be the plan the backup
    service runs, with the same variable and default (no new variable in .env)."""
    app, backup = services["app"]["environment"], services["backup"]["environment"]
    for name in BACKUP_PLAN:
        assert app[name] == backup[name], name
        assert app[name].startswith(f"${{{name}:-"), name


# The setup wizard (plan Einrichtungsassistent, Task 5, invariant E4): the stack's first
# owner is made in the browser with the code from the log of app; nothing new for it.
SERVICES = {"init", "db", "db-owner", "app", "backup", *PROFILED}
VOLUMES = {"db-data", "app-data", "backups", "secrets", "db-secret", "caddy-data", "caddy-config"}


def test_the_wizard_needs_no_variable(
    text: str, stack: dict[str, Any], services: dict[str, dict[str, Any]]
) -> None:
    """No `HERD_SETUP_*`, no new service or volume; app reads the key the code is derived
    from as a file; .env.example says that empty admin values leave it to the wizard."""
    assert "HERD_SETUP" not in text
    assert "HERD_SETUP" not in ENV_EXAMPLE.read_text(encoding="utf-8")
    assert set(services) == SERVICES
    assert set(stack["volumes"]) == VOLUMES
    assert services["app"]["environment"]["HERD_SECRET_KEY_FILE"] == "/secrets/secret_key"
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    at = lines.index("ADMIN_EMAIL=")
    above = []
    for line in reversed(lines[:at]):
        if not line.startswith("#"):
            break
        above.append(line)
    comment = " ".join(above)
    assert "/setup" in comment and "setup wizard" in comment, comment
