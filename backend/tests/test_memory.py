"""What `core/memory.available` reads: the machine, the container's limit, or nothing."""

from pathlib import Path

import pytest

from app.core import memory

MIB = 1024 * 1024


@pytest.fixture
def files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(memory, "MEMINFO", tmp_path / "meminfo")
    monkeypatch.setattr(memory, "CGROUP", tmp_path)
    return tmp_path


def _container(files: Path, limit: str, used: int, cache: int) -> None:
    (files / "memory.max").write_text(limit + "\n")
    (files / "memory.current").write_text(f"{used}\n")
    (files / "memory.stat").write_text(f"anon 1\ninactive_file {cache}\n")


def test_unknown_without_either(files: Path) -> None:
    assert memory.available() is None


def test_the_smaller_of_machine_and_container(files: Path) -> None:
    (files / "meminfo").write_text("MemTotal: 8192000 kB\nMemAvailable:    4096000 kB\n")
    assert memory.available() == 4096000 * 1024
    _container(files, "max", 10, 0)
    assert memory.available() == 4096000 * 1024
    _container(files, str(1000 * MIB), 700 * MIB, 200 * MIB)  # its file cache can go
    assert memory.available() == 500 * MIB
    _container(files, str(100 * MIB), 700 * MIB, 0)
    assert memory.available() == 0


def _container_v1(files: Path, limit: int, used: int, cache: int) -> None:
    (files / "memory").mkdir(exist_ok=True)
    (files / "memory" / "memory.limit_in_bytes").write_text(f"{limit}\n")
    (files / "memory" / "memory.usage_in_bytes").write_text(f"{used}\n")
    (files / "memory" / "memory.stat").write_text(f"inactive_file 1\ntotal_inactive_file {cache}\n")


def test_a_limit_of_cgroup_v1_counts_too(files: Path) -> None:
    """Review 25.12.2026, A-1: older hosts (RHEL 8, Ubuntu 20.04)."""
    _container_v1(files, 9223372036854771712, 700 * MIB, 0)  # what it says without one
    assert memory.available() is None
    (files / "meminfo").write_text("MemAvailable:    4096000 kB\n")
    assert memory.available() == 4096000 * 1024
    _container_v1(files, 1000 * MIB, 700 * MIB, 200 * MIB)
    assert memory.available() == 500 * MIB
