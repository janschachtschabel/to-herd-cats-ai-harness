"""The mark a process leaves beside the installed model while it loads it (review
25.12.2026, A-1): the app is one process there, and killed for its memory it would be
started again, load the model again and be killed again, for ever. A mark found by a
later process says that this happened; the model is then not loaded until somebody asks
for it (`embedder.try_again`) or installs it anew.

`held(place)` writes it before and takes it away after, however that ends short of a
kill. `leave()`: at an orderly stop, what this process holds goes at once, as the
container may be ended before the load is; a mark it only found stays. A disk that takes
no mark keeps nobody from loading (logged by the error's type).
"""

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

logger = logging.getLogger(__name__)

MARK = "loading"
_HELD: set[Path] = set()


def there(place: Path) -> bool:
    return (place / MARK).exists()


def clear(place: Path) -> None:
    """Raises `OSError` where the disk refuses."""
    (place / MARK).unlink(missing_ok=True)


@contextmanager
def held(place: Path) -> Iterator[None]:
    try:
        _HELD.add(place)
        with (place / MARK).open("wb") as mark:
            os.fsync(mark.fileno())  # a whole server may go down with it
    except OSError as error:
        logger.warning("search.load_unmarked", extra={"error": type(error).__name__})
    try:
        yield
    finally:
        with suppress(OSError):
            clear(place)
        _HELD.discard(place)


def leave() -> None:
    for place in list(_HELD):
        with suppress(OSError):
            clear(place)
