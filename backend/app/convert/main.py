"""The role `convert` (plan M5 rest, decision 12, task 8): one `ConversionLoop` on the
lane `docling`, driven by the launcher like the worker (`serve`, `should_exit`), beside
the internal port (probes, metrics). It runs from an image of its own
(`Dockerfile.convert`), migrates nothing, serves no request and asks nothing of the
network but the database and the attachments' storage.

It starts only with what it converts with (`start_problem`): Docling's environment and
the pinned models. The outbox's NOTIFY wakes it; in maintenance it pauses like every
loop. It works off its lane whatever `HERD_CONVERT_DOCLING` says: the switch decides what
is queued. `ready`: the loop runs (whether the database answers, `/ready` asks itself).
At most two connections to the database beside the listener's, none while a file
converts."""

import asyncio
import logging
import os
from contextlib import suppress

from app.core.config import Settings
from app.core.db import Database
from app.core.listen import Listener
from app.core.outbox import OUTBOX_CHANNEL
from app.modules.conversion import confinement, docling_bounded, docling_models
from app.modules.conversion.lanes import Lane
from app.modules.maintenance.cache import maintenance_cache
from app.worker.conversion import ConversionLoop

DOCLING_MISSING = "convert.docling_missing"
MODELS_MISSING = "convert.models_missing"
LANDLOCK_MISSING = "convert.landlock_missing"

logger = logging.getLogger(__name__)


def start_problem(settings: Settings) -> tuple[str, list[str]] | None:
    """Why the role cannot convert: a code and what is missing (names only)."""
    python = settings.convert_docling_python
    if python is None or not os.access(python, os.X_OK):
        return DOCLING_MISSING, ["HERD_CONVERT_DOCLING_PYTHON"]
    if settings.model_dir is None:
        return MODELS_MISSING, ["HERD_MODEL_DIR"]
    missing = docling_models.missing(settings.model_dir / docling_models.FOLDER)
    return (MODELS_MISSING, missing) if missing else None


def hold_in() -> None:
    """Before the first file: this process's settings closed to its children, the job's
    leftovers of one that was killed gone, and a line where the kernel lacks what keeps a
    child from the files the role may read (`conversion/confinement.py`)."""
    confinement.undumpable()
    if not confinement.available():
        logger.warning(LANDLOCK_MISSING)
    docling_bounded.clear_spool()


class ConvertServer:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.loop = ConversionLoop(database, lane=Lane.DOCLING)
        self._stop = asyncio.Event()
        self._running = False

    @property
    def ready(self) -> bool:
        return self._running

    @property
    def should_exit(self) -> bool:
        return self._stop.is_set()

    @should_exit.setter
    def should_exit(self, value: bool) -> None:
        if value:
            self._stop.set()

    async def serve(self) -> None:
        cache = maintenance_cache()
        await cache.start(self.database)
        listener = Listener(
            self.database.engine.url,
            OUTBOX_CHANNEL,
            on_notify=lambda _payload: self.loop.wake.set(),
            on_connect=self.loop.wake.set,
        )
        listening = asyncio.create_task(listener.run(self._stop))
        self._running = True
        try:
            await self.loop.serve(self._stop)
        finally:
            self._running = False
            self._stop.set()
            with suppress(asyncio.CancelledError):
                await listening
            await cache.stop()
