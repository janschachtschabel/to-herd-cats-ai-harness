"""Every document is there in English and German, and each links the other in its
language switch right below its title (plan zweisprachige Doku, decisions 1 and 3):
`**English** · [Deutsch](…)` in the English one, `[English](…) · **Deutsch**` in the
German one."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# English → German, from the repository's root.
PAIRS = {
    "README.md": "README.de.md",
    "docs/FEATURES.md": "docs/de/FUNKTIONEN.md",
    "docs/INSTALLATION.md": "docs/de/INSTALLATION.md",
    "docs/DOCKER-SERVER.md": "docs/de/DOCKER-SERVER.md",
    "docs/USAGE.md": "docs/de/BENUTZUNG.md",
    "docs/TOUR.md": "docs/de/RUNDGANG.md",
    "docs/ADMINISTRATION.md": "docs/de/VERWALTUNG.md",
    "docs/SIGN-IN.md": "docs/de/ANMELDUNG.md",
    "docs/GOOGLE.md": "docs/de/GOOGLE.md",
    "docs/CONFIGURATION.md": "docs/de/KONFIGURATION.md",
    "docs/OPERATIONS.md": "docs/de/BETRIEB.md",
    "docs/BACKUP.md": "docs/de/SICHERUNG.md",
    "docs/SECURITY.md": "docs/de/SICHERHEIT.md",
    "docs/WIKI.md": "docs/de/WIKI.md",
    "docs/OBSIDIAN.md": "docs/de/OBSIDIAN.md",
    "docs/OKF.md": "docs/de/OKF.md",
    "docs/WIKI-CARE.md": "docs/de/WIKI-PFLEGE.md",
    "docs/MESSAGING.md": "docs/de/NACHRICHTEN.md",
    "docs/TICKETS.md": "docs/de/TICKETS.md",
    "docs/WHITEBOARDS.md": "docs/de/WHITEBOARDS.md",
    "docs/CALENDAR.md": "docs/de/KALENDER.md",
    "docs/AI.md": "docs/de/KI.md",
    "docs/AI-AGENTS.md": "docs/de/AGENTEN.md",
    "docs/CHAT.md": "docs/de/CHAT.md",
    "docs/MCP.md": "docs/de/MCP.md",
    "docs/DRIVE.md": "docs/de/DRIVE.md",
    "docs/MAIL.md": "docs/de/MAIL.md",
    "docs/architecture/README.md": "docs/de/architektur/README.md",
    "docs/DEVELOPMENT.md": "docs/de/ENTWICKLUNG.md",
    "deploy/helm/to-herd-cats-ai/README.md": "deploy/helm/to-herd-cats-ai/README.de.md",
}
LINK = re.compile(r"\[(English|Deutsch)\]\(([^)\s#]+)\)")
# How many lines below the title the switch may stand (a blank line between).
NEAR = 4


def _near(path: Path) -> str:
    """The lines right below the title."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next(i for i, line in enumerate(lines) if line.startswith("# "))
    return "\n".join(lines[title + 1 : title + 1 + NEAR])


def _switch(path: Path) -> dict[str, Path]:
    """The language links below the title, resolved."""
    return {name: (path.parent / to).resolve() for name, to in LINK.findall(_near(path))}


def test_every_pair_has_both_files() -> None:
    missing = [name for pair in PAIRS.items() for name in pair if not (ROOT / name).exists()]
    assert not missing, missing


def test_no_document_of_either_language_is_left_without_its_pair() -> None:
    """A new English or German document joins PAIRS (and gets its translation)."""
    english = {
        str(path.relative_to(ROOT))
        for path in (ROOT / "docs").glob("*.md")
        if not path.name.startswith(("STECKBRIEF", "RELEASE-"))
    }
    german = {str(path.relative_to(ROOT)) for path in (ROOT / "docs" / "de").glob("*.md")}
    assert english - set(PAIRS) == set()
    assert german - set(PAIRS.values()) == set()


@pytest.mark.parametrize(("english", "german"), sorted(PAIRS.items()))
def test_each_language_links_the_other_below_its_title(english: str, german: str) -> None:
    en, de = ROOT / english, ROOT / german
    if not en.exists() or not de.exists():
        pytest.fail(f"missing: {english if not en.exists() else german}")
    assert "**English**" in _near(en), f"{english}: no switch below the title"
    assert _switch(en).get("Deutsch") == de.resolve(), f"{english} does not link {german}"
    assert "**Deutsch**" in _near(de), f"{german}: no switch below the title"
    assert _switch(de).get("English") == en.resolve(), f"{german} does not link {english}"
