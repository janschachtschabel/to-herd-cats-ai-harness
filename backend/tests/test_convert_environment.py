"""Docling's own locked environment (`backend/convert`, plan M5 rest task 8): what must
never come in with it. Its licences are `scripts/check_licenses.py convert`."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[1]
CONVERT = ROOT / "convert"
# Wheels that bundle LGPL libraries (FFmpeg, libquadmath), or GPU runtimes under terms
# of their own; setuptools bundles autocommand (LGPL).
REFUSED = re.compile(
    r"opencv.*|scipy|scikit.*|onnxruntime.*|rapidocr.*|easyocr|tesserocr|setuptools|nvidia.*|cuda.*|triton"
)
PIN = re.compile(r"^(torch|torchvision)==([0-9.]+)\+cpu\b")


def _locked(path: Path) -> dict[str, str]:
    packages = tomllib.loads(path.read_text(encoding="utf-8"))["package"]
    return {p["name"]: p.get("version", "") for p in packages}


def test_the_lock_holds_docling_and_none_of_the_refused() -> None:
    locked = _locked(CONVERT / "uv.lock")
    assert {"docling-slim", "docling-parse", "docling-ibm-models", "transformers"} <= set(locked)
    assert not [name for name in locked if REFUSED.fullmatch(name)]
    assert not {"torch", "torchvision"} & set(locked)  # `torch-cpu.txt`, never from PyPI


def test_torch_comes_from_the_cpu_index_alone_with_hashes() -> None:
    lines = [
        line
        for line in (CONVERT / "torch-cpu.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    pinned = {m[1] for line in lines if (m := PIN.match(line))}
    assert pinned == {"torch", "torchvision"}
    hashes = [line for line in lines if not PIN.match(line)]
    assert len(hashes) == 4  # x86_64 and aarch64 of each
    assert all(re.fullmatch(r"\s+--hash=sha256:[0-9a-f]{64}( \\)?", line) for line in hashes)


def test_the_apps_own_lock_knows_nothing_of_docling() -> None:
    locked = _locked(ROOT / "uv.lock")
    assert not [name for name in locked if name.startswith(("docling", "torch", "transformers"))]
