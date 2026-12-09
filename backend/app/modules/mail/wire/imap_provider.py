"""The provider `imap` (plan M11 decision 11): IMAP to read, SMTP to send, through the
wire's guarded connections. Task 9a brings `check`; Task 9b adds listing, search,
reading and news, Task 9c sending and the sent copy.

A call resolves and checks its hosts on the event loop (`connection.reach`), then does
its work in one of the wire's threads (`pool.run`) within `call_seconds`; each socket
command within `command_seconds`. Both are injected for tests (tenths of a second),
never measured."""

from app.core.egress import Network
from app.modules.mail.provider import Access, Part
from app.modules.mail.wire import connection, pool
from app.modules.mail.wire.connection import CALL_SECONDS, COMMAND_SECONDS, Reached
from app.modules.mail.wire.imap_session import CHECK_BYTES, examine_inbox
from app.modules.mail.wire.pool import Line


class ImapProvider:
    def __init__(
        self,
        *,
        network: Network | None = None,
        call_seconds: float = CALL_SECONDS,
        command_seconds: float = COMMAND_SECONDS,
    ) -> None:
        self.network = network
        self.call_seconds = call_seconds
        self.command_seconds = command_seconds

    async def _reach(self, access: Access, part: Part) -> Reached:
        seconds = min(self.command_seconds, self.call_seconds)
        return await connection.reach(access, part, network=self.network, seconds=seconds)

    async def check(self, access: Access) -> None:
        """Sign in to IMAP and look at the inbox (`EXAMINE INBOX`), then sign in to
        SMTP and say goodbye: one call, one deadline."""
        imap_at = await self._reach(access, "imap")
        smtp_at = await self._reach(access, "smtp")
        seconds = self.command_seconds

        def work(line: Line) -> None:
            with connection.imap(
                imap_at, line, max_bytes=CHECK_BYTES, command_seconds=seconds
            ) as c:
                examine_inbox(c)
            with connection.smtp(smtp_at, line, max_bytes=CHECK_BYTES, command_seconds=seconds):
                pass

        await pool.run(work, deadline=self.call_seconds)
