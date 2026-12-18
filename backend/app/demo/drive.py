"""Google Drive in the demo (M11), through the public API only, with `--drive-stub URL`
only (never Google or the outside network by default):

- the administration switches Drive on and adds a Drive app from Google's template,
  whose endpoints then point at the OAuth stub at URL (the tests' stub,
  `tests/support/oauth_stub.py`, with its fixed test client, no secret of anyone);
- Anna (moderator) connects „Team Nord“ to Drive through that consent and hangs the
  folder „Projekt Kranich“ at the space and the document „Angebot Kranich“ at the epic
  „Projekt Kranich“, both through the space's connection, so every reader of the space
  sees their details.

The files are those the Drive stub of the browser tests holds
(`tests/support/google_drive_stub_process.py`); the installation must serve Drive from
it (the e2e launcher with `HERD_E2E_DRIVE_BASE`), trust its and the OAuth stub's
certificate (`SSL_CERT_FILE`), list the OAuth stub's host in `HERD_MCP_ALLOWED_HOSTS`
(an app's endpoints on a private host) and have `HERD_SECRET_KEY` (tokens are stored
`enc:`).
Real Google is not checked here (question J1).
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit

import httpx

from app.demo.api import DemoFailed, Locale, call

APP = "Google Drive (Stub)"
LABELS: dict[Locale, str] = {"de": "Team Nord Drive", "en": "Team North Drive"}
LABEL = LABELS["de"]
STUB_CLIENT_ID = "herd-client"  # the OAuth stub's fixed test client (tests/support/oauth_stub.py)
STUB_CLIENT_SECRET = "client-SECRET-value-42"  # noqa: S105 -- the stub's, not a secret of anyone
FOLDER = "fold-kranich"  # „Projekt Kranich“ in the Drive stub
OFFER = "doc-angebot"  # „Angebot Kranich“, a Google document in that folder

# The consent: given the authorization URL, the query the browser brings back to the
# app's callback after approval.
Authorize = Callable[[str], Awaitable[dict[str, str]]]


@dataclass
class SeededDrive:
    app_id: str | None = None
    account_id: str | None = None
    link_ids: tuple[str, ...] = ()
    label: str = field(default=LABEL, compare=False)  # the connection's, in its language


def stub_authorize() -> Authorize:
    """Asks the OAuth stub at the authorization URL, as a browser would, and reads the
    query of the redirect it answers (followed by nobody: the app's callback is asked
    with Anna's own session)."""

    async def authorize(url: str) -> dict[str, str]:
        async with httpx.AsyncClient() as browser:
            answer = await browser.get(url)
        if answer.status_code not in (302, 303, 307):
            raise DemoFailed(f"the OAuth stub answered {answer.status_code}")
        return dict(parse_qsl(urlsplit(answer.headers["location"]).query))

    return authorize


async def switch_on(admin: httpx.AsyncClient, **switches: bool) -> None:
    stored = await call(admin, "GET", "/api/admin/integration-settings")
    await call(
        admin, "PUT", "/api/admin/integration-settings", switches | {"version": stored["version"]}
    )


async def _app(admin: httpx.AsyncClient, oauth_stub: str) -> str:
    made = await call(
        admin,
        "POST",
        "/api/admin/drive/oauth-clients/google",
        {
            "name": APP,
            "client_id": STUB_CLIENT_ID,
            "client_secret": {"value": STUB_CLIENT_SECRET},
        },
    )
    base = oauth_stub.rstrip("/")
    await call(
        admin,
        "PATCH",
        f"/api/admin/drive/oauth-clients/{made['id']}",
        {
            "version": made["version"],
            "authorization_endpoint": f"{base}/authorize",
            "token_endpoint": f"{base}/token",
            "revocation_endpoint": f"{base}/revoke",
            "token_auth": "client_secret_post",
        },
    )
    return str(made["id"])


async def _connect(
    anna: httpx.AsyncClient, space_id: str, app_id: str, authorize: Authorize, label: str
) -> str:
    started = await call(
        anna,
        "POST",
        f"/api/spaces/{space_id}/drive-account",
        {"oauth_client_id": app_id, "label": label},
    )
    url = started["authorization_url"]
    callback = urlsplit(dict(parse_qsl(urlsplit(url).query))["redirect_uri"]).path
    back = await anna.get(f"{callback}?{urlencode(await authorize(url))}")
    status = dict(parse_qsl(urlsplit(back.headers.get("location", "")).query)).get("status")
    if status != "connected":
        raise DemoFailed(f"the Drive consent ended {status}")
    return str(started["account"]["id"])


def summary(seeded: SeededDrive, space: str) -> str:
    """What the seed's last line says of Drive (`space`: the team space's name)."""
    if seeded.account_id is None:
        return ""
    return f", Drive for {space} ({len(seeded.link_ids)} links)"


async def build(
    admin: httpx.AsyncClient,
    anna: httpx.AsyncClient,
    *,
    space_id: str,
    epic_number: int,
    drive_stub: str | None,
    authorize: Authorize | None = None,
    locale: Locale = "de",
) -> SeededDrive:
    """`drive_stub`: the OAuth stub's address for the Drive consent (none: no Drive);
    `authorize`: how the consent is given (the stub asked over the network unless
    named)."""
    if drive_stub is None:
        return SeededDrive()
    await switch_on(admin, drive_enabled=True)
    seeded = SeededDrive(app_id=await _app(admin, drive_stub), label=LABELS[locale])
    assert seeded.app_id is not None
    consent = authorize or stub_authorize()
    seeded.account_id = await _connect(anna, space_id, seeded.app_id, consent, seeded.label)
    through = {"account_id": seeded.account_id}
    folder = await call(
        anna, "POST", f"/api/spaces/{space_id}/drive-links", through | {"file_id": FOLDER}
    )
    offer = await call(
        anna, "POST", f"/api/tickets/{epic_number}/drive-links", through | {"file_id": OFFER}
    )
    seeded.link_ids = (str(folder["id"]), str(offer["id"]))
    return seeded
