"""Reading a mail, or writing out one of its attachments, under hard limits (plan M11
decision 13): `mime/reading.read` and its prepass's counted caps are the first
bound; this runs them in a child process (`mime_child.py`) under a CPU-time limit
(`HERD_MAIL_PARSE_CPU_SECONDS`) and an address-space limit besides, as
`calendars/ical_bounded.py` does for calendar files.

- The caller holds no transaction and no pooled connection meanwhile; at most
  `PARSE_SLOTS` children run per process and event loop, `PARSE_QUEUE` more callers
  wait at most `WAIT_SECONDS` (`core/slot_gate.py`), else 429 `mail.busy`.
- The child gets an environment without the process's settings (only `PATH` and
  `LC_ALL`: no `HERD_*` value, no secret) and answers JSON (`mime/transport.py`).
- An attachment's bytes never travel through that answer: the child reads the
  spooled mail from its file and writes the decoded part into a new file of the
  caller's choosing, at most `HERD_MAIL_MAX_BYTES` (`RLIMIT_FSIZE` besides).
- A child that is killed (CPU time), runs out of memory, exits otherwise than 0,
  runs past its wall time or answers what `transport` refuses: `MailTooCostly`
  (422 `mail.too_costly`), and nothing of it is kept. Only the outcome is logged
  (`mail.parse_failed` with the exit status), never a byte of the mail (I1).
"""

import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Protocol
from weakref import WeakKeyDictionary

from app.core.errors import NotFound, RateLimited, ValidationFailed
from app.core.slot_gate import SlotGate
from app.modules.mail.mime import problems, transport
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime.reading import ReadMail

logger = logging.getLogger(__name__)

CHILD = "app.modules.mail.mime_child"
MEMORY_BYTES = 1024 * 1024 * 1024  # the child's address space
PARSE_SLOTS = 2
PARSE_QUEUE = 8
WAIT_SECONDS = 10.0
# The directory `app` is imported from (the child runs `-m` with it as its first path).
_ROOT = Path(__file__).resolve().parents[3]


class MailSettingsLike(Protocol):
    mail_max_bytes: int
    mail_parse_cpu_seconds: int


class MailTooCostly(ValidationFailed):
    """The mail takes more than its reader may spend (or holds what it refuses)."""

    code = problems.TOO_COSTLY

    def __init__(self, code: str = problems.TOO_COSTLY) -> None:
        super().__init__("The mail takes more than its reader may spend", code=code)


class AttachmentMissing(NotFound):
    code = problems.ATTACHMENT_MISSING

    def __init__(self) -> None:
        super().__init__("No such attachment")


class MailBusy(RateLimited):
    """Every reader slot is taken and the queue is full, or the wait was too long."""

    code = "mail.busy"
    retry_after = 5

    def __init__(self) -> None:
        super().__init__("Other mails are being read; try again in a moment")


_GATES: "WeakKeyDictionary[asyncio.AbstractEventLoop, SlotGate]" = WeakKeyDictionary()


def parsing() -> SlotGate:
    loop = asyncio.get_running_loop()
    gate = _GATES.get(loop)
    if gate is None:
        gate = _GATES[loop] = SlotGate(PARSE_SLOTS, PARSE_QUEUE, WAIT_SECONDS, busy=MailBusy)
    return gate


def _environment() -> dict[str, str]:
    return {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C.UTF-8"}


async def _end(child: asyncio.subprocess.Process) -> None:
    if child.returncode is None:
        child.kill()
        await child.wait()


def _failed(returncode: int | None) -> MailTooCostly:
    logger.warning("mail.parse_failed", extra={"returncode": returncode})
    return MailTooCostly()


async def _run(args: list[str], data: bytes, cpu_seconds: int) -> bytes:
    """The child's answer on stdout, under the gate and the limits."""
    wall_seconds = cpu_seconds * 3 + 10  # a child that waits (it never should) ends too
    async with parsing().slot():
        child = await asyncio.create_subprocess_exec(
            sys.executable,
            "-E",
            "-s",
            "-m",
            CHILD,
            *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            cwd=_ROOT,
            env=_environment(),
        )
        try:
            async with asyncio.timeout(wall_seconds):
                answer, _ = await child.communicate(data)
        except TimeoutError:
            await _end(child)
            raise _failed(child.returncode) from None
        except BaseException:  # the caller went away: the child is never left running
            await _end(child)
            raise
    if child.returncode != 0:
        raise _failed(child.returncode)
    return answer


async def read_bounded(
    raw: bytes,
    settings: MailSettingsLike,
    *,
    complete: bool,
    memory_bytes: int = MEMORY_BYTES,
) -> ReadMail:
    """`reading.read(raw, complete=)` in a child under the limits."""
    cpu = settings.mail_parse_cpu_seconds
    args = ["read", str(cpu), str(memory_bytes), "1" if complete else "0"]
    answer = await _run(args, raw, cpu)
    try:
        return transport.loads(answer)
    except transport.TransportError:
        raise _failed(0) from None


async def attachment_bounded(
    raw_path: Path,
    index: int,
    out_path: Path,
    settings: MailSettingsLike,
    *,
    memory_bytes: int = MEMORY_BYTES,
) -> AttachmentInfo:
    """Attachment `index` of the mail spooled at `raw_path`, decoded by the child into
    the new file `out_path` (which must not exist yet)."""
    _require_new(out_path)
    cpu, cap = settings.mail_parse_cpu_seconds, settings.mail_max_bytes
    args = ["attachment", str(cpu), str(memory_bytes), str(index), str(cap)]
    try:
        answer = await _run([*args, str(raw_path), str(out_path)], b"", cpu)
        return _written(answer, index, out_path)
    except BaseException:  # nothing of a failed child stays behind
        _discard(out_path)
        raise


def _require_new(path: Path) -> None:
    if path.exists() or path.is_symlink():
        raise ValueError("the attachment's file must be new")


def _discard(path: Path) -> None:
    path.unlink(missing_ok=True)


def _written(answer: bytes, index: int, out_path: Path) -> AttachmentInfo:
    try:
        found = transport.load_attachment(answer)
    except transport.TransportError:
        raise _failed(0) from None
    if found == problems.ATTACHMENT_MISSING:
        raise AttachmentMissing()
    if isinstance(found, str):
        raise MailTooCostly(found)
    if found.index != index or not out_path.is_file() or out_path.stat().st_size != found.size:
        raise _failed(0)
    return found
