"""Module review of the final package, RM-1: `/admin/system` (and the backup page's
plan, which reads it) answers from the API process's own environment. A setting the
shipped stack hands only to another service (the backup service, the worker) is shown
there with the code's default, marked "Standard", whatever the operator set.

The ruling (rulings-module RM-1) keeps both remedies: the plan's settings go to the API
too, and each shown setting names its reader (`listing.READERS`); the page answers a
value only for what the answering process reads (role `all`: also the worker's and the
migration's), so the first test asks that of those names alone."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from app.modules.system_info.listing import READERS, SHOWN, Reader

ROOT = Path(__file__).resolve().parents[2]
# (the stack's files merged in order, the services that answer `/api/admin/system`)
STACKS = {
    "hostinger": (["docker-compose.yml"], ["app"]),
    "compose": (["deploy/compose/compose.yml"], ["app"]),
    "nodes": (
        ["deploy/compose/compose.yml", "deploy/compose/compose.nodes.yml"],
        ["api-a", "api-b"],
    ),
}
# What the backup page's plan reads (`frontend/src/features/backup/BackupPlan.tsx`).
PLAN = ("HERD_BACKUP_SCHEDULE", "HERD_BACKUP_KEEP_DAILY", "HERD_BACKUP_KEEP_WEEKLY")


def _env(service: dict[str, Any]) -> dict[str, str]:
    env = service.get("environment") or {}
    if isinstance(env, list):
        return dict(str(item).split("=", 1) for item in env)
    return {str(k): str(v) for k, v in env.items()}


def _names(service: dict[str, Any]) -> set[str]:
    return set(_env(service))


def _roles(files: list[str]) -> dict[str, str]:
    roles: dict[str, str] = {}
    for file in files:
        data = yaml.safe_load((ROOT / file).read_text(encoding="utf-8"))
        for name, service in (data.get("services") or {}).items():
            role = _env(service or {}).get("HERD_ROLE")
            if role is not None:
                roles[name] = role
    return roles


def _shown_as_value(name: str, role: str) -> bool:
    """What `system_info/service._reads_here` answers with a value."""
    reader = READERS.get(name, Reader.API)
    return reader is Reader.API or (role == "all" and reader in (Reader.WORKER, Reader.MIGRATE))


def _services(files: list[str]) -> dict[str, set[str]]:
    merged: dict[str, set[str]] = {}
    for file in files:
        data = yaml.safe_load((ROOT / file).read_text(encoding="utf-8"))
        for name, service in (data.get("services") or {}).items():
            merged.setdefault(name, set()).update(_names(service or {}))
    return merged


@pytest.mark.parametrize("stack", sorted(STACKS))
def test_rm1_the_system_page_knows_what_the_stack_hands_only_to_other_services(
    stack: str,
) -> None:
    files, api = STACKS[stack]
    services = _services(files)
    roles = _roles(files)
    elsewhere = set().union(*(names for name, names in services.items() if name not in api))
    for answering in api:
        role = roles[answering]
        unseen = sorted(
            n
            for n in SHOWN
            if _shown_as_value(n, role) and n in elsewhere and n not in services[answering]
        )
        assert unseen == [], f"{stack}/{answering} shows the default for {unseen}"


@pytest.mark.parametrize("stack", sorted(STACKS))
def test_rm1_the_backup_plan_reads_what_the_backup_service_runs_on(stack: str) -> None:
    files, api = STACKS[stack]
    services = _services(files)
    for answering in api:
        assert all(name in services[answering] for name in PLAN), (
            f"{stack}/{answering}: the backup page says the default schedule and retention"
        )
