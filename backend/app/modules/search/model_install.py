"""The embedding model installed from the administration (Jan, 25 December 2026): one
press fetches the pinned files (`stack/fetch_model.download`, each checked against the
commit and `PINNED`) into the data directory (`embedder.directory`), with no setting, no
further volume and no restart: the index loop finds the model within seconds and begins
the index by itself.

Offered only where one process does everything (role `all`) and no `HERD_MODEL_DIR` names
a place the operator fills: with several processes the button would reach one alone.

`ModelInstall`, one per process (`installer()`): `start` refuses with a code (`obstacle`:
already there, too little disk or memory, …) or begins a thread of its own (a fetch takes
minutes, no request waits for it); `cancel`; `remove`; `view` for the page; `load` has a
model that did not load tried again. Only one works at a time; `_lock` is held for moments
only, never over a file, so `cancel` may be called on the event loop. The fetch looks for a
cancel at every piece and once more at the end; whatever ends it early takes the directory
away. What a killed process left (no manifest) `tidy` removes at the app's start, and it
never counts against the disk a new one needs. The way out is `HERD_AI_EGRESS_PROXY` where
one is set. Errors are kept as codes until the next start; nothing of an answer or an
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
from app.core.config import Settings, get_settings
from app.core.errors import Conflict
from app.modules.search import embedder, model
from app.stack import fetch_model, hub_files

logger = logging.getLogger(__name__)

RUNNING = "embedding_model.running"
FAILED = "embedding_model.failed"
PRESENT = "embedding_model.present"
NOT_HERE = "embedding_model.not_here"
DISK_ERROR = "embedding_model.disk_error"
READ_SECONDS = 20.0  # without a byte, then it failed; a cancel waits no longer either
DISK_MARGIN = 256 * embedder.MIB


class _Cancelled(Exception):  # noqa: N818 (an order, no failure)
    pass


@dataclass(frozen=True)
class InstallView:
    offered: bool
    installed: bool
    running: bool
    cancelling: bool
    bytes_done: int
    bytes_total: int
    error: str | None
    obstacle: str | None
    load_problem: str | None
    loading: bool
    disk_needed: int
    disk_free: int | None
    memory_needed: int
    memory_free: int | None


@dataclass(frozen=True)
class _Run:
    running: bool = False
    cancelling: bool = False
    removing: bool = False
    done: int = 0
    error: str | None = None


def offered(settings: Settings) -> bool:
    return settings.model_dir is None and settings.role == "all"


def _disk_free(settings: Settings) -> int | None:
    try:
        return shutil.disk_usage(settings.data_dir).free
    except OSError:
        return None


def _size(there: Path | None) -> int:
    """What lies there without being the model: a new fetch deletes it first."""
    if there is None:
        return 0
    total = 0
    with suppress(OSError):  # gone while we look
        for path in there.rglob("*"):
            if path.is_file():
                total += path.stat().st_size
    return total


def tidy(settings: Settings) -> None:
    """At the app's start, before anything can be fetched: what a killed fetch left."""
    into = embedder.directory(settings)
    if offered(settings) and into is not None and not (into / model.MANIFEST).exists():
        with suppress(OSError):
            _clear(into)


def _client() -> httpx.Client:
    proxy = get_settings().ai_egress_proxy
    return hub_files.client(READ_SECONDS, None if proxy is None else proxy.get_secret_value())


def _runtime_here() -> bool:
    """Whether the optional extra `embedding` is installed, as in the image."""
    return importlib.util.find_spec("onnxruntime") is not None


def obstacle(settings: Settings) -> str | None:
    """What keeps the model from being installed here, before anything is fetched."""
    if not offered(settings):
        return NOT_HERE
    if embedder.problem(embedder.directory(settings)) is None:
        return PRESENT
    if not _runtime_here():
        return "embedding_model.runtime_missing"
    free = _disk_free(settings)
    if free is None or not os.access(settings.data_dir, os.W_OK):
        return "embedding_model.not_writable"
    if free + _size(embedder.directory(settings)) < model.DOWNLOAD_BYTES + DISK_MARGIN:
        return "embedding_model.disk_low"
    if embedder.short_of(embedder.LOAD_MEMORY):
        return "embedding_model.memory_low"
    return None


