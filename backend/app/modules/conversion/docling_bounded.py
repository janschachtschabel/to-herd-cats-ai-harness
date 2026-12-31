"""Converting one PDF or Office file with Docling under hard limits (plan M5 rest,
decision 13, task 8): the role `convert` runs `docling_child.py` with the interpreter of
Docling's own environment (`HERD_CONVERT_DOCLING_PYTHON`), one child per file.

- An Office file is judged by its archive's directory first (`office_limits`: 5,000
  entries, 200 MiB unpacked): beyond, `TooLarge`, and no child starts. The child itself
  says `TooLarge` for more than 200 pages, slides or sheets (`docling_child.TOO_LARGE`).
- The wall time (`HERD_CONVERT_DOCLING_SECONDS`) ends the child's whole process group,
  `tesseract` included, as does every other end of the child, and in the role also what
  left that group (`leftovers.py`); the address space
  (`HERD_CONVERT_DOCLING_MEMORY_MB`) is limited in the child before it reads a byte.
- The child's environment holds nothing of the process's settings and no proxy:
  `PATH`, `LC_ALL`, a `TESSDATA_PREFIX` if one is set, Hugging Face's offline switches,
  one or two heap arenas (glibc reserves address space for each) and a directory of the
  job's own (beside the spooled file) as `HOME` and `TMPDIR`, removed whatever
  happened. There the file has a name that says its type (Docling asks it), as a link.
  What else the child may reach: `confinement.py`.
- Whatever else ends the child without a readable answer is `bounded.TooCostly`, logged
  as `conversion.child_failed` with the exit status alone (U1).
- No gate: the role's loop converts one file at a time, and nobody else calls this. The
  caller holds no transaction and no pooled connection meanwhile (U4)."""

import asyncio
import os
import shutil
import signal
import subprocess
import tempfile
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from app.modules.conversion import leftovers, office_limits, texts, transport
from app.modules.conversion.bounded import (
    ROOT,
    TooCostly,
    answer_bytes,
    child_failed,
    read_answer,
)
from app.modules.conversion.docling_child import PDF, TOO_LARGE, TRY
from app.modules.conversion.lanes import DOCUMENT_TYPES
from app.modules.conversion.texts import Markdown

CHILD = "app.modules.conversion.docling_child"
TRY_SECONDS = 60
_SPOOL = "herd-convert"  # the role's own directory in its temporary one
_SUFFIXES = {
    "wordprocessingml.document": ".docx",
    "spreadsheetml.sheet": ".xlsx",
    "presentationml.presentation": ".pptx",
}


class TooLarge(Exception):
    """More pages, entries or unpacked bytes than Docling may take."""


@dataclass(frozen=True, slots=True)
class Limits:
    python: Path  # the interpreter of Docling's environment
    models: Path
    seconds: int
    memory_mb: int
    ocr: bool


def _suffix(mime: str) -> str:
    return ".pdf" if mime in (PDF, TRY) else _SUFFIXES[mime.rsplit("officedocument.", 1)[-1]]


def _environment(job: Path) -> dict[str, str]:
    given = {
        "PATH": os.environ.get("PATH", os.defpath),
        "LC_ALL": "C.UTF-8",
        "HOME": str(job),
        "TMPDIR": str(job),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "MALLOC_ARENA_MAX": "2",
    }
    if tessdata := os.environ.get("TESSDATA_PREFIX"):
        given["TESSDATA_PREFIX"] = tessdata
    return given


def _check_office(path: Path) -> None:
    with path.open("rb") as file:
        office_limits.check(file)


def spool() -> Path:
    """Where the role `convert` puts the file it converts, and the job's directory beside."""
    return Path(tempfile.gettempdir()) / _SPOOL


def clear_spool() -> None:
    """At the role's start: whatever one that was killed left in its own directory (an
    `emptyDir` outlives the container, review RA8-12)."""
    shutil.rmtree(spool(), ignore_errors=True)


