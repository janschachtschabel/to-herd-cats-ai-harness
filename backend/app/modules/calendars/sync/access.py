"""A linked account's access for one round (plan M10 tasks 13b and 14): the headers of
its connector (`credentials.credential_headers`, purpose `calendar`; an OAuth token
about to expire is renewed there) and the origins she confirmed.

For an OAuth connector `Access.renew` renews the token once the provider refused it
(`oauth/tokens.renew` with the refused token as `used`: under the connector's row
lock, so of two workers refused at once one asks the provider and the other takes the
token it got) and puts the new headers in place, so every later request of the round
carries them. A refused grant (`credentials.NotAuthorized`, also no connector or no
token) is `NotAuthorized`: the account waits for her consent; a credential that cannot
be had just now (the provider's token endpoint failed, a key missing) is
`Unavailable` with `CREDENTIAL_UNAVAILABLE`, a failure like any other.
"""

from collections.abc import Awaitable, Callable

from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import Access, NotAuthorized, Unavailable
from app.modules.connectors import credentials
from app.modules.connectors.credentials import CredentialUnavailable, credential_headers
from app.modules.connectors.models import AuthKind, Connector, Purpose
from app.modules.oauth import tokens

CREDENTIAL_UNAVAILABLE = "calendar_sync.credential_unavailable"


def _renewing(connector: Connector, headers: dict[str, str]) -> Callable[[], Awaitable[None]]:
    org_id, connector_id = connector.org_id, connector.id

    async def renew() -> None:
        used = headers.get("Authorization", "").removeprefix("Bearer ") or None
        try:
            fresh = await tokens.renew(org_id, connector_id, used=used, purpose=Purpose.CALENDAR)
        except credentials.NotAuthorized:
            raise NotAuthorized() from None
        except CredentialUnavailable:
            raise Unavailable(CREDENTIAL_UNAVAILABLE) from None
        headers.clear()
        headers.update(fresh)

    return renew


async def access_of(account: CalendarAccount, connector: Connector | None) -> Access:
    if connector is None:
        raise NotAuthorized()
    try:
        headers = dict(await credential_headers(connector, Purpose.CALENDAR))
    except credentials.NotAuthorized:
        raise NotAuthorized() from None
    except CredentialUnavailable:
        raise Unavailable(CREDENTIAL_UNAVAILABLE) from None
    renew = _renewing(connector, headers) if connector.auth_kind == AuthKind.OAUTH else None
    return Access(headers, tuple(account.origins), renew)
