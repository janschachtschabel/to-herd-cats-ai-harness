"""One provider call's requests to Gmail (plan M11 decision 11, task 10), through
`core/google_api.call` at `reaching.BASE`.

- `asking(access, seconds, at_once)` opens a call: everything it asks lies within
  `seconds` in all (each request's own timeout is what remains; beyond: `mail.timeout`),
  never a request per step with its own 30 s.
- `Asking.get` sends one request and turns a `google.*` failure into its `MailFailed`
  (`mapping.failure`; raised fresh, no library error as cause, I9).
- `Asking.each` asks for many at once, at most `at_once` (8) in flight, in the order
  given; the first failure ends the others.
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Collection, Mapping, Sequence
from contextlib import asynccontextmanager

from app.core.google_api import Answer, GoogleAccess, GoogleError, call
from app.modules.mail.gmail import mapping, reaching
from app.modules.mail.provider import TIMEOUT, Access, MailFailed

AT_ONCE = 8


class Asking:
    def __init__(self, google: GoogleAccess, deadline: float, at_once: int) -> None:
        self.google = google
        self._deadline = deadline
        self._gate = asyncio.Semaphore(at_once)

    def left(self) -> float:
        left = self._deadline - asyncio.get_running_loop().time()
        if left <= 0:
            raise MailFailed(TIMEOUT)
        return left

    async def get(
        self,
        path: str,
        params: Mapping[str, str | Sequence[str]],
        max_bytes: int,
        *,
        allow: Collection[int] = (),
    ) -> Answer:
        return await self.ask("GET", path, params, max_bytes, allow=allow)

    async def ask(
        self,
        method: str,
        path: str,
        params: Mapping[str, str | Sequence[str]] | None,
        max_bytes: int,
        *,
        allow: Collection[int] = (),
        content: bytes | None = None,
        judge: bool = True,
    ) -> Answer:
        try:
            return await call(
                self.google,
                method,
                f"{reaching.BASE}/users/me/{path}",
                params=params,
                max_bytes=max_bytes,
                seconds=self.left(),
                allow=allow,
                content=content,
                judge=judge,
            )
        except GoogleError as error:
            raise mapping.failure(error) from None

    async def each[T](
        self, keys: Sequence[str], one: Callable[[str], Awaitable[T | None]]
    ) -> list[T]:
        """`one(key)` for every key, `at_once` at a time; what came back, in order,
        without the Nones."""

        async def gated(key: str) -> T | None:
            async with self._gate:
                return await one(key)

        try:
            async with asyncio.TaskGroup() as group:
                tasks = [group.create_task(gated(key)) for key in keys]
        except BaseExceptionGroup as failed:
            raise _first(failed) from None
        return [found for task in tasks if (found := task.result()) is not None]


def _first(group: BaseExceptionGroup[BaseException]) -> BaseException:
    leaves: list[BaseException] = []
    pending: list[BaseException] = [group]
    while pending:
        current = pending.pop(0)
        if isinstance(current, BaseExceptionGroup):
            pending.extend(current.exceptions)
        else:
            leaves.append(current)
    for leaf in leaves:
        if isinstance(leaf, MailFailed):
            return leaf.fresh()
    return leaves[0]


@asynccontextmanager
async def asking(access: Access, seconds: float, at_once: int = AT_ONCE) -> AsyncIterator[Asking]:
    if access.kind != "gmail" or access.google is None:
        raise ValueError("a Gmail call needs a Google access")
    deadline = asyncio.get_running_loop().time() + seconds
    try:
        async with asyncio.timeout(seconds):
            yield Asking(access.google, deadline, at_once)
    except TimeoutError:
        raise MailFailed(TIMEOUT) from None
