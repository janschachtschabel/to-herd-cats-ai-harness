"""What holds a file in that took Docling's child over (review M5 task 8, RA8-4, RA8-17):
the settings of the role out of reach on every kernel, and with Landlock nothing read,
written or reached but what the child was given. Each case is a process of its own: what
`confine` takes away is gone for good."""

import os
import resource
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from app.modules.conversion import confinement, docling_child

ROOT = Path(__file__).resolve().parents[1]
landlock = pytest.mark.skipif(not confinement.available(), reason="a kernel without Landlock")

INSIDE = """
import os, socket, subprocess, sys
from pathlib import Path
from app.modules.conversion import confinement
base = Path(sys.argv[1])
held = confinement.confine(
    programs=[Path(sys.prefix), Path(sys.base_prefix), Path.cwd() / "app"],
    read=[base / "models", base / "file"], write=base / "job")
def refused(what):
    try:
        what()
    except PermissionError:
        return True
    return False
"""


@pytest.fixture
def base(tmp_path: Path) -> Path:
    for name in ("models", "job", "data"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "x").write_text(name)
    (tmp_path / "file").write_text("Datei")
    (tmp_path / "db_owner_password").write_text("geheim")
    return tmp_path


def _inside(base: Path, code: str) -> str:
    ran = subprocess.run(
        [sys.executable, "-c", INSIDE + code, str(base)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
    return ran.stdout.strip()


@landlock
def test_it_reads_what_it_is_given_and_nothing_else(base: Path) -> None:
    said = _inside(
        base,
        """
print(held, (base / "file").read_text(), (base / "models/x").read_text(),
      [refused(what) for what in (
          (base / "db_owner_password").read_text, (base / "data/x").read_text,
          lambda: os.listdir(base / "data"), lambda: os.listdir("/etc"),
          Path("/etc/hosts").read_text, Path(f"/proc/{os.getppid()}/environ").read_bytes)])
""",
    )
    assert said == f"True Datei models {[True] * 6}"


@landlock
def test_it_writes_only_its_own_directory(base: Path) -> None:
    said = _inside(
        base,
        """
(base / "job/new").write_text("1"); (base / "job/dir").mkdir(); (base / "job/new").unlink()
Path("/dev/null").write_text("1")
print([refused(what) for what in (
    lambda: (base / "file").write_text("2"), lambda: (base / "models/x").write_text("2"),
    lambda: (base / "data/new").write_text("2"), (base / "models/x").unlink,
    lambda: os.truncate(base / "file", 0))])
""",
    )
    assert said == str([True] * 5)
    assert (base / "file").read_text() == "Datei"


@landlock
def test_what_it_starts_is_held_as_it_is(base: Path) -> None:
    said = _inside(
        base,
        """
ran = subprocess.run(["cat", str(base / "file"), str(base / "db_owner_password")],
                     capture_output=True, text=True)
print(ran.stdout, ran.returncode)
""",
    )
    assert said == "Datei 1"


@pytest.mark.skipif(confinement._abi() < 4, reason="a kernel without Landlock's TCP rules")
def test_it_reaches_no_address_not_even_the_database(base: Path) -> None:
    with socket.create_server(("127.0.0.1", 0)) as server:
        said = _inside(
            base,
            f"""
print(refused(lambda: socket.create_connection(("127.0.0.1", {server.getsockname()[1]}), 5)),
      refused(lambda: socket.create_server(("127.0.0.1", 0))))
""",
        )
    assert said == "True True"


def test_a_kernel_without_landlock_changes_nothing(base: Path) -> None:
    said = _inside(
        base,
        """
confinement._abi = lambda: -1
print(confinement.available(), confinement.confine(programs=[], read=[], write=base / "job"))
""",
    )
    assert said == "False False"


ROLE = """
import subprocess, sys
from app.modules.conversion import confinement
if sys.argv[1] == "closed":
    confinement.undumpable()
read = "import os; print(open(f'/proc/{os.getppid()}/environ').read())"
ran = subprocess.run([sys.executable, "-c", read], capture_output=True, text=True, env={})
print(ran.stdout + ran.stderr)
"""


def test_the_settings_are_out_of_reach_on_every_kernel() -> None:
    """`undumpable` alone: another process of the same user, held in by nothing."""
    nobody = {"user": 65534, "group": 65534, "extra_groups": []} if os.geteuid() == 0 else {}

    def said(how: str) -> str:
        return subprocess.run(  # type: ignore[call-overload,no-any-return]
            [sys.executable, "-c", ROLE, how],
            cwd=ROOT,
            env={"PATH": os.environ["PATH"], "HERD_S3_SECRET_ACCESS_KEY": "GEHEIM"},
            capture_output=True,
            text=True,
            check=True,
            **nobody,
        ).stdout

    assert "GEHEIM" in said("open")  # what the review read
    assert "GEHEIM" not in said("closed") and "PermissionError" in said("closed")


def test_the_child_limits_what_it_takes_before_it_reads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Review RA8-17: no file of a job fills the disk or the memory `/tmp` is."""
    limits: dict[int, tuple[int, int]] = {}
    monkeypatch.setattr(resource, "setrlimit", lambda what, how: limits.update({what: how}))
    confined: dict[str, object] = {}
    monkeypatch.setattr(confinement, "confine", lambda **given: confined.update(given))
    job = tmp_path / "job"
    job.mkdir()
    (tmp_path / "spooled").write_bytes(b"x")
    (job / "datei.pdf").symlink_to(tmp_path / "spooled")
    docling_child._hold_in(1024, tmp_path / "models", job / "datei.pdf")
    size = docling_child.MAX_FILE_BYTES
    assert limits == {resource.RLIMIT_AS: (1024, 1024), resource.RLIMIT_FSIZE: (size, size)}
    assert size == 256 * 1024 * 1024
    assert confined["write"] == job
    assert confined["read"] == [tmp_path / "models", tmp_path / "spooled"]
