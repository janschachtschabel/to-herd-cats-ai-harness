"""How much memory this process may still take, before something large is loaded: what
the machine has to give (`MemAvailable`) and what its container's limit leaves (cgroup
v2, else v1 as on older hosts; reclaimable file cache not counted as used), the smaller
of both. None where neither
can be read (not Linux): the caller then goes on without the check."""

from pathlib import Path

MEMINFO = Path("/proc/meminfo")
CGROUP = Path("/sys/fs/cgroup")
UNLIMITED = 1 << 60  # cgroup v1 names no limit by a number near 2^63


def _fields(path: Path) -> dict[str, int]:
    """`name value …` lines, `:` after the name or not."""
    found = {}
    for line in path.read_text(encoding="ascii").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            found[parts[0].rstrip(":")] = int(parts[1])
    return found


def _machine() -> int | None:
    try:
        return _fields(MEMINFO)["MemAvailable"] * 1024
    except (OSError, KeyError, ValueError):
        return None


def _left(group: Path, limited: str, taken: str, reclaimable: str) -> int | None:
    try:
        limit = int((group / limited).read_text(encoding="ascii"))  # "max": ValueError
        used = int((group / taken).read_text(encoding="ascii"))
        cache = _fields(group / "memory.stat").get(reclaimable, 0)
    except (OSError, ValueError):
        return None
    return None if limit >= UNLIMITED else max(limit - max(used - cache, 0), 0)


def _container() -> int | None:
    if (CGROUP / "memory.max").exists():
        return _left(CGROUP, "memory.max", "memory.current", "inactive_file")
    v1 = ("memory.limit_in_bytes", "memory.usage_in_bytes", "total_inactive_file")
    return _left(CGROUP / "memory", *v1)


def available() -> int | None:
    """Bytes, or None when unknown."""
    known = [value for value in (_machine(), _container()) if value is not None]
    return min(known, default=None)
