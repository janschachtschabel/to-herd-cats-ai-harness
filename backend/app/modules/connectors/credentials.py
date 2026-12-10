"""What a connector puts on an outbound request: one header carrying its secret. The
plaintext is formed here (or, for OAuth, in `modules/oauth/tokens.py`), at the moment
of the call, and goes nowhere but into that header (never into a prompt, tool
arguments, the journal, logs or audit).

A connector serves its own purpose alone (plan M10 decision 18): the caller names the
purpose it calls for (`mcp` unless named) and a connector of another purpose is
refused (`WrongPurpose`), so a calendar access never reaches an MCP server, nor an MCP
one a calendar.

A `password` connector (a mailbox's IMAP/SMTP account, plan M11 decision 6) never
becomes a header (`WrongKind`): its plaintext comes from `password_for` alone, the one
place it is formed, for the mail module's sign-in command. A mail password may hold
any character but NUL (a space, quotes, letters beyond ASCII: AUTHENTICATE PLAIN sends
it in base64), which `core/secrets` keeps not as such: `password_ref` stores its UTF-8
in base64 under `enc:`, and `password_for` reads it back (M11 task 11)."""

import base64
import binascii

from pydantic import SecretStr

from app.core import secrets
from app.core.errors import ValidationFailed
from app.modules.connectors.models import AuthKind, Connector, Purpose


class CredentialUnavailable(Exception):  # noqa: N818 (a state, not an error class name)
    """The connector's secret cannot be resolved (unset variable, rotated key), or an
    OAuth provider could not renew the token just now."""

    def __init__(self) -> None:
        super().__init__("credential unavailable")


class CredentialUnreadable(CredentialUnavailable):
    """The stored secret cannot be decrypted (no key, or a key it was not written
    under): trying again does not help until the key or the secret changes."""


class NotAuthorized(CredentialUnavailable):
    """An OAuth connector without tokens (never connected, disconnected, or the
    provider refused its refresh token): someone connects it (again)."""


class WrongPurpose(CredentialUnavailable):
    """The connector is not for what the caller calls for: nothing is resolved."""


class WrongKind(CredentialUnavailable):
    """The connector's kind does not give what the caller asks for (a password as a
    header, a header as a password): nothing is resolved."""


def check_purpose(connector: Connector, purpose: Purpose) -> None:
    if Purpose(connector.purpose or Purpose.MCP) != purpose:  # unset: the column default
        raise WrongPurpose()


def _resolved(connector: Connector) -> SecretStr:
    assert connector.secret_ref is not None
    try:
        return secrets.resolve(connector.secret_ref)
    except secrets.SecretUnavailable:
        raise CredentialUnreadable() from None


def headers_for(connector: Connector, purpose: Purpose = Purpose.MCP) -> dict[str, str]:
    """For the fixed kinds (`bearer`, `header`); a password is never a header."""
    check_purpose(connector, purpose)
    if connector.auth_kind == AuthKind.PASSWORD:
        raise WrongKind()
    assert connector.auth_kind != AuthKind.OAUTH and connector.secret_ref is not None
    value = _resolved(connector).get_secret_value()
    if connector.auth_kind == AuthKind.HEADER:
        assert connector.header_name is not None
        return {connector.header_name: value}
    return {"Authorization": f"Bearer {value}"}


async def credential_headers(
    connector: Connector, purpose: Purpose = Purpose.MCP
) -> dict[str, str]:
    """For any kind; an OAuth token about to expire is renewed first."""
    check_purpose(connector, purpose)
    if connector.auth_kind == AuthKind.OAUTH:
        from app.modules.oauth.tokens import bearer_headers  # noqa: PLC0415 (oauth uses us)

        return await bearer_headers(connector, purpose)
    return headers_for(connector, purpose)


def password_for(connector: Connector, purpose: Purpose) -> SecretStr:
    """A `password` connector's password (purpose `mail`), at the moment of the sign-in
    and for it alone; any other kind is `WrongKind`, another purpose `WrongPurpose`."""
    check_purpose(connector, purpose)
    if connector.auth_kind != AuthKind.PASSWORD:
        raise WrongKind()
    if connector.secret_ref is None:  # never stored so (the checks), but never formed
        raise NotAuthorized()
    stored = _resolved(connector).get_secret_value()
    try:
        return SecretStr(base64.b64decode(stored, validate=True).decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError):
        raise CredentialUnreadable() from None


def password_ref(password: SecretStr) -> str:
    """A mail password as `enc:` (422 `connector.secret_invalid` for an empty one or one
    holding NUL; without a key `secrets.key_missing`)."""
    plain = password.get_secret_value()
    if not plain or "\x00" in plain:
        raise ValidationFailed(code="connector.secret_invalid")
    return secrets.encrypt(base64.b64encode(plain.encode("utf-8")).decode("ascii"))
