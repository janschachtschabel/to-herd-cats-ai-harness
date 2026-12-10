"""A provider's failure as the inbox's answer (plan M11 task 12; I9: a code, never a
server's words): a mail not there 404, too large or a search too broad 422, a stale
list position 409, a provider asking to wait 503 `mail.throttled` with `Retry-After`,
anything else 502 `MailUnavailable` with the code and `details.part`."""

from app.core.errors import AppError, Conflict, NotFound, ValidationFailed
from app.modules.mail.checking import MailUnavailable
from app.modules.mail.provider import (
    CURSOR_STALE,
    SEARCH_TOO_BROAD,
    TOO_LARGE,
    MailFailed,
    Missing,
    Throttled,
)


class ProviderThrottled(AppError):
    status_code = 503
    code = "mail.throttled"

    def __init__(self, retry_after: int) -> None:
        super().__init__("The mailbox's server asks to wait")
        self.retry_after = retry_after


def answer(failed: MailFailed) -> AppError:
    """A provider's failure as the inbox's answer (a code, never a server's words)."""
    if isinstance(failed, Missing):
        return NotFound("No such mail", code=failed.code)
    if isinstance(failed, Throttled):
        return ProviderThrottled(max(1, failed.retry_after))
    if failed.code in (TOO_LARGE, SEARCH_TOO_BROAD):
        return ValidationFailed(code=failed.code)
    if failed.code == CURSOR_STALE:
        return Conflict(code=failed.code)
    details = {"part": failed.part} if failed.part is not None else None
    return MailUnavailable(code=failed.code, details=details)
