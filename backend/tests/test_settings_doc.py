"""docs/CONFIGURATION.md and its German copy docs/de/KONFIGURATION.md name every HERD_*
setting once, with the code's default and bounds and where Compose, the chart and the
Docker server stack set it (plan Schlusspaket, decision 16, Task 9; both languages since the
plan zweisprachige Doku, decision 5)."""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest
import yaml
from pydantic import SecretStr
from pydantic.fields import FieldInfo

from app.core.config import Settings
from app.core.config_files import FILE_SECRETS
from app.launch import DEFAULT_KEEP_ALIVE_SECONDS, KEEP_ALIVE_BOUNDS

ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"


@dataclass(frozen=True)
class Language:
    """How one language's document writes its cells."""

    doc: Path
    empty: str  # an empty default
    yes: str  # a Compose or Hostinger cell that sets it
    thousands: str  # the thousands separator of its digits
    decimal: str  # its decimal mark


ENGLISH = Language(ROOT / "docs" / "CONFIGURATION.md", "empty", "yes", ",", ".")
GERMAN = Language(ROOT / "docs" / "de" / "KONFIGURATION.md", "leer", "ja", ".", ",")
LANGUAGES = pytest.mark.parametrize("lang", [ENGLISH, GERMAN], ids=["en", "de"])
# | `HERD_NAME` | default | read by | effect | Compose | Chart | Docker server |
ROW = re.compile(r"^\| `(HERD_[A-Z0-9_]+)` \|" + r"([^|]*)\|" * 6 + "$")
NAME = re.compile(r"HERD_[A-Z0-9_]*[A-Z0-9](?![A-Za-z0-9_])")  # `HERD_AI_<NAME>`: a prefix

# Where names outside `Settings` are read or set: collab, the launcher, the stack's
# commands, the demo, Compose, the Docker server stack and the chart.
SOURCES = (
    "collab/*.mjs",
    "backend/app/stack/*.py",
    "backend/app/launch*.py",
    "backend/app/demo/*.py",
    "backend/scripts/demo_seed.py",
    "deploy/compose/*.yml",
    "deploy/compose/*.example",
    "docker-compose.yml",
    ".env.example",
    "deploy/helm/to-herd-cats-ai/templates/*",
)
# Names those places hold that are no setting of an installation.
NOT_SETTINGS = {
    # The e2e launcher's switch that points Drive at its stub (tests/support/e2e_drive.py).
    "HERD_E2E_DRIVE_BASE",
    # Examples in deploy/compose/ai.env.example of the families an operator names herself.
    "HERD_AI_OPENAI_KEY",
    "HERD_OIDC_GOOGLE_SECRET",
}
# Families of names the operator chooses (`env:` references to keys); explained, no row.
FAMILIES = ("`HERD_AI_<NAME>`", "`HERD_OIDC_<NAME>`")
# Defaults that depend on where the code lies, not a value to document.
NO_SIMPLE_DEFAULT = {"HERD_COLLAB_SCRIPT"}

KIB, MIB, GIB = 1024, 1024**2, 1024**3


def _names_in(patterns: tuple[str, ...]) -> set[str]:
    names: set[str] = set()
    for pattern in patterns:
        for path in ROOT.glob(pattern):
            names |= set(NAME.findall(path.read_text(encoding="utf-8")))
    return names


def _settings_names() -> set[str]:
    """Every field, and the `_FILE` form of each secret read from a file."""
    fields = {f"HERD_{field.upper()}" for field in Settings.model_fields}
    return fields | {f"HERD_{field.upper()}_FILE" for field in FILE_SECRETS}


def _known() -> set[str]:
    return (_settings_names() | _names_in(SOURCES)) - NOT_SETTINGS


@cache
def _rows(lang: Language) -> dict[str, list[str]]:
    rows: dict[str, list[str]] = {}
    for line in lang.doc.read_text(encoding="utf-8").splitlines():
        if match := ROW.match(line):
            name, *cells = match.groups()
            assert name not in rows, f"{name} has two rows"
            rows[name] = [cell.strip() for cell in cells]
    return rows


def _digits(value: float, lang: Language) -> str:
    if value == int(value):
        return f"{int(value):,}".replace(",", lang.thousands)
    return str(value).replace(".", lang.decimal)


def _forms(value: float, lang: Language) -> set[str]:
    """How a number may be written: the language's digits (with or without the
    thousands separator), or in KiB, MiB, GiB."""
    digits = _digits(value, lang)
    forms = {digits, digits.replace(lang.thousands, "")}
    for unit, size in (("KiB", KIB), ("MiB", MIB), ("GiB", GIB)):
        if value >= size and value % size == 0:
            forms.add(f"{int(value // size)} {unit}")
    return forms


def _holds(text: str, forms: set[str]) -> bool:
    return any(re.search(rf"(?<![\w.,]){re.escape(form)}(?![\w.,])", text) for form in forms)


def _default_forms(default: object, lang: Language) -> set[str] | None:
    if isinstance(default, SecretStr):
        default = default.get_secret_value()
    if default is None or default == "":
        return {lang.empty}
    if isinstance(default, bool):
        return {f"`{str(default).lower()}`"}
    if isinstance(default, int | float):
        return _forms(default, lang)
    if isinstance(default, str | Path):
        return {f"`{default}`"}
    return None


