"""Audit 5, AU5-1: the optional service `port` can never start.

The image `caddy:2` (pinned digest: 2.11.9-alpine) carries its binary with the file
capability `cap_net_bind_service=+ep` (the layer's `security.capability` xattr). Linux
refuses to execute such a file (EPERM, "operation not permitted") when the capability is
not in the container's bounding set, whatever port is asked for. So every service of that
image that drops all capabilities has to add this one back.
"""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_every_caddy_service_keeps_the_capability_its_binary_needs() -> None:
    stack = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    caddies = {n: s for n, s in stack["services"].items() if s["image"].startswith("caddy:")}
    assert set(caddies) == {"caddy", "port"}
    refused = [
        name
        for name, service in caddies.items()
        if "ALL" in service.get("cap_drop", [])
        and "NET_BIND_SERVICE" not in service.get("cap_add", [])
    ]
    assert refused == [], "exec /usr/bin/caddy: operation not permitted"
