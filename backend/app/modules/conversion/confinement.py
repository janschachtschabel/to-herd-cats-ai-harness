"""What keeps a file that took Docling's child over away from the rest of the container
(plan M5 rest, decision 13; review M5 task 8, RA8-4). The standard library alone (ctypes
on the C library): Docling's own environment holds none of the app's packages.

Parent and child are one user, so the user rules alone let the child read what the role
reads: its settings through `/proc`, mounted password files, every attachment.

- `undumpable()`, in the role at its start: `/proc/<role>/environ`, `mem` and the like are
  root's from then on, and no process of the same user may trace it. On every kernel, but
  for this process alone: the container's first process (tini) and the health check's
  hold the same environment and stay readable without Landlock (re-check RC8-3).
- `confine(...)`, in the child before it opens the file: Landlock (Linux 5.13 and later,
  where the container's seccomp profile lets it through, as Docker's and containerd's do).
  From then on the child and whatever it starts read `SYSTEM` and what they are given,
  write only their own directory, open no TCP connection and no TCP port (Linux 6.7),
  and signal no process outside (Linux 6.12). It cannot be taken back.
- Without Landlock `available()` is False, which the role says once at its start
  (`convert.landlock_missing`): the files the role may read, and its settings through
  those processes, stay readable for the child. Rules the kernel refuses end every child;
  the role tries them once at its start too (`convert.landlock_refused`)."""

import ctypes
import os
import sys
from collections.abc import Iterable
from contextlib import suppress
from pathlib import Path
from typing import Any

_PR_SET_DUMPABLE, _PR_SET_NO_NEW_PRIVS = 4, 38
# One number on every architecture (they came after the tables were unified).
_CREATE_RULESET, _ADD_RULE, _RESTRICT_SELF = 444, 445, 446
_VERSION = 1  # flag of `_CREATE_RULESET`: only say the ABI's version
_PATH_BENEATH = 1

# Access rights of files (linux/landlock.h).
_EXECUTE, _WRITE_FILE, _READ_FILE, _READ_DIR = 1 << 0, 1 << 1, 1 << 2, 1 << 3
_MAKE_CHAR, _MAKE_BLOCK = 1 << 6, 1 << 11
_FIRST = (1 << 13) - 1  # ABI 1: everything from `_EXECUTE` to making a symbolic link
_REFER, _TRUNCATE, _IOCTL_DEV = 1 << 13, 1 << 14, 1 << 15  # ABI 2, 3, 5
_OF_A_FILE = _EXECUTE | _WRITE_FILE | _READ_FILE | _TRUNCATE | _IOCTL_DEV
_READ = _READ_FILE | _READ_DIR
_TCP = 0b11  # ABI 4: bind and connect
_SCOPES = 0b11  # ABI 6: abstract UNIX sockets, signals

# What a program of the image needs besides its own files; none of it holds a secret.
SYSTEM = (
    *("/usr", "/lib", "/lib64", "/bin"),
    *("/etc/ld.so.cache", "/etc/localtime", "/etc/mime.types", "/etc/fonts", "/etc/passwd"),
    *("/proc/self", "/proc/cpuinfo", "/proc/meminfo", "/proc/stat", "/proc/filesystems"),
    *("/proc/sys/vm", "/sys/devices/system", "/dev/null", "/dev/urandom", "/dev/random"),
)


class _Ruleset(ctypes.Structure):
    _fields_ = [("fs", ctypes.c_uint64), ("net", ctypes.c_uint64), ("scoped", ctypes.c_uint64)]


class _PathBeneath(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("allowed", ctypes.c_uint64), ("parent", ctypes.c_int32)]


def _libc() -> ctypes.CDLL:
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    return libc


def _failed(what: str) -> OSError:
    return OSError(ctypes.get_errno(), what)


def prctl(option: int, value: Any) -> None:
    """`value`: a `c_ulong`, or where the kernel is to write its answer (`byref`)."""
    zero = ctypes.c_ulong(0)
    if _libc().prctl(option, value, zero, zero, zero) != 0:
        raise _failed("prctl")


def undumpable() -> None:
    """Nobody of the same user reads this process's `/proc` entries or traces it."""
    prctl(_PR_SET_DUMPABLE, ctypes.c_ulong(0))


def _abi() -> int:
    none, flag = ctypes.c_void_p(None), ctypes.c_uint32(_VERSION)
    return int(_libc().syscall(ctypes.c_long(_CREATE_RULESET), none, ctypes.c_size_t(0), flag))


def available() -> bool:
    """Whether this kernel, and the container's seccomp profile, know Landlock."""
    return sys.platform == "linux" and _abi() > 0


def _handled(abi: int) -> int:
    later = ((2, _REFER), (3, _TRUNCATE), (5, _IOCTL_DEV))
    return _FIRST | sum(right for since, right in later if abi >= since)


def _allow(libc: ctypes.CDLL, ruleset: int, path: Path, rights: int) -> None:
    with suppress(FileNotFoundError):  # a kernel or an image without it: nothing to allow
        beneath = os.open(path, os.O_PATH | os.O_CLOEXEC)
        try:
            if not path.is_dir():
                rights &= _OF_A_FILE
            rule = _PathBeneath(rights, beneath)
            call = (ctypes.c_long(_ADD_RULE), ctypes.c_int(ruleset), ctypes.c_int(_PATH_BENEATH))
            if libc.syscall(*call, ctypes.byref(rule), ctypes.c_uint32(0)) != 0:
                raise _failed("landlock_add_rule")
        finally:
            os.close(beneath)


def confine(*, programs: Iterable[Path], read: Iterable[Path], write: Path) -> bool:
    """From here on this process reads `SYSTEM`, `programs` (runs them too) and `read`, and
    writes only below `write`; False where the kernel has no Landlock (nothing changed).
    Before any other thread runs: it holds for the calling thread and what it starts."""
    if not available():
        return False
    libc, abi = _libc(), _abi()
    handled = _handled(abi)
    asked = _Ruleset(handled, _TCP if abi >= 4 else 0, _SCOPES if abi >= 6 else 0)
    size = ctypes.sizeof(asked) if abi >= 6 else 16 if abi >= 4 else 8
    call = (ctypes.c_long(_CREATE_RULESET), ctypes.byref(asked), ctypes.c_size_t(size))
    ruleset = int(libc.syscall(*call, ctypes.c_uint32(0)))
    if ruleset < 0:
        raise _failed("landlock_create_ruleset")
    try:
        for path in (*map(Path, SYSTEM), *programs):
            _allow(libc, ruleset, path, _READ | _EXECUTE)
        for path in read:
            _allow(libc, ruleset, path, _READ)
        _allow(libc, ruleset, Path("/dev/null"), (_READ | _WRITE_FILE | _TRUNCATE) & handled)
        _allow(libc, ruleset, write, handled & ~(_MAKE_CHAR | _MAKE_BLOCK | _EXECUTE))
        prctl(_PR_SET_NO_NEW_PRIVS, ctypes.c_ulong(1))
        if libc.syscall(ctypes.c_long(_RESTRICT_SELF), ctypes.c_int(ruleset), ctypes.c_uint32(0)):
            raise _failed("landlock_restrict_self")
    finally:
        os.close(ruleset)
    return True
