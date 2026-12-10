"""Asking a mailbox's servers whether an access works (plan M11 decision 14, task 11):
connecting, a new route, "Neu verbinden" and "Prüfen".

- `count`: at most `CHECK_LIMIT` (10) checks per person in `CHECK_WINDOW` (10 minutes),
  counted by `RateLimiter` under `long:mail-check:<principal>` at the wall time, before
  any server is asked; beyond: 429 `mail.check_limited` with `Retry-After`.
- `ask`: the caller has ended its transaction (I5: nothing held while a server
  answers); the call passes the gate (`gate.calling`: 429 `mail.busy`) and the
  provider's own deadline. It returns None or the failure (`MailFailed`, its code and
  part only, never a server's words).
- `refusal`: a failure as the answer to a person connecting or changing a route: the
  credentials refused (`mail.auth_failed`), a server she may not reach
  (`mail.blocked`) or one without the TLS or sign-in we require (`mail.tls`,
  `mail.tls_required`, `mail.auth_unsupported`) are hers to correct, 422 with
  `details.part`; anything else (unreachable, a timeout, a server that speaks
  something else, throttling) is 502 `MailUnavailable` with the code."""

import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.clock import Clock, WallClock
from app.core.errors import AppError, RateLimited, ValidationFailed
from app.core.ratelimit import LONG, RateLimiter
from app.modules.mail import gate
from app.modules.mail.provider import (
    AUTH_FAILED,
    AUTH_UNSUPPORTED,
    BLOCKED,
    TLS,
    TLS_REQUIRED,
    Access,
    MailFailed,
    MailProvider,
)

CHECK_LIMIT = 10
CHECK_WINDOW = timedelta(minutes=10)
CHECK_LIMITED = "mail.check_limited"
LIMIT_CLOCK: Clock = WallClock()  # rate limits go by the wall time
HERS_TO_CORRECT = frozenset({AUTH_FAILED, BLOCKED, TLS, TLS_REQUIRED, AUTH_UNSUPPORTED})


class MailUnavailable(AppError):
    """The servers could not be asked or failed (its code, never their words)."""

    status_code = 502
    code = "mail.unavailable"


async def count(session: AsyncSession, actor: Actor) -> None:
    limiter = RateLimiter(session, limit=CHECK_LIMIT, window=CHECK_WINDOW)
    key = f"{LONG}mail-check:{actor.principal}"
    now = LIMIT_CLOCK.now()
    if await limiter.admit(key, now) is not None:
        return
    refused = RateLimited(code=CHECK_LIMITED)
    refused.retry_after = await limiter.retry_after(key, now)
    raise refused


async def ask(
    provider: MailProvider, access: Access, mailbox_id: uuid.UUID, actor: Actor
) -> MailFailed | None:
    async with gate.calling(mailbox_id, actor.principal.id):
        try:
            await provider.check(access)
        except MailFailed as failed:
            return failed.fresh()
    return None


def refusal(failed: MailFailed) -> AppError:
    details = {"part": failed.part} if failed.part is not None else None
    if failed.code in HERS_TO_CORRECT:
        return ValidationFailed(code=failed.code, details=details)
    return MailUnavailable(code=failed.code, details=details)
