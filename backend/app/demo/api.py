"""What the demo's builders share: calling the public API and writing messages as the
browser does."""

import asyncio
from collections.abc import Callable, Iterable
from typing import Any, Literal

import httpx

# The write limit per person (HERD_WRITE_RATE_PER_MINUTE) answers 429 with Retry-After
# when a script writes faster; it waits that long and sends again, a few times.
LIMITED_TRIES = 5

# The demo's language: every text a builder writes comes from its module's table of
# these (German the default, as the CLI's and the tests'); people's names stay the same.
Locale = Literal["de", "en"]
LOCALES: tuple[Locale, ...] = ("de", "en")


def locale_of(value: object) -> Locale:
    """`en` for English, `de` for anything else (an unset or unknown locale)."""
    return "en" if value == "en" else "de"


class DemoFailed(Exception):
    """The API refused a step (status and error code in the message)."""


class WorkerMissing(DemoFailed):
    """The worker's system entries did not come within the wait: no worker runs."""


def first(items: Iterable[Any], test: Callable[[Any], bool], missing: str) -> Any:
    """The first item that passes `test`; none: `DemoFailed` with the code
    `demo.missing.<missing>` (what another part, or the installation, should have made)."""
    for item in items:
        if test(item):
            return item
    raise DemoFailed(f"demo.missing.{missing}")


async def call(client: httpx.AsyncClient, method: str, path: str, body: Any = None) -> Any:
    response = await client.request(method, path, json=body)
    for _ in range(LIMITED_TRIES):
        if response.status_code != 429 or "retry-after" not in response.headers:
            break
        await asyncio.sleep(min(int(response.headers["retry-after"]), 60))
        response = await client.request(method, path, json=body)
    if response.status_code >= 300:
        code = response.json().get("error", {}).get("code") if response.content else None
        raise DemoFailed(f"{method} {path}: {response.status_code} {code}")
    return response.json() if response.content else None


def mention(name: str, user_id: str) -> str:
    """A mention as the composer writes it (`@[Name](user:<id>)`)."""
    return f"@[{name}](user:{user_id})"


async def post(
    client: httpx.AsyncClient,
    conversation_id: str,
    body_md: str,
    *,
    parent_id: str | None = None,
    mentions: tuple[str, ...] = (),
) -> str:
    body = {"body_md": body_md, "parent_id": parent_id, "mentions": list(mentions)}
    message = await call(client, "POST", f"/api/conversations/{conversation_id}/messages", body)
    return str(message["id"])


async def sign_in(client: httpx.AsyncClient, email: str, password: str) -> httpx.AsyncClient:
    """`client` signed in as `email` (its session cookie kept)."""
    await call(client, "POST", "/api/auth/login", {"email": email, "password": password})
    return client


async def sign_out(clients: Iterable[httpx.AsyncClient]) -> None:
    """Ends the sessions the build signed people in with, so none outlives it (a
    person's profile would list a device she never used). One ended already (TOTP's
    turn ends Ben's other sessions) answers as it does; any answer is taken."""
    for client in clients:
        await client.post("/api/auth/logout")