def _job(path: Path, mime: str) -> Path:
    """The job's own directory, holding a link to the file named after its type."""
    job = Path(tempfile.mkdtemp(prefix="docling-", dir=path.parent))
    (job / f"datei{_suffix(mime)}").symlink_to(path.absolute())
    return job


async def _end(child: asyncio.subprocess.Process, known: set[int]) -> None:
    """The child and whatever it started, also what outlived it (review RA8-6)."""
    with suppress(ProcessLookupError):  # nobody of the group is left
        os.killpg(child.pid, signal.SIGKILL)  # its own group: `start_new_session`
    if child.returncode is None:
        await child.wait()
    await leftovers.end(known)


def _command(limits: Limits, args: list[str]) -> list[str]:
    return [str(limits.python), "-E", "-s", "-m", CHILD, *args]


def _arguments(limits: Limits, max_chars: int, mime: str, path: Path) -> list[str]:
    memory, ocr = str(limits.memory_mb * 1024 * 1024), "1" if limits.ocr else "0"
    return [memory, str(max_chars), ocr, str(limits.models), mime, str(path)]


def run_once(
    path: Path, mime: str, limits: Limits, *, stderr: int = subprocess.DEVNULL, seconds: int = 0
) -> subprocess.CompletedProcess[bytes] | None:
    """A child held in as any other, its answer thrown away: None if none ran or in time."""
    job = _job(path, mime)
    try:
        return subprocess.run(  # noqa: S603
            _command(limits, _arguments(limits, 0, mime, job / f"datei{_suffix(mime)}")),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=stderr,
            cwd=ROOT,
            env=_environment(job),
            timeout=seconds or limits.seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        shutil.rmtree(job, ignore_errors=True)


def held_in(limits: Limits) -> bool:
    """Whether a child starts under its limits and rules at all: one that reads no file,
    at the role's start (re-check RC8-9)."""
    spool().mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=spool()) as empty:
        ran = run_once(Path(empty.name), TRY, limits, seconds=TRY_SECONDS)
    return ran is not None and ran.returncode == 0


async def _run(args: list[str], job: Path, limits: Limits, limit: int) -> bytes:
    known = leftovers.children()
    try:
        child = await asyncio.create_subprocess_exec(
            *_command(limits, args),
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            cwd=ROOT,
            env=_environment(job),
            start_new_session=True,
        )
    except OSError:
        raise child_failed(None) from None
    assert child.stdout is not None
    answer = None
    try:
        async with asyncio.timeout(limits.seconds):
            answer = await read_answer(child.stdout, limit)
            await child.wait()
    except (TimeoutError, TooCostly):
        answer = None
    finally:  # an answer, a child that died, a caller that went away: nothing runs on
        await _end(child, known)
    if answer is not None and child.returncode == TOO_LARGE:
        raise TooLarge
    if answer is None or child.returncode != 0:
        raise child_failed(child.returncode)
    return answer


async def convert_docling(
    path: Path, mime: str, limits: Limits, *, max_chars: int = texts.MAX_CHARS
) -> Markdown:
    """The file at `path` (spooled, at most `HERD_CONVERT_DOCLING_MAX_BYTES`) as Markdown
    of at most `max_chars` characters. An `OSError` of the spool is the caller's."""
    if mime not in DOCUMENT_TYPES:
        raise ValueError("no type of Docling's lane")
    if mime != PDF:
        try:
            await asyncio.to_thread(_check_office, path)
        except office_limits.TooLarge:
            raise TooLarge from None
        except office_limits.Unreadable:
            raise child_failed(None) from None
    job = await asyncio.to_thread(_job, path, mime)
    try:
        args = _arguments(limits, max_chars, mime, job / f"datei{_suffix(mime)}")
        answer = await _run(args, job, limits, answer_bytes(max_chars))
    finally:
        await asyncio.shield(asyncio.to_thread(shutil.rmtree, job, ignore_errors=True))
    try:
        return transport.load(answer, max_chars=max_chars)
    except transport.TransportError:
        raise child_failed(0) from None
