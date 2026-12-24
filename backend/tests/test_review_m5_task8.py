"""Proofs of the review of M5 task 8 (RA8-n): each fails on the reviewed code."""

import re
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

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
