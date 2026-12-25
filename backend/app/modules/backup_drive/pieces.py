"""A request to Google tried again where trying helps: the line broke, Google was busy
or answered 5xx. Waiting 2, 4, 8, 16, 32 seconds and then a minute at a time (or as long
as Google says, up to five minutes). Before anything arrived five failures in a row are
the whole copy's, which has its own backoff; once something did, only two hours of them:
beginning anew would send all of it again."""

import asyncio
import re
from datetime import timedelta

from app.core.google_transport import GoogleError, NotAuthorized, Throttled

PIECE = 8 * 1024 * 1024  # a multiple of 256 KiB, as Google asks
TRIES = 5
PAUSE = timedelta(minutes=1)
LONGEST = timedelta(minutes=5)  # with a piece's own time below `working.LEASE`
LASTING = timedelta(hours=2)
_REFUSED = re.compile(r"google\.http_4(?!08)\d\d|backup_drive\..*")

sleep = asyncio.sleep  # tests count instead of waiting


class Patience:
    """Failures in a row, forgotten once something arrived (`moved`)."""

    def __init__(self) -> None:
        self.failed = 0
        self.waited = timedelta()
        self.begun = False

    def moved(self) -> None:
        self.failed = 0
        self.waited = timedelta()
        self.begun = True

    async def after(self, failure: GoogleError) -> None:
        """Wait before the next try, or raise `failure`."""
        self.failed += 1
        wait = min(timedelta(seconds=2 ** min(self.failed, 10)), PAUSE)
        if isinstance(failure, Throttled):
            wait = max(wait, failure.retry_after)
        refused = isinstance(failure, NotAuthorized) or _REFUSED.fullmatch(failure.code)
        spent = self.waited >= LASTING if self.begun else self.failed >= TRIES
        if refused or spent or wait > LONGEST:
            raise failure
        self.waited += wait
        await sleep(wait.total_seconds())
