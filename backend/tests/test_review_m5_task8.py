"""Proofs of the review of M5 task 8 (RA8-n): each fails on the reviewed code."""

import asyncio
import os
import re
import shutil
import subprocess
import sys
import tempfile
from importlib import metadata
from pathlib import Path

import pytest
import yaml

from app.modules.conversion import docling_bounded
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.docling_bounded import PDF, Limits, convert_docling
from scripts import check_licenses

ROOT = Path(__file__).resolve().parents[2]


def test_the_image_build_really_installs_torch(tmp_path: Path) -> None:
    """RA8-1: `uv pip install` obeys `[tool.uv] override-dependencies` of the pyproject in
    its working directory, which takes torch out: the step installs nothing and exits 0.
    The Dockerfile's own command, dry and offline, beside the files it runs beside."""
    text = (ROOT / "Dockerfile.convert").read_text(encoding="utf-8")
    steps = re.findall(r"^RUN ((?:.*\\\n)*.*)$", text, re.M)
    [install] = [step for step in steps if "torch-cpu.txt" in step]
    for name in ("pyproject.toml", "uv.lock", "torch-cpu.txt"):
        shutil.copy(ROOT / "backend/convert" / name, tmp_path / name)
    command = (
        install.replace("/app/convert/bin/python", sys.executable)
        .replace("/src", str(tmp_path))
        .replace("uv pip install", "uv pip install --dry-run --offline")
    )
    ran = subprocess.run(  # noqa: S603
        ["/bin/sh", "-c", command], cwd=tmp_path, capture_output=True, text=True, check=False
    )
    said = ran.stdout + ran.stderr
    assert "torch" in said, f"exit {ran.returncode}, torch is not even looked for: {said}"


def _installed(site: Path, name: str, version: str, text: str) -> None:
    info = site / f"{name}-{version}.dist-info"
    (info / "licenses").mkdir(parents=True)
    (info / "licenses/LICENSES.txt").write_text(text)
    (info / "METADATA").write_text(
        f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\nLicense-Expression: MIT\n"
    )
    (info / "RECORD").write_text(f"{info.name}/METADATA,,\n{info.name}/licenses/LICENSES.txt,,\n")


def test_the_licence_gate_refuses_an_environment_without_torch(tmp_path: Path) -> None:
    """RA8-2: it judges only what happens to be installed: with torch and torchvision
    missing (RA8-1) CI said "76 runtime packages checked, 0 not allowed"."""
    _installed(tmp_path, "docling", "1", "MIT")
    _, problems = check_licenses.check_convert(metadata.distributions(path=[str(tmp_path)]))
    assert {name.split("==")[0] for name, _ in problems} >= {"torch", "torchvision"}


def test_the_licence_gate_sees_what_a_wheel_says_it_carries(tmp_path: Path) -> None:
    """RA8-3: lxml's wheel (BSD-3-Clause by its metadata) links GNU libiconv and says so in
    `licenses/LICENSES.txt`; nothing judged that text, so an LGPL library is in the image
    unnamed. (An exception for it, if the owner allows one, names lxml, not this package.)"""
    _installed(tmp_path, "bundler", "1", "iconv: LGPL 2.1\nzlib: zlib\n")
    _, problems = check_licenses.check_convert(metadata.distributions(path=[str(tmp_path)]))
    assert "bundler==1" in {name for name, _ in problems}


DRIVER = """
import asyncio, sys
from pathlib import Path
from app.modules.conversion import docling_bounded as bounded
bounded.CHILD = "tests.support.docling_hostile"
limits = bounded.Limits(Path(sys.executable), Path("/models"), 30, 4096, True)
print(asyncio.run(bounded.convert_docling(Path(sys.argv[1]), bounded.PDF, limits)).text)
"""


def test_a_file_that_took_the_child_over_cannot_read_the_roles_secrets() -> None:
    """RA8-4: parent and child are one user, so the child reads the settings its own
    environment leaves out from `/proc/<parent>/environ` (S3 keys, a database URL). Run
    without root, as in the image: root may read any process."""
    nobody = {"user": 65534, "group": 65534, "extra_groups": []} if os.geteuid() == 0 else {}
    with tempfile.TemporaryDirectory(dir="/tmp") as spool:  # noqa: S108
        path = Path(spool) / "file"
        path.write_bytes(b"%PDF-1.7\nparent")
        Path(spool).chmod(0o777)
        ran = subprocess.run(  # noqa: S603
            [sys.executable, "-c", DRIVER, str(path)],
            cwd=ROOT / "backend",
            env={"PATH": os.environ["PATH"], "HERD_S3_SECRET_ACCESS_KEY": "GEHEIM-S3"},
            capture_output=True,
            text=True,
            check=False,
            **nobody,  # type: ignore[arg-type]
        )
    assert ran.returncode == 0, ran.stderr
    assert "GEHEIM-S3" not in ran.stdout


def test_in_compose_the_converting_container_has_no_way_out() -> None:
    """RA8-5: docs/WIKI.md promises the child no way to the network and decision 13 none
    while it runs; `convert` sits in the default network, which reaches the internet."""
    path = ROOT / "deploy/compose/compose.convert.yml"
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    used = document["services"]["convert"].get("networks") or ["default"]
    networks = document.get("networks") or {}
    assert [name for name in used if not (networks.get(name) or {}).get("internal")] == []


def _alive(pid: int) -> bool:
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except FileNotFoundError:
        return False
    return state != "Z"


async def test_what_a_dead_child_started_ends_with_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RA8-6: only a child still running has its process group killed: one that died by
    itself (out of memory, a crash) leaves its `tesseract` behind, which has no time limit
    and runs beside the next file."""
    monkeypatch.setattr(docling_bounded, "CHILD", "tests.support.docling_hostile")
    said = tmp_path / "pid"
    path = tmp_path / "file"
    path.write_bytes(b"%PDF-1.7\ndies " + str(said).encode())
    with pytest.raises(TooCostly):
        await convert_docling(path, PDF, Limits(Path(sys.executable), tmp_path, 30, 4096, True))
    pid = int(said.read_text())
    try:
        for _ in range(30):
            if not _alive(pid):
                break
            await asyncio.sleep(0.1)
        assert not _alive(pid)
    finally:
        if _alive(pid):
            os.kill(pid, 9)
