"""Collects every licence text of Docling's environment for the convert image.

    /app/convert/bin/python convert_licenses.py SUPPLIED OUT

Run by the interpreter of that environment (backend/convert), with the standard library
alone. For each installed distribution it copies every licence, notice, copying and
author file the wheel brought, also those deep in its data (`docling-parse`'s Adobe
CMaps), into `OUT/packages/<name>-<version>/`. The few wheels that carry none get the
text read in their source at that very release (`SUPPLIED`, the files lie in
backend/licenses/convert). A distribution with neither stops the build, also one that
brought only a list of its authors or a notice. `OUT/besides`
holds the texts of what is no Python package (`BESIDES`), `OUT/INDEX.txt` lists it all.
"""

import re
import shutil
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

_TEXT = re.compile(r"^(licen[sc]e|copying|copyright|notice|authors|thirdparty)", re.IGNORECASE)
# Beside a licence, never in its place: names and notices grant nothing (review RA8-18).
_NO_LICENCE = re.compile(r"^(authors|notice|thirdparty)", re.IGNORECASE)
_CODE = {".py", ".pyc", ".pyi", ".so", ".h", ".json"}

# Wheels without a text of their own, by release: read in the source at its tag.
SUPPLIED = {
    ("kernels", "0.19.3"): "Apache-2.0.txt",
    ("latex2mathml", "3.81.1"): "latex2mathml-MIT.txt",
    ("tokenizers", "0.23.3"): "Apache-2.0.txt",
    ("torchvision", "0.29.2+cpu"): "torchvision-BSD-3-Clause.txt",
}
# What the licences ask a product to say (FreeType's FTL, IJG's README).
ACKNOWLEDGEMENTS = (
    "Portions of this software are copyright (c) The FreeType Project (www.freetype.org)."
    " All rights reserved.",
    "This software is based in part on the work of the Independent JPEG Group.",
)


@dataclass(frozen=True, slots=True)
class Besides:
    name: str
    what: str
    texts: tuple[str, ...]


BESIDES = (
    Besides(
        "Tesseract",
        "5.5.6, Apache-2.0, built from source (Dockerfile.convert)",
        ("tesseract-Apache-2.0.txt",),
    ),
    Besides(
        "Leptonica",
        "1.87.0, BSD-2-Clause, built from source and linked into Tesseract",
        ("leptonica-BSD-2-Clause.txt",),
    ),
    Besides(
        "tessdata_fast",
        "4.1.0, Apache-2.0, Tesseract's language data (deu, eng, osd)",
        ("tessdata_fast-Apache-2.0.txt",),
    ),
    Besides(
        "libxslt",
        "with libexslt, MIT, Debian's source package of the image's release (its version in"
        " libxslt-SOURCE.txt), built without cryptography and linked into lxml. What lxml's"
        " LICENSES.txt says of PyPI's wheels (GNU libiconv, LGPL) is not so here: lxml is"
        " built from its sdist against Debian's libxml2 (MIT) and glibc",
        ("libxslt-MIT.txt",),
    ),
    Besides(
        "oneMKL",
        "Intel oneAPI Math Kernel Library, Intel Simplified Software License, linked into"
        " torch's x86-64 wheel, unmodified; no reverse engineering",
        ("onemkl-Intel-Simplified.txt", "onemkl-third-party-programs.txt"),
    ),
    Besides(
        "docling-project/docling-layout-heron",
        "at 8f39ad3c0b4c58e9c2d2c84a38465abf757272d8, Apache-2.0, a model fetched on"
        " deploying, not in the image",
        ("Apache-2.0.txt",),
    ),
    Besides(
        "docling-project/TableFormerV2",
        "at e41ba5da7ef69004f4b329168791c2987abf917c, Apache-2.0, a model fetched on"
        " deploying, not in the image",
        ("Apache-2.0.txt",),
    ),
)


def _own_texts(dist: metadata.Distribution) -> list[tuple[Path, Path]]:
    """(source, place below the package's folder) of each text the wheel brought."""
    found = []
    for file in dist.files or []:
        info = ".dist-info/licenses/" in str(file)
        if not info and (not _TEXT.match(file.name) or file.suffix.lower() in _CODE):
            continue
        source = Path(str(dist.locate_file(file)))
        if ".." in file.parts or not source.is_file():
            continue
        place = file.parts[1:] if file.parts[0].endswith(".dist-info") else file.parts
        found.append((source, Path(*place)))
    return found


def collect(installed: Iterable[metadata.Distribution], supplied: Path, out: Path) -> int:
    lines, missing = [], []
    for dist in sorted(installed, key=lambda d: d.metadata["Name"].lower()):
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        texts = _own_texts(dist)
        licensed = any(not _NO_LICENCE.match(source.name) for source, _ in texts)
        if not licensed and (text := SUPPLIED.get((name, dist.version))):
            texts, licensed = [*texts, (supplied / text, Path(text))], True
        if not licensed:
            missing.append(f"{name} {dist.version}")
            continue
        folder = out / "packages" / f"{name}-{dist.version}"
        for source, place in texts:
            (folder / place).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, folder / place)
        lines.append(f"{name} {dist.version}: {len(texts)} text(s) in packages/{folder.name}/")
    if missing:
        raise SystemExit("no licence text for: " + ", ".join(missing))
    (out / "besides").mkdir(parents=True, exist_ok=True)
    for besides in BESIDES:
        for text in besides.texts:
            shutil.copyfile(supplied / text, out / "besides" / text)
        lines.append(f"{besides.name} {besides.what}: besides/{', besides/'.join(besides.texts)}")
    (out / "INDEX.txt").write_text(
        "Licences of what the convert image adds to the product (Docling's environment).\n\n"
        + "\n".join(ACKNOWLEDGEMENTS)
        + "\n\n"
        + "\n".join(lines)
        + "\n",
        encoding="utf-8",
    )
    return len(lines)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    count = collect(metadata.distributions(), Path(argv[1]), Path(argv[2]))
    print(f"licences: {count} entries in {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