def _bounds(field: FieldInfo) -> tuple[float | None, float | None]:
    low = high = None
    for meta in field.metadata:
        for bound in ("ge", "gt"):  # "über 0" names a `gt` bound
            low = getattr(meta, bound, None) if getattr(meta, bound, None) is not None else low
        high = getattr(meta, "le", None) if getattr(meta, "le", None) is not None else high
    return low, high


def _collab_defaults() -> dict[str, int]:
    """`positive(env.HERD_X, n)` in collab/server.mjs, the budget from memory.mjs."""
    server = (ROOT / "collab" / "server.mjs").read_text(encoding="utf-8")
    budget = re.search(r"DEFAULT_BUDGET_MB = (\d+)", (ROOT / "collab/memory.mjs").read_text())
    assert budget is not None
    found = {
        name: (int(budget.group(1)) if value == "DEFAULT_BUDGET_MB" else int(value))
        for name, value in re.findall(r"positive\(env\.(HERD_\w+), (\w+)\)", server)
    }
    assert found, "collab/server.mjs reads its settings differently now"
    return found


def _value_paths(node: object, prefix: str = "") -> set[str]:
    if not isinstance(node, dict):
        return set()
    paths: set[str] = set()
    for key, value in node.items():
        path = f"{prefix}{key}"
        paths |= {path} | _value_paths(value, f"{path}.")
    return paths


@LANGUAGES
def test_every_setting_is_documented(lang: Language) -> None:
    missing = _known() - set(_rows(lang))
    assert not missing, f"not in {lang.doc.name}: {sorted(missing)}"


@LANGUAGES
def test_the_name_families_are_explained(lang: Language) -> None:
    text = lang.doc.read_text(encoding="utf-8")
    for family in FAMILIES:
        assert family in text, family


@LANGUAGES
def test_nothing_documented_is_unknown(lang: Language) -> None:
    unknown = set(_rows(lang)) - _known()
    assert not unknown, f"documented but read nowhere: {sorted(unknown)}"


@LANGUAGES
def test_every_row_says_who_reads_it_and_what_it_does(lang: Language) -> None:
    for name, (_, readers, effect, *_rest) in _rows(lang).items():
        assert readers, name
        assert len(effect) >= 20, name


@LANGUAGES
def test_documented_defaults_are_the_codes(lang: Language) -> None:
    rows = _rows(lang)
    for field, info in Settings.model_fields.items():
        name = f"HERD_{field.upper()}"
        if name in NO_SIMPLE_DEFAULT:
            continue
        forms = _default_forms(info.default, lang)
        assert forms is not None, f"{name}: no simple default, list it in NO_SIMPLE_DEFAULT"
        assert _holds(rows[name][0], forms), f"{name}: default {sorted(forms)}, {rows[name][0]!r}"
    collab = {**_collab_defaults(), "HERD_KEEP_ALIVE_SECONDS": DEFAULT_KEEP_ALIVE_SECONDS}
    for name, value in collab.items():
        assert _holds(rows[name][0], _forms(value, lang)), f"{name}: default {value}"


@LANGUAGES
def test_documented_bounds_are_the_codes(lang: Language) -> None:
    """A setting with an upper bound names both of its bounds in its row."""
    rows = _rows(lang)
    bounded = {
        f"HERD_{field.upper()}": _bounds(info) for field, info in Settings.model_fields.items()
    }
    bounded["HERD_KEEP_ALIVE_SECONDS"] = KEEP_ALIVE_BOUNDS
    for name, (low, high) in bounded.items():
        if high is None:
            continue
        text = " ".join(rows[name])
        assert low is not None and _holds(text, _forms(low, lang)), f"{name}: low {low}"
        assert _holds(text, _forms(high, lang)), f"{name}: upper bound {high}"


@LANGUAGES
def test_compose_and_docker_server_columns_are_true(lang: Language) -> None:
    compose = _names_in(("deploy/compose/*.yml", "deploy/compose/*.example"))
    hostinger = _names_in(("docker-compose.yml", ".env.example"))
    for name, cells in _rows(lang).items():
        for column, names, cell in (
            ("Compose", compose, cells[3]),
            ("Docker server", hostinger, cells[5]),
        ):
            sets = cell.startswith(lang.yes)
            assert sets == (name in names), f"{name}: {column} {cell!r}"
            assert cell.startswith((lang.yes, "–")), f"{name}: {column} {cell!r}"


@LANGUAGES
def test_chart_column_names_a_real_value(lang: Language) -> None:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
    paths = _value_paths(values)
    in_chart = _names_in(("deploy/helm/to-herd-cats-ai/templates/*",))
    for name, cells in _rows(lang).items():
        cell = cells[4]
        assert cell, name
        for path in re.findall(r"`([^`]+)`", cell):
            assert path in paths, f"{name}: {path} is no value of the chart"
        if name in in_chart:
            assert cell != "–", f"{name} is set by the chart"
