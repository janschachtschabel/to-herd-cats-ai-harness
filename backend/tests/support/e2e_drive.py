"""Google Drive at a stub for the browser tests and the demo (plan M11 task 22): with
HERD_E2E_DRIVE_BASE set, the launcher (`tests/support/e2e_clock.py`) points the app's
Drive client at that base (the Drive stub process,
`tests/support/google_drive_stub_process.py`) before the app starts.

Two modules name Google's real Drive API, each patched here and nowhere else: where
links, browsing, the search and the take-over ask (`drive/reaching.BASE`, `ORIGINS`)
and where a consent asks whose account it reached (`drive/identity.BASE`, `ORIGINS`).
The egress rules of Google's transport (`core/google_transport.RULES`, public
addresses only) get the stub's host as the one private allowance, as for the calendar
(`e2e_google.py`). Nothing under `app/` knows this module; the image never contains it.
"""

import os
from collections.abc import Callable
from urllib.parse import urlsplit

from app.core import google_transport
from app.core.egress_allowance import parse_allowance
from app.modules.drive import identity, reaching

BASE = "HERD_E2E_DRIVE_BASE"


def install(base: str) -> Callable[[], None]:
    """Serve Drive from `base` (https, its host the one private allowance); returns the
    undo (for tests of this module)."""
    parts = urlsplit(base)
    if parts.scheme != "https" or not parts.hostname:
        raise SystemExit(f"{BASE} must be an https address")
    origin = f"{parts.scheme}://{parts.netloc}"
    held = (reaching.BASE, reaching.ORIGINS, identity.BASE, identity.ORIGINS)
    rules = google_transport.RULES
    reaching.BASE, reaching.ORIGINS = base, (origin,)
    identity.BASE, identity.ORIGINS = base, (origin,)
    google_transport.RULES = parse_allowance(parts.hostname, setting=BASE).rules(rules)

    def undo() -> None:
        reaching.BASE, reaching.ORIGINS, identity.BASE, identity.ORIGINS = held
        google_transport.RULES = rules

    return undo


def install_from_env() -> None:
    """`install` when HERD_E2E_DRIVE_BASE is set; nothing otherwise."""
    base = os.environ.get(BASE)
    if base:
        install(base)
