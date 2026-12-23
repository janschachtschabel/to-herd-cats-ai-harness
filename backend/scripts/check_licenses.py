"""License gate: every runtime dependency must carry an allowed license.

    uv export --frozen --no-dev --no-hashes --no-emit-project > runtime.txt
    uv run python scripts/check_licenses.py python runtime.txt
    uv run python scripts/check_licenses.py npm ../frontend/package-lock.json
    /path/to/convert/bin/python scripts/check_licenses.py convert

Python packages are looked up in the running environment (License-Expression, then
License, then the trove classifiers); npm packages come from the lock file, dev-only
packages left out. `convert` judges every distribution installed beside the interpreter
that runs it, Docling's own environment (backend/convert, the image of the role
`convert` alone), by `ALLOWED_CONVERT`. Exit code 1 lists every package whose license is not allowed.
"""

import json
import re
import sys
from collections.abc import Iterable, Iterator
from email.message import Message
from importlib import metadata
from pathlib import Path

# CLAUDE.md "Dependencies"; spec decision E2.
ALLOWED = frozenset(
    {
        "MIT",
        "MIT-0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "0BSD",
        "Apache-2.0",
        "ISC",
        "PostgreSQL",
        "PSF-2.0",
        "Python-2.0",
        "MPL-2.0",
        "Unlicense",
        "OFL-1.1",
        "BlueOak-1.0.0",
        "CC0-1.0",
        "Zlib",
    }
)
# Docling's environment in the convert image (backend/convert), nothing else: allowed by
# the owner on 23 December 2026 for that image, whose /app/licenses/convert carries every
# text (scripts/convert_licenses.py). MIT-CMU: Pillow; BSL-1.0: parts of torch.
ALLOWED_CONVERT = ALLOWED | {"MIT-CMU", "BSL-1.0"}

# Free text seen in `License:` fields and trove classifiers, mapped to SPDX ids.
ALIASES = {
    "mit license": "MIT",
    "3-clause bsd license": "BSD-3-Clause",
    "bsd license": "BSD-3-Clause",
    "apache software license": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache 2.0": "Apache-2.0",
    "isc license (iscl)": "ISC",
    "isc license": "ISC",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
    "the unlicense (unlicense)": "Unlicense",
    "python software foundation license": "PSF-2.0",
    "postgresql license": "PostgreSQL",
    "gnu general public license v2 (gplv2)": "GPL-2.0-only",
    "gnu general public license v3 (gplv3)": "GPL-3.0-only",
    "gnu lesser general public license v3 (lgplv3)": "LGPL-3.0-only",
}
# Releases whose metadata names no license, read by hand in their source: this version
# only, so the next one is read again.
READ_IN_SOURCE = {
    # LICENSE of github.com/huggingface/tokenizers at v1.0.0
    ("tokenizers", "1.0.0"): "Apache-2.0",
}
# The same for Docling's environment, where metadata says no more than "BSD" or "Apache".
# Each text was read in the wheel or, where that has none, in the source at that release.
READ_IN_SOURCE_CONVERT = {
    ("accelerate", "1.16.0"): "Apache-2.0",
    ("defusedxml", "0.7.1"): "PSF-2.0",
    ("mpmath", "1.3.0"): "BSD-3-Clause",
    # PDFium and what it links (FreeType under the FTL, libpng, IJG's libjpeg-turbo,
    # libtiff, Little CMS, AGG 2.3, OpenJPEG, zlib, ICU, Abseil): all permissive with a
    # notice; the wheel carries every text in licenses/BUILD_LICENSES. The GPL named in
    # icu.txt is that of autoconf's helper scripts, with their exception, never linked;
    # libgcc's is the musl build's, with the runtime library exception.
    ("pypdfium2", "5.15.2"): "BSD-3-Clause AND Apache-2.0",
    # Its Unicode tables come under CNRI's licence for Python 1.6, a part of Python-2.0's.
    ("regex", "2026.12.19"): "Apache-2.0 AND Python-2.0",
    ("sympy", "1.14.0"): "BSD-3-Clause",
    ("torchvision", "0.29.2+cpu"): "BSD-3-Clause",
    ("transformers", "5.27.1"): "Apache-2.0",
}
# PyPI's torch brings NVIDIA's libraries, which are not free to pass on.
_CPU_ONLY = ("torch", "torchvision")
_NOT_FREE = re.compile(r"^(nvidia|cuda|cupy)\b")
_SPDX_ID = re.compile(r"^[A-Za-z0-9.+-]+$")
_OPERATORS = {"AND", "OR", "WITH"}


def _tokens(expression: str) -> list[str]:
    return re.findall(r"\(|\)|[^\s()]+", expression)


