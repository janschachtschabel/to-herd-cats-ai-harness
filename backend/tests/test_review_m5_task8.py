"""Proofs of the review of M5 task 8 (RA8-n): each fails on the reviewed code."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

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
