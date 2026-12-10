"""Which address a Gmail access reaches (plan M11 decision 3, task 11): Gmail's
`users.getProfile` (`emailAddress`), asked through `core/google_api.call` with no
transaction open (I5). The address is spelled as a mailbox's (`mailbox_rules.
address_of`); an answer without one in that form is `google.invalid_answer`."""

import uuid

from app.core.errors import ValidationFailed
from app.core.google_api import GoogleAccess, Unavailable, call, json_of
from app.modules.mail.mailbox_rules import address_of as spelled

# Where `address_of` asks (tests point both at the Gmail profile stub).
BASE = "https://gmail.googleapis.com/gmail/v1"
ORIGINS: tuple[str, ...] = ("https://gmail.googleapis.com",)
PROFILE_BYTES = 16_000
INVALID = "google.invalid_answer"


async def address_of(access: GoogleAccess) -> str:
    """The account's address (`google.*` errors)."""
    answer = await call(
        access,
        "GET",
        f"{BASE}/users/me/profile",
        params={"fields": "emailAddress"},
        max_bytes=PROFILE_BYTES,
    )
    found = json_of(answer.body)
    given = found.get("emailAddress") if isinstance(found, dict) else None
    if not isinstance(given, str):
        raise Unavailable(INVALID)
    try:
        return spelled(given)
    except ValidationFailed:
        raise Unavailable(INVALID) from None


def fixed_access(connector_id: uuid.UUID, token: str) -> GoogleAccess:
    """An access holding a token just issued as it is (nothing to renew)."""

    async def headers() -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    async def renew() -> None:
        return None

    return GoogleAccess(connector_id, "mail", headers, renew, ORIGINS)
