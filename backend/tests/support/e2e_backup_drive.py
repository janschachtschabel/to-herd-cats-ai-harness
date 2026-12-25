"""Backup copies in Google Drive at stubs for the browser tests: with HERD_E2E_BACKUP_DRIVE
set to two origins, "<Drive stub> <OAuth stub>", the launcher
(`tests/support/e2e_clock.py`) points the copies' client (`backup_drive/client.py`) at the
first (`tests/support/google_upload_stub.py` as a process) and the app's preset
(`backup_drive/preset.py`) at the second before the app starts: the administration's form
names no address, everything but the client is Google's own.

The egress rules of Google's transport get the stub's host as the one private allowance,
as in `e2e_drive.py`. Nothing under `app/` knows this module; the image never contains
it."""

import os
from collections.abc import Callable
from urllib.parse import urlsplit

from app.core import google_transport
from app.core.egress_allowance import parse_allowance
from app.modules.backup_drive import client, preset

STUBS = "HERD_E2E_BACKUP_DRIVE"


def install(stubs: str) -> Callable[[], None]:
    """Serve the copies from the two origins; returns the undo (for tests)."""
    drive, oauth = stubs.split()
    host = urlsplit(drive).hostname
    if any(urlsplit(url).scheme != "https" for url in (drive, oauth)) or not host:
        raise SystemExit(f"{STUBS} must name two https origins")
    held = (client.BASE, client.UPLOAD_BASE, client.ORIGINS)
    google = (
        preset.AUTHORIZATION_ENDPOINT,
        preset.TOKEN_ENDPOINT,
        preset.REVOCATION_ENDPOINT,
        preset.ISSUER,
    )
    rules = google_transport.RULES
    client.BASE = f"{drive}/drive/v3"
    client.UPLOAD_BASE = f"{drive}/upload/drive/v3"
    client.ORIGINS = (drive,)
    preset.AUTHORIZATION_ENDPOINT = f"{oauth}/authorize"
    preset.TOKEN_ENDPOINT = f"{oauth}/token"
    preset.REVOCATION_ENDPOINT = f"{oauth}/revoke"
    preset.ISSUER = oauth
    google_transport.RULES = parse_allowance(host, setting=STUBS).rules(rules)

    def undo() -> None:
        client.BASE, client.UPLOAD_BASE, client.ORIGINS = held
        (
            preset.AUTHORIZATION_ENDPOINT,
            preset.TOKEN_ENDPOINT,
            preset.REVOCATION_ENDPOINT,
            preset.ISSUER,
        ) = google
        google_transport.RULES = rules

    return undo


def install_from_env() -> None:
    """`install` when HERD_E2E_BACKUP_DRIVE is set; nothing otherwise."""
    stubs = os.environ.get(STUBS)
    if stubs:
        install(stubs)
