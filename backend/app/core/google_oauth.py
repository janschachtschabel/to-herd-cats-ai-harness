"""Google's OAuth endpoints and issuer, shared by the templates of a Google app per
purpose (calendar `calendars/sync/google/preset.py`, Drive `drive/apps.py`): the
administration names only the app's client id and secret."""

AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"  # noqa: S105 (an address)
REVOCATION_ENDPOINT = "https://oauth2.googleapis.com/revoke"
ISSUER = "https://accounts.google.com"
