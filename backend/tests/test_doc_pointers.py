"""Pointers to documents in code, chart values and deploy READMEs name the English
document's name (module review M5 MA5-3: since the bilingual documents the settings
reference is `docs/CONFIGURATION.md`, German `docs/de/KONFIGURATION.md`)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACES = (
    ROOT / "backend/app",
    ROOT / "deploy/helm/to-herd-cats-ai/values.yaml",
    ROOT / "deploy/helm/to-herd-cats-ai/README.md",
    ROOT / "deploy/compose/README.md",
)


def _files() -> list[Path]:
    found: list[Path] = []
    for place in PLACES:
        if place.is_file():
            found.append(place)
        else:
            found.extend(p for p in place.rglob("*.py") if "skill_library" not in p.parts)
    return found


def test_no_pointer_names_the_old_settings_document() -> None:
    stale = [
        str(path.relative_to(ROOT))
        for path in _files()
        if "docs/KONFIGURATION.md" in path.read_text(encoding="utf-8")
    ]
    assert stale == []
