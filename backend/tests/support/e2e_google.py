"""Google Calendar at a stub for the browser tests (plan M10 task 22): with
HERD_E2E_GOOGLE_BASE set, the launcher (`tests/support/e2e_clock.py`) points the app's
Google provider at that base (the Google stub process,
`tests/support/google_calendar_stub_process.py`) before the app starts.

Three things name Google's real API in the app, each patched here and nowhere else:
the provider's base (`sync/providers.PROVIDERS["google"]`), the origin an account is
allowed to call (`sync/accounts.GOOGLE_ORIGIN`, stored on each new account) and the
egress rules of Google's transport (`core/google_transport.RULES`, shared with Drive
since M11 task 2: public addresses only), which get the stub's host as the one private
allowance, as an operator's `HERD_*_ALLOWED_HOSTS`
would. The worker runs in the app's process (role all), so its sync loop sees the
same. Nothing under `app/` knows this module; the image never contains it.
"""

import os
from collections.abc import Callable
from urllib.parse import urlsplit

from app.core import google_transport
from app.core.egress_allowance import parse_allowance
from app.modules.calendars.sync import accounts, providers
from app.modules.calendars.sync.google import client
from app.modules.calendars.sync.google.provider import GoogleProvider

BASE = "HERD_E2E_GOOGLE_BASE"


def install(base: str) -> Callable[[], None]:
    """Serve Google from `base` (https, its host the one private allowance); returns
    the undo (for tests of this module)."""
    host = urlsplit(base).hostname
    if not base.startswith("https://") or not host:
        raise SystemExit(f"{BASE} must be an https address")
    held = (providers.PROVIDERS["google"], accounts.GOOGLE_ORIGIN, google_transport.RULES)
    providers.PROVIDERS["google"] = GoogleProvider(base=base)
    accounts.GOOGLE_ORIGIN = client.origin_of(base)
    google_transport.RULES = parse_allowance(host, setting=BASE).rules(google_transport.RULES)

    def undo() -> None:
        providers.PROVIDERS["google"], accounts.GOOGLE_ORIGIN, google_transport.RULES = held

    return undo


def install_from_env() -> None:
    """`install` when HERD_E2E_GOOGLE_BASE is set; nothing otherwise."""
    base = os.environ.get(BASE)
    if base:
        install(base)
