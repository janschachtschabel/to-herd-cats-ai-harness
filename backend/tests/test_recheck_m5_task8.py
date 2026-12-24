"""Proofs of the re-check of M5 task 8 (RC8-n): each fails on 772a4bd."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = (ROOT / "Dockerfile.convert").read_text(encoding="utf-8")

# `LIBXML_REQUIRED_VERSION` of each release's configure.ac (github.com/GNOME/libxslt).
REQUIRED = {"1.1.43": (2, 6, 27), "1.1.44": (2, 15, 1), "1.1.45": (2, 15, 1)}
TRIXIE = (2, 9, 14)  # 2.12.7+dfsg+really2.9.14-2.1+deb13u3, CI run 51486575247


def test_libxslt_configures_against_the_libxml2_of_the_base_image() -> None:
    """RC8-1: "configure: error: Version 2.9.14 found. You need at least libxml2 2.15.1"."""
    found = re.search(r"/libxslt-([\d.]+)\.tar", DOCKERFILE)
    if found is None or "libxml2-dev" not in DOCKERFILE:
        return  # neither from GNOME's archive nor against Debian's libxml2
    assert REQUIRED.get(found[1], TRIXIE) <= TRIXIE, f"libxslt {found[1]}"


READING = """
import asyncio, sys
from pathlib import Path
from app.modules.conversion import docling_bounded as bounded
from scripts import convert_check
bounded.CHILD = "tests.support.docling_children"
limits = bounded.Limits(Path(sys.executable), Path("/models"), 30, 4096, True)
print(asyncio.run(convert_check.converted(Path(sys.argv[1]), "bericht.pdf", limits)))
"""


def test_the_check_runs_on_the_samples_as_the_action_mounts_them(tmp_path: Path) -> None:
    """RC8-2: the action mounts them read only, and the job's directory is made beside the
    file: `convert_check` ends with an OSError before the first conversion."""
    action = (ROOT / ".github/actions/convert-image/action.yml").read_text(encoding="utf-8")
    if "/samples:/samples:ro" not in action:
        return
    if os.geteuid() != 0:
        pytest.skip("mounts a directory read only, as root")
    (tmp_path / "bericht.pdf").write_bytes(b"%PDF-1.7\nx")
    mounted = 'mount --bind "$1" "$1" && mount -o remount,ro,bind "$1" && exec "$2" -c "$3" "$1"'
    ran = subprocess.run(
        ["unshare", "-m", "sh", "-c", mounted, "sh", str(tmp_path), sys.executable, READING],
        cwd=ROOT / "backend",
        capture_output=True,
        text=True,
        check=False,
    )
    assert "Read-only file system" not in ran.stderr and ran.returncode == 0, ran.stderr[-600:]


ROLE = """
import subprocess, sys
from app.modules.conversion import confinement
confinement.undumpable()
read = '''
from pathlib import Path
for path in Path("/proc").glob("[0-9]*/environ"):
    try:
        print(path.read_bytes().count(b"GEHEIM-RC8"))
    except OSError:
        pass
'''
ran = subprocess.run([sys.executable, "-c", read], capture_output=True, text=True, env={})
print("read by the child:", sum(map(int, ran.stdout.split())))
"""


def test_the_settings_are_closed_to_the_child_as_the_image_starts_the_role() -> None:
    """RC8-3: SECURITY.md closes them "on every kernel", but the image's first process is
    tini, which holds the same environment and stays dumpable (as does the health check's
    process, each ten seconds). Only Landlock closes those."""
    claim = "its environment and memory are closed to the child, on every kernel"
    security = " ".join((ROOT / "docs/SECURITY.md").read_text(encoding="utf-8").split())
    if claim not in security or "/usr/bin/tini" not in DOCKERFILE.rsplit("ENTRYPOINT", 1)[1]:
        return
    nobody = {"user": 65534, "group": 65534, "extra_groups": []} if os.geteuid() == 0 else {}
    first = "import subprocess, sys; sys.exit(subprocess.run(sys.argv[1:]).returncode)"  # as tini
    ran = subprocess.run(  # type: ignore[call-overload]
        [sys.executable, "-c", first, sys.executable, "-c", ROLE],
        cwd=ROOT / "backend",
        env={"PATH": os.environ["PATH"], "HERD_S3_SECRET_ACCESS_KEY": "GEHEIM-RC8"},
        capture_output=True,
        text=True,
        check=False,
        **nobody,
    )
    assert ran.stdout.strip() == "read by the child: 0", ran.stdout + ran.stderr
