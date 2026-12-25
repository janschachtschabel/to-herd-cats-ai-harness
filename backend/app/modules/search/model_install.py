"""The embedding model installed from the administration (Jan, 25 December 2026): one
press fetches the pinned files (`stack/fetch_model.download`, each checked against the
commit and `PINNED`) into the data directory (`embedder.directory`), with no setting, no
further volume and no restart: the index loop finds the model within seconds and begins
the index by itself.

Offered only where one process does everything (role `all`) and no `HERD_MODEL_DIR` names
a place the operator fills: with several processes the button would reach one alone.

`ModelInstall`, one per process (`installer()`): `start` refuses with a code
(`obstacle`: already there, too little disk or memory, …) or begins a thread of its own
(a fetch takes minutes, no request waits for it); `cancel`; `remove`; `view` for the
page. Only one works at a time. The fetch looks for a cancel at every piece; whatever
ends it early takes the directory away, and so does the next start with what a killed
process left. Errors are kept as codes until the next start; nothing of an answer or an
address is logged.
"""

import importlib.util
import logging
import os
import shutil
import threading
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, replace
from pathlib import Path

import httpx

from app.core import memory
from app.core.config import Settings
from app.core.errors import Conflict
from app.modules.search import embedder, model
from app.stack import fetch_model, hub_files

logger = logging.getLogger(__name__)

RUNNING = "embedding_model.running"
PRESENT = "embedding_model.present"
NOT_HERE = "embedding_model.not_here"
READ_SECONDS = 20.0  # without a byte, then it failed; a cancel waits no longer either
DISK_MARGIN = 256 * embedder.MIB


class _Cancelled(Exception):  # noqa: N818 (an order, no failure)
    pass


@dataclass(frozen=True)
class InstallView:
    offered: bool
    installed: bool
    running: bool
    bytes_done: int
    bytes_total: int
    error: str | None
    obstacle: str | None
    load_problem: str | None
    disk_needed: int
    disk_free: int | None
    memory_needed: int
    memory_free: int | None


@dataclass(frozen=True)
class _Run:
    running: bool = False
    done: int = 0
    error: str | None = None


def offered(settings: Settings) -> bool:
    return settings.model_dir is None and settings.role == "all"


def _disk_free(settings: Settings) -> int | None:
    try:
        return shutil.disk_usage(settings.data_dir).free
    except OSError:
        return None


def obstacle(settings: Settings) -> str | None:
    """What keeps the model from being installed here, before anything is fetched."""
    if not offered(settings):
        return NOT_HERE
    if embedder.problem(embedder.directory(settings)) is None:
        return PRESENT
    if importlib.util.find_spec("onnxruntime") is None:
        return "embedding_model.runtime_missing"
    free = _disk_free(settings)
    if free is None or not os.access(settings.data_dir, os.W_OK):
        return "embedding_model.not_writable"
    if free < model.DOWNLOAD_BYTES + DISK_MARGIN:
        return "embedding_model.disk_low"
    if embedder.short_of(embedder.LOAD_MEMORY):
        return "embedding_model.memory_low"
    return None


class ModelInstall:
    def __init__(self, client: Callable[[], httpx.Client] | None = None) -> None:
        self._client = client or (lambda: hub_files.client(READ_SECONDS))
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._run = _Run()

    def view(self, settings: Settings) -> InstallView:
        run = self._run
        here = offered(settings)
        usable = embedder.problem(embedder.directory(settings)) is None
        return InstallView(
            offered=here,
            installed=here and embedder.wanted(settings),
            running=run.running,
            bytes_done=run.done,
            bytes_total=model.DOWNLOAD_BYTES,
            error=run.error,
            obstacle=None if run.running else obstacle(settings),
            load_problem=embedder.why_not(settings) if usable else None,
            disk_needed=model.DOWNLOAD_BYTES + DISK_MARGIN,
            disk_free=_disk_free(settings) if here else None,
            memory_needed=embedder.LOAD_MEMORY,
            memory_free=memory.available() if here else None,
        )

    def start(self, settings: Settings) -> None:
        with self._lock:
            if self._run.running:
                raise Conflict(code=RUNNING)
            if (code := obstacle(settings)) is not None:
                raise Conflict(code=code)
            into = embedder.directory(settings)
            assert into is not None  # offered
            self._stop = threading.Event()
            self._run = _Run(running=True)
            self._thread = threading.Thread(
                target=self._work, args=(into, self._stop), name="herd-model-install", daemon=True
            )
            self._thread.start()

    def cancel(self) -> bool:
        """Whether one was running; it ends at the next piece."""
        with self._lock:
            self._stop.set()
            return self._run.running

    def remove(self, settings: Settings) -> bool:
        """The installed model (or what is left of one) deleted; whether there was any."""
        with self._lock:
            if self._run.running:
                raise Conflict(code=RUNNING)
            if not offered(settings):
                raise Conflict(code=NOT_HERE)
            into = embedder.directory(settings)
            assert into is not None
            there = into.exists()
            _clear(into)
            embedder.forget(into)
            self._run = _Run()
            return there

    def join(self, seconds: float | None = None) -> None:
        if (thread := self._thread) is not None:
            thread.join(seconds)

    def _work(self, into: Path, stop: threading.Event) -> None:
        def came(size: int) -> None:
            if stop.is_set():
                raise _Cancelled
            self._run = replace(self._run, done=self._run.done + size)

        error: str | None = None
        left = True  # something half done
        try:
            _clear(into)
            into.mkdir(parents=True)
            with self._client() as client:
                fetch_model.download(into, client, said=lambda _: came(0), came=came)
            embedder.forget(into)
            logger.info("embedding_model.installed")
            left = False
        except _Cancelled:
            logger.info("embedding_model.cancelled")
        except Exception as failure:  # noqa: BLE001 - told by a code on the page
            error = code_of(failure)
            logger.warning(error, extra={"error": type(failure).__name__})
        if left:
            with suppress(OSError):
                _clear(into)
        self._run = _Run(error=error)


def code_of(failure: Exception) -> str:
    match failure:
        case hub_files.NotTheFile():
            return "embedding_model.check_failed"
        case hub_files.FetchFailed() | httpx.HTTPError():
            return "embedding_model.unreachable"
        case OSError():
            return "embedding_model.disk_error"
        case _:
            return "embedding_model.failed"


def _clear(into: Path) -> None:
    """The manifest first: without it nothing there is taken for a model."""
    (into / model.MANIFEST).unlink(missing_ok=True)
    if into.exists():
        shutil.rmtree(into)


_INSTALLER = ModelInstall()


def installer() -> ModelInstall:
    return _INSTALLER
