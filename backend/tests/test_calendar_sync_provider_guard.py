"""Review M10b-B-5: one guard where a provider is asked (`context.asking`, also
`Round.call`): a timeout and an answer that left a provider as no `SyncError`
(`ValueError`, `OverflowError`, `RecursionError`) are `Unavailable` with a code."""

import asyncio

import pytest

from app.modules.calendars.sync.context import INVALID_ANSWER, TIMEOUT, asking
from app.modules.calendars.sync.provider import Unavailable


@pytest.mark.parametrize("raised", [ValueError, OverflowError, RecursionError])
async def test_a_malformed_answer_is_an_invalid_answer(raised: type[Exception]) -> None:
    with pytest.raises(Unavailable) as failed:
        async with asking():
            raise raised()
    assert failed.value.code == INVALID_ANSWER


async def test_a_provider_that_takes_too_long_is_a_timeout() -> None:
    with pytest.raises(Unavailable) as failed:
        async with asking(0.01):
            await asyncio.sleep(1)
    assert failed.value.code == TIMEOUT


async def test_a_sync_error_passes_as_it_is() -> None:
    with pytest.raises(Unavailable) as failed:
        async with asking():
            raise Unavailable("calendar_sync.http_500")
    assert failed.value.code == "calendar_sync.http_500"