class ModelInstall:
    def __init__(self, client: Callable[[], httpx.Client] | None = None) -> None:
        self._client = client or _client
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._run = _Run()

    def view(self, settings: Settings) -> InstallView:
        run = self._run
        here = offered(settings)
        usable = embedder.problem(embedder.directory(settings)) is None
        held, tried = embedder.at_hand(settings)
        why = embedder.why_not(settings) if usable else None
        return InstallView(
            offered=here,
            installed=here and embedder.wanted(settings),
            running=run.running,
            cancelling=run.cancelling,
            bytes_done=run.done,
            bytes_total=model.DOWNLOAD_BYTES,
            error=run.error,
            obstacle=None if run.running else obstacle(settings),
            load_problem=why,
            loading=here and usable and why is None and held is None and not tried,
            disk_needed=model.DOWNLOAD_BYTES + DISK_MARGIN,
            disk_free=_disk_free(settings) if here else None,
            memory_needed=embedder.LOAD_MEMORY,
            memory_free=memory.available() if here else None,
        )

    def start(self, settings: Settings) -> None:
        with self._lock:
            if self._run.running or self._run.removing:
                raise Conflict(code=RUNNING)
            before, stop = self._run, threading.Event()
            self._stop, self._run = stop, _Run(running=True)
        if (code := obstacle(settings)) is not None:
            with self._lock:
                self._run = replace(before, running=False)
            raise Conflict(code=code)
        into = embedder.directory(settings)
        assert into is not None  # offered
        thread = threading.Thread(
            target=self._work, args=(into, stop), name="herd-model-install", daemon=True
        )
        try:
            thread.start()
        except RuntimeError:  # no further thread to be had
            with self._lock:
                self._run = _Run(error=FAILED)
            logger.warning(FAILED, extra={"error": "thread"})
            raise Conflict(code=FAILED) from None
        self._thread = thread

    def cancel(self) -> bool:
        """Whether this call ends one that runs: at its next piece, `cancelling` until
        then. False for a second one."""
        with self._lock:
            if not self._run.running or self._run.cancelling:
                return False
            self._stop.set()
            self._run = replace(self._run, cancelling=True)
            return True

    def remove(self, settings: Settings) -> bool:
        """The installed model (or what is left of one) deleted; whether there was any."""
        if not offered(settings):
            raise Conflict(code=NOT_HERE)
        with self._lock:
            if self._run.running or self._run.removing:
                raise Conflict(code=RUNNING)
            self._run = _Run(removing=True)
        into = embedder.directory(settings)
        assert into is not None
        try:
            there = into.exists()
            _clear(into)
            return there
        except OSError as failure:
            logger.warning(DISK_ERROR, extra={"error": type(failure).__name__})
            raise Conflict(code=DISK_ERROR) from None
        finally:
            embedder.forget(into)
            with self._lock:
                self._run = _Run()

    def load(self, settings: Settings) -> bool:
        """The model that did not load is tried again, by the index loop within seconds;
        whether there was one. Waits for a load that runs."""
        if not offered(settings):
            raise Conflict(code=NOT_HERE)
        into = embedder.directory(settings)
        assert into is not None
        try:
            return embedder.try_again(into)
        except OSError as failure:
            logger.warning(DISK_ERROR, extra={"error": type(failure).__name__})
            raise Conflict(code=DISK_ERROR) from None

    def join(self, seconds: float | None = None) -> None:
        if (thread := self._thread) is not None:
            thread.join(seconds)

    def _work(self, into: Path, stop: threading.Event) -> None:
        def came(size: int) -> None:
            with self._lock:
                if stop.is_set():
                    raise _Cancelled
                self._run = replace(self._run, done=self._run.done + size)

        error: str | None = None
        try:
            _clear(into)
            embedder.forget(into)  # what an unusable directory said before
            into.mkdir(parents=True)
            with self._client() as client:
                fetch_model.download(into, client, said=lambda _: came(0), came=came)
            with self._lock:  # from here on a cancel comes too late, and changes nothing
                if stop.is_set():
                    raise _Cancelled
                self._run = _Run()
            logger.info("embedding_model.installed")
            return
        except _Cancelled:
            logger.info("embedding_model.cancelled")
        except Exception as failure:  # noqa: BLE001 - told by a code on the page
            error = code_of(failure)
            logger.warning(error, extra={"error": type(failure).__name__})
        with suppress(OSError):
            _clear(into)
        embedder.forget(into)  # the index loop may have seen the manifest already
        with self._lock:
            self._run = _Run(error=error)


def code_of(failure: Exception) -> str:
    match failure:
        case hub_files.NotTheFile():
            return "embedding_model.check_failed"
        case hub_files.FetchFailed() | httpx.HTTPError():
            return "embedding_model.unreachable"
        case OSError():
            return DISK_ERROR
        case _:
            return FAILED


def _clear(into: Path) -> None:
    """The manifest first: without it nothing there is taken for a model."""
    (into / model.MANIFEST).unlink(missing_ok=True)
    if into.exists():
        shutil.rmtree(into)


_INSTALLER = ModelInstall()


def installer() -> ModelInstall:
    return _INSTALLER
