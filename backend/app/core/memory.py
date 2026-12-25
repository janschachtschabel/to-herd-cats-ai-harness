"""How much memory this process may still take, before something large is loaded: what
the machine has to give (`MemAvailable`) and what its container's limit leaves (cgroup
v2, reclaimable file cache not counted as used), the smaller of both. None where neither
can be read (not Linux): the caller then goes on without the check."""

from pathlib import Path

MEMINFO = Path("/proc/meminfo")
CGROUP = Path("/sys/fs/cgroup")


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


def _container() -> int | None:
    try:
        limit = int((CGROUP / "memory.max").read_text(encoding="ascii"))  # "max": ValueError
        used = int((CGROUP / "memory.current").read_text(encoding="ascii"))
        cache = _fields(CGROUP / "memory.stat").get("inactive_file", 0)
    except (OSError, ValueError):
        return None
    return max(limit - max(used - cache, 0), 0)


def available() -> int | None:
    """Bytes, or None when unknown."""
    known = [value for value in (_machine(), _container()) if value is not None]
    return min(known, default=None)
