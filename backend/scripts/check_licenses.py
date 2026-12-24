"""License gate: every runtime dependency must carry an allowed license.

    uv export --frozen --no-dev --no-hashes --no-emit-project > runtime.txt
    uv run python scripts/check_licenses.py python runtime.txt
    uv run python scripts/check_licenses.py npm ../frontend/package-lock.json
    /path/to/convert/bin/python scripts/check_licenses.py convert
    uv run python scripts/check_licenses.py texts

Python packages are looked up in the running environment (License-Expression, then
License, then the trove classifiers); npm packages come from the lock file, dev-only
packages left out. `convert` judges every distribution installed beside the interpreter
that runs it, Docling's own environment (backend/convert, the image of the role
`convert` alone), by `ALLOWED_CONVERT`. Exit code 1 lists every package
whose license is not allowed.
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
# Releases whose licence texts name the GPL or LGPL, each read by hand, this version only.
COPYLEFT_READ = {
    ("lxml", "6.2.1"): "its text speaks of PyPI's wheels, which link GNU libiconv (LGPL), and"
    " of a test runner that is in no wheel; the image builds it from the sdist against"
    " glibc's iconv, and `_links_libiconv` refuses PyPI's wheel",
    ("numpy", "2.5.5"): "libgfortran inside its OpenBLAS: GPL-3.0 with the GCC runtime"
    " library exception",
    # Not in the convert image, in the app's (`texts`).
    ("onnxruntime", "1.32.0"): "Microsoft's preamble, which only allows debugging LGPL"
    " libraries and names none; Mbed TLS, of which it takes the Apache-2.0 side",
    ("pillow", "13.0.0"): "FreeType's choice of the FTL or the GPL (the FTL is taken); of XZ"
    " only liblzma (0BSD) is in it, the GPL and LGPL parts are its tools and build scripts",
    ("pypdfium2", "5.15.2"): "libgcc of the musl build, with the GCC runtime library"
    " exception; ICU's autoconf helpers, with their exception, never linked",
}
# Sentences of permissive licences that name the GPL without putting anything under it.
_HARMLESS = re.compile(
    r"combine or link compiled forms of this Software with software that is licensed under"
    r" the GPLv2.{0,300}?conditions of the GPLv2"  # the LLVM exception
    r"|Historically, most, but not all, Python releases.{0,2000}?with the GPL\."  # the PSF's
    r"|previously distributed under the GNU General Public License \(GPL\)"  # BeOpen's
    r"|\"Secondary License\" means either the GNU General Public License.{0,250}?"
    r"or any later versions of those licenses",  # MPL-2.0, 1.12
    re.IGNORECASE,
)
_COPYLEFT = re.compile(
    r"\b[AL]?GPL(?:v?[0-9.]+)?\b|\bGNU (?:Lesser |Library |Affero )?General Public", re.IGNORECASE
)
_TEXT = re.compile(r"^(licen[sc]e|copying|copyright|notice|third.?party)", re.IGNORECASE)
_NO_TEXT = {".py", ".pyc", ".pyi", ".so", ".h", ".json"}
# PyPI's torch brings NVIDIA's libraries, which are not free to pass on.
CPU_PINS = Path(__file__).resolve().parents[1] / "convert" / "torch-cpu.txt"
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


def python_license(meta: Message, joined: str = " OR ") -> str:
    """The license of an installed distribution as an SPDX expression ("" if none).
    Several classifiers do not say whether one may choose: `joined` decides."""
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
        return joined.join(dict.fromkeys(licenses))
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


def _name(dist: metadata.Distribution) -> str:
    return re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()


def _files(dist: metadata.Distribution) -> Iterator[tuple[metadata.PackagePath, Path]]:
    for file in dist.files or []:
        path = Path(str(dist.locate_file(file)))
        if path.is_file():
            yield file, path


def copyleft_text(dist: metadata.Distribution) -> str | None:
    """The first licence text of the wheel that names the GPL, LGPL or AGPL, and how."""
    for file, path in _files(dist):
        named = _TEXT.match(file.name) or ".dist-info/licenses/" in str(file)
        if not named or file.suffix.lower() in _NO_TEXT:
            continue
        text = " ".join(path.read_text(encoding="utf-8", errors="replace").split())
        if found := _COPYLEFT.search(_HARMLESS.sub(" ", text)):
            return f"{file.name} names {found[0]}"
    return None


def _links_libiconv(dist: metadata.Distribution) -> bool:
    """GNU libiconv (LGPL), linked in or loaded: glibc's own function is `iconv_open`."""
    return any(
        b"libiconv_open" in path.read_bytes() for file, path in _files(dist) if _native(file)
    )


def _native(file: metadata.PackagePath) -> bool:
    return ".so" in file.suffixes


def check_texts(
    installed: Iterable[metadata.Distribution],
) -> tuple[int, list[tuple[str, str]]]:
    """What the wheels' own files say beyond their metadata."""
    checked, problems = 0, []
    for dist in installed:
        checked += 1
        name = _name(dist)
        if _links_libiconv(dist):
            problems.append((f"{name}=={dist.version}", "links GNU libiconv (LGPL)"))
        elif (name, dist.version) not in COPYLEFT_READ and (said := copyleft_text(dist)):
            problems.append((f"{name}=={dist.version}", said))
    return checked, problems


def _pinned(pins: Path) -> dict[str, str]:
    lines = pins.read_text(encoding="utf-8").splitlines()
    found = [re.match(r"([\w.-]+)==([\w.+]+)", line) for line in lines]
    return {match[1]: match[2] for match in found if match}


def check_convert(
    installed: Iterable[metadata.Distribution], pins: Path = CPU_PINS
) -> tuple[int, list[tuple[str, str]]]:
    """Every distribution of Docling's environment, by its own list."""
    dists = list(installed)
    problems = []
    missing = _pinned(pins)
    for dist in dists:
        name = _name(dist)
        expression = READ_IN_SOURCE_CONVERT.get((name, dist.version)) or python_license(
            dist.metadata,  # type: ignore[arg-type]
            joined=" AND ",
        )
        pin = missing.pop(name, None)
        if _NOT_FREE.match(name):
            expression = "NVIDIA's own terms"
        elif pin is not None and dist.version != pin:
            expression = f"not {pin} from PyTorch's CPU index"
        elif allowed(expression, ALLOWED_CONVERT):
            continue
        problems.append((f"{name}=={dist.version}", expression))
    problems += [(f"{name}=={version}", "not installed") for name, version in missing.items()]
    return len(dists), problems + check_texts(dists)[1]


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
    if argv[1:] not in (["convert"], ["texts"]) and (
        len(argv) != 3 or argv[1] not in {"python", "npm"}
    ):
        print(__doc__, file=sys.stderr)
        return 2
    kind, source = argv[1], argv[-1]
    if kind == "convert":
        checked, problems = check_convert(metadata.distributions())
    elif kind == "texts":
        checked, problems = check_texts(metadata.distributions())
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
