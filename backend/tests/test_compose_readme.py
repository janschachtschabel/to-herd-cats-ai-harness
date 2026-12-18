"""`deploy/compose/README.md` „Environment“ names every variable the compose files read
(review G5-5), but the AI keys, which go into `ai.env` and are named in the sentence
below the table."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "deploy" / "compose"


def test_every_variable_the_compose_files_read_is_in_the_table() -> None:
    read: set[str] = set()
    for path in ROOT.glob("compose*.yml"):
        read |= set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)", path.read_text(encoding="utf-8")))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    table = readme.split("## Environment", 1)[1]
    named = set(re.findall(r"`([A-Z][A-Z0-9_]*)`", table))
    assert read - named == set()