def _evaluate(tokens: list[str], names: frozenset[str]) -> bool:
    """SPDX expression: OR needs one allowed side, AND both; WITH keeps the base."""
    position = 0
    lower = {name.lower() for name in names}

    def peek() -> str | None:
        return tokens[position] if position < len(tokens) else None

    def take() -> str:
        nonlocal position
        if position >= len(tokens):
            raise ValueError("unexpected end")
        position += 1
        return tokens[position - 1]

    def atom() -> bool:
        part = take()
        if part == "(":
            value = either()
            if take() != ")":
                raise ValueError("missing )")
            return value
        if part == ")" or part.upper() in _OPERATORS or not _SPDX_ID.match(part):
            raise ValueError(f"unexpected {part}")
        value = part.lower() in lower
        if (peek() or "").upper() == "WITH":
            take()
            take()  # the exception only grants more
        return value

    def both() -> bool:
        value = atom()
        while (peek() or "").upper() == "AND":
            take()
            value = atom() and value
        return value

    def either() -> bool:
        value = both()
        while (peek() or "").upper() == "OR":
            take()
            value = both() or value
        return value

    result = either()
    if position != len(tokens):
        raise ValueError("trailing tokens")
    return result


def allowed(expression: str, names: frozenset[str] = ALLOWED) -> bool:
    """True when the SPDX expression is satisfiable with allowed licenses only."""
    try:
        return bool(expression.strip()) and _evaluate(_tokens(expression), names)
    except ValueError:
        return False


def _spdx(text: str) -> str | None:
    """`text` as an SPDX expression, via the aliases; None if it is neither."""
    text = text.strip()
    if text.lower() in ALIASES:
        return ALIASES[text.lower()]
    tokens = _tokens(text)
    if tokens and all(t in "()" or t.upper() in _OPERATORS or _SPDX_ID.match(t) for t in tokens):
        return text
    return None


def python_license(meta: Message) -> str:
    """The license of an installed distribution as an SPDX expression ("" if none)."""
    if expression := meta.get("License-Expression"):
        return str(expression).strip()
    field = str(meta.get("License") or "").strip()
    if field and "\n" not in field and (spdx := _spdx(field)):
        return spdx
    names = [
        str(c).split("::")[-1].strip()
        for c in meta.get_all("Classifier") or []
        if str(c).startswith("License ::")
    ]
    licenses = [ALIASES.get(n.lower(), "LicenseRef-" + re.sub(r"\W+", "-", n)) for n in names]
    if licenses:
        return " OR ".join(dict.fromkeys(licenses))
    return field.splitlines()[0] if field else ""


def requirement_names(export: str) -> list[str]:
    """Package names from `uv export` output whose markers apply here."""
    from packaging.markers import Marker  # a runtime dependency of the backend

    names = []
    for line in export.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-")):
            continue
        requirement, _, marker = line.partition(";")
        if marker.strip() and not Marker(marker.strip()).evaluate():
            continue
        names.append(re.split(r"[=<>!~\[ ]", requirement.strip(), maxsplit=1)[0].lower())
    return names


def check_python(names: list[str]) -> tuple[int, list[tuple[str, str]]]:
    problems = []
    for name in names:
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            problems.append((name, "not installed"))
            continue
        expression = python_license(dist.metadata)  # type: ignore[arg-type]
        expression = expression or READ_IN_SOURCE.get((name, dist.version), "")
        if not allowed(expression):
            problems.append((f"{name}=={dist.version}", expression))
    return len(names), problems


def check_convert(
    installed: Iterable[metadata.Distribution],
) -> tuple[int, list[tuple[str, str]]]:
    """Every distribution of Docling's environment, by its own list."""
    checked, problems = 0, []
    for dist in installed:
        checked += 1
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        expression = READ_IN_SOURCE_CONVERT.get((name, dist.version)) or python_license(
            dist.metadata  # type: ignore[arg-type]
        )
        if _NOT_FREE.match(name):
            expression = "NVIDIA's own terms"
        elif name in _CPU_ONLY and not dist.version.endswith("+cpu"):
            expression = "not from PyTorch's CPU index"
        elif allowed(expression, ALLOWED_CONVERT):
            continue
        problems.append((f"{name}=={dist.version}", expression))
    return checked, problems


def _npm_packages(lock: dict[str, object]) -> Iterator[tuple[str, dict[str, object]]]:
    packages = lock.get("packages")
    if not isinstance(packages, dict):
        raise ValueError("package-lock.json without `packages` (lockfileVersion >= 2 needed)")
    for path, entry in packages.items():
        if path and isinstance(entry, dict) and not entry.get("dev"):
            yield path, entry


def check_npm_lock(path: Path) -> tuple[int, list[tuple[str, str]]]:
    lock = json.loads(path.read_text(encoding="utf-8"))
    checked, problems = 0, []
    for package_path, entry in _npm_packages(lock):
        checked += 1
        name = package_path.rsplit("node_modules/", 1)[-1]
        raw = entry.get("license")
        expression = str(raw.get("type", "")) if isinstance(raw, dict) else str(raw or "")
        if not allowed(expression):
            problems.append((f"{name}@{entry.get('version')}", expression))
    return checked, problems


def main(argv: list[str]) -> int:
    if argv[1:] != ["convert"] and (len(argv) != 3 or argv[1] not in {"python", "npm"}):
        print(__doc__, file=sys.stderr)
        return 2
    kind, source = argv[1], argv[-1]
    if kind == "convert":
        checked, problems = check_convert(metadata.distributions())
    elif kind == "python":
        text = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
        checked, problems = check_python(requirement_names(text))
    else:
        checked, problems = check_npm_lock(Path(source))
    for package, expression in problems:
        print(f"NOT ALLOWED: {package}: {expression or '(no license)'}")
    print(f"{kind}: {checked} runtime packages checked, {len(problems)} not allowed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
