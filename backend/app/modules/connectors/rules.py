"""What each purpose of a connector needs (plan M10 decision 18, M11 decision 6): the
rights that connect one and manage its apps, where the OAuth callback returns, the extra
authorization parameters, the space right of a space's connector and the kinds of access
it stores. `connectors/purposes.py` applies them."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from app.core.permissions import Action
from app.modules.connectors.models import AuthKind, Purpose


@dataclass(frozen=True, slots=True)
class Rule:
    use: Action  # connecting one's own connector, and finishing its OAuth flow
    manage: Action  # managing the purpose's OAuth apps (and shared connectors: `mcp`)
    return_to: str  # the page the OAuth callback sends the browser to
    extra_authorization: Mapping[str, str]  # added to the authorization request
    # What `extra_authorization` may name (`oauth.protocol.authorization_url` refuses
    # anything else): an allow-list, so no purpose adds a parameter that changes how
    # the response comes back or what is asked (`response_mode`, `request`, `nonce`).
    extra_keys: frozenset[str]
    # The space right that manages a space's connector of this purpose (plan M11:
    # `drive.moderate`, `mail.moderate`); None: no space owns one.
    space_use: Action | None = None

    def __post_init__(self) -> None:
        if not set(self.extra_authorization) <= self.extra_keys:
            raise ValueError("an extra authorization parameter outside the allow-list")


_RULES: Mapping[Purpose, Rule] = {
    Purpose.MCP: Rule(
        Action.AI_USE, Action.AI_MANAGE, "/ai/oauth/done", MappingProxyType({}), frozenset()
    ),
    Purpose.CALENDAR: Rule(
        Action.CALENDAR_SYNC,
        Action.CALENDAR_MANAGE,
        "/calendar/accounts",
        # Google gives a refresh token only for offline access, and again only when
        # asked to show the consent once more (a reconnect after a revocation).
        MappingProxyType({"access_type": "offline", "prompt": "consent"}),
        frozenset({"access_type", "prompt"}),
    ),
    Purpose.DRIVE: Rule(
        Action.DRIVE_CONNECT,
        Action.DRIVE_MANAGE,
        "/drive/connected",
        MappingProxyType({"access_type": "offline", "prompt": "consent"}),
        frozenset({"access_type", "prompt"}),
        Action.DRIVE_MODERATE,
    ),
    Purpose.MAIL: Rule(
        Action.MAIL_CONNECT,
        Action.MAIL_MANAGE,
        "/mail/connected",
        MappingProxyType({"access_type": "offline", "prompt": "consent"}),
        frozenset({"access_type", "prompt"}),
        Action.MAIL_MODERATE,
    ),
    Purpose.BACKUP: Rule(
        Action.BACKUP_MANAGE,
        Action.BACKUP_MANAGE,
        "/admin/backup",
        MappingProxyType({"access_type": "offline", "prompt": "consent"}),
        frozenset({"access_type", "prompt"}),
    ),
}

# The kinds of access each purpose but `mcp` stores (`mcp`: `connectors/schemas.py`).
KINDS: Mapping[Purpose, frozenset[AuthKind]] = {
    Purpose.CALENDAR: frozenset({AuthKind.BEARER, AuthKind.HEADER, AuthKind.OAUTH}),
    Purpose.DRIVE: frozenset({AuthKind.OAUTH}),
    Purpose.MAIL: frozenset({AuthKind.OAUTH, AuthKind.PASSWORD}),
    Purpose.BACKUP: frozenset({AuthKind.OAUTH}),
}


def rule_for(purpose: Purpose) -> Rule:
    return _RULES[purpose]
