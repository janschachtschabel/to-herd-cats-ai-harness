"""A request to Google tried again where trying helps: the line broke, Google was busy
or answered 5xx. Five times in a row, waiting 2, 4, 8, 16 seconds (or as long as Google
says, up to a minute); then the failure is the whole copy's, which has its own backoff."""

import asyncio
import re
from datetime import timedelta

from app.core.google_transport import GoogleError, NotAuthorized, Throttled

PIECE = 8 * 1024 * 1024  # a multiple of 256 KiB, as Google asks
TRIES = 5
LONGEST = timedelta(minutes=1)
_REFUSED = re.compile(r"google\.http_4(?!08)\d\d|backup_drive\..*")

sleep = asyncio.sleep  # tests count instead of waiting


class Patience:
    """Failures in a row, forgotten once something arrived (`moved`)."""

    def __init__(self) -> None:
        self.failed = 0

    def moved(self) -> None:
        self.failed = 0

    async def after(self, failure: GoogleError) -> None:
        """Wait before the next try, or raise `failure`."""
        self.failed += 1
        wait = timedelta(seconds=2**self.failed)
        if isinstance(failure, Throttled):
            wait = max(wait, failure.retry_after)
        refused = isinstance(failure, NotAuthorized) or _REFUSED.fullmatch(failure.code)
        if refused or self.failed >= TRIES or wait > LONGEST:
            raise failure
        await sleep(wait.total_seconds())
