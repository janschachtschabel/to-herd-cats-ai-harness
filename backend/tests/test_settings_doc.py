"""docs/KONFIGURATION.md names every HERD_* setting once, with the code's default and
bounds and where Compose, the chart and the Hostinger stack set it (plan Schlusspaket,
decision 16, Task 9)."""

import re
from functools import cache
from pathlib import Path

import yaml
from pydantic import SecretStr
from pydantic.fields import FieldInfo

from app.core.config import Settings
from app.core.config_files import FILE_SECRETS
from app.launch import DEFAULT_KEEP_ALIVE_SECONDS, KEEP_ALIVE_BOUNDS

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "KONFIGURATION.md"
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"
# | `HERD_NAME` | Standard | gelesen von | Wirkung | Compose | Chart | Hostinger |
ROW = re.compile(r"^\| `(HERD_[A-Z0-9_]+)` \|" + r"([^|]*)\|" * 6 + "$")
NAME = re.compile(r"HERD_[A-Z0-9_]*[A-Z0-9](?![A-Za-z0-9_])")  # `HERD_AI_<NAME>`: a prefix

# Where names outside `Settings` are read or set: collab, the launcher, the stack's
# commands, the demo, Compose, the Hostinger stack and the chart.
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
def _rows() -> dict[str, list[str]]:
    rows: dict[str, list[str]] = {}
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if match := ROW.match(line):
            name, *cells = match.groups()
            assert name not in rows, f"{name} has two rows"
            rows[name] = [cell.strip() for cell in cells]
    return rows


def _german(value: float) -> str:
    if value == int(value):
        return f"{int(value):,}".replace(",", ".")
    return str(value).replace(".", ",")


def _forms(value: float) -> set[str]:
    """How a number may be written: German digits (with or without the thousands
    point), or in KiB, MiB, GiB."""
    forms = {_german(value), _german(value).replace(".", "")}
    for unit, size in (("KiB", KIB), ("MiB", MIB), ("GiB", GIB)):
        if value >= size and value % size == 0:
            forms.add(f"{int(value // size)} {unit}")
    return forms


def _holds(text: str, forms: set[str]) -> bool:
    return any(re.search(rf"(?<![\w.,]){re.escape(form)}(?![\w.,])", text) for form in forms)


def _default_forms(default: object) -> set[str] | None:
    if isinstance(default, SecretStr):
        default = default.get_secret_value()
    if default is None or default == "":
        return {"leer"}
    if isinstance(default, bool):
        return {f"`{str(default).lower()}`"}
    if isinstance(default, int | float):
        return _forms(default)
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


def test_every_setting_is_documented() -> None:
    missing = _known() - set(_rows())
    assert not missing, f"not in docs/KONFIGURATION.md: {sorted(missing)}"


def test_the_name_families_are_explained() -> None:
    text = DOC.read_text(encoding="utf-8")
    for family in FAMILIES:
        assert family in text, family


def test_nothing_documented_is_unknown() -> None:
    unknown = set(_rows()) - _known()
    assert not unknown, f"documented but read nowhere: {sorted(unknown)}"


def test_every_row_says_who_reads_it_and_what_it_does() -> None:
    for name, (_, readers, effect, *_rest) in _rows().items():
        assert readers, name
        assert len(effect) >= 20, name


def test_documented_defaults_are_the_codes() -> None:
    rows = _rows()
    for field, info in Settings.model_fields.items():
        name = f"HERD_{field.upper()}"
        if name in NO_SIMPLE_DEFAULT:
            continue
        forms = _default_forms(info.default)
        assert forms is not None, f"{name}: no simple default, list it in NO_SIMPLE_DEFAULT"
        assert _holds(rows[name][0], forms), f"{name}: default {sorted(forms)}, {rows[name][0]!r}"
    collab = {**_collab_defaults(), "HERD_KEEP_ALIVE_SECONDS": DEFAULT_KEEP_ALIVE_SECONDS}
    for name, value in collab.items():
        assert _holds(rows[name][0], _forms(value)), f"{name}: default {value}"


def test_documented_bounds_are_the_codes() -> None:
    """A setting with an upper bound names both of its bounds in its row."""
    rows = _rows()
    bounded = {
        f"HERD_{field.upper()}": _bounds(info) for field, info in Settings.model_fields.items()
    }
    bounded["HERD_KEEP_ALIVE_SECONDS"] = KEEP_ALIVE_BOUNDS
    for name, (low, high) in bounded.items():
        if high is None:
            continue
        text = " ".join(rows[name])
        assert low is not None and _holds(text, _forms(low)), f"{name}: lower bound {low}"
        assert _holds(text, _forms(high)), f"{name}: upper bound {high}"


def test_compose_and_hostinger_columns_are_true() -> None:
    compose = _names_in(("deploy/compose/*.yml", "deploy/compose/*.example"))
    hostinger = _names_in(("docker-compose.yml", ".env.example"))
    for name, cells in _rows().items():
        for column, names, cell in (
            ("Compose", compose, cells[3]),
            ("Hostinger", hostinger, cells[5]),
        ):
            assert cell.startswith("ja") == (name in names), f"{name}: {column} {cell!r}"
            assert cell.startswith(("ja", "–")), f"{name}: {column} {cell!r}"


def test_chart_column_names_a_real_value() -> None:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
    paths = _value_paths(values)
    in_chart = _names_in(("deploy/helm/to-herd-cats-ai/templates/*",))
    for name, cells in _rows().items():
        cell = cells[4]
        assert cell, name
        for path in re.findall(r"`([^`]+)`", cell):
            assert path in paths, f"{name}: {path} is no value of the chart"
        if name in in_chart:
            assert cell != "–", f"{name} is set by the chart"
