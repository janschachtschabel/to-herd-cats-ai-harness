"""The skill library shipped in the image (plan Schlusspaket, decisions 11 to 13).

`manifest.yaml` lists every skill: its name (the folder under `skills/`), category,
source path in `knowledge-work-plugins` at the pinned commit, the SHA-256 of the
source file and of the adapted one, and a title and summary in German and English.
The texts are Apache-2.0 (`LICENSE`), adapted for this app (`NOTICE`). Nothing here is
created, assigned or overwritten on its own: a person adopts a skill (Task 6), and
what she adopts is an ordinary skill, as untrusted to a run as any other.

Each skill comes in two languages: `SKILL.md`, the source's English text adapted, and
`SKILL.de.md`, translated by hand from it (the manifest's `german` notes its hash and
the hash of the English file it was translated from).

`scripts/check_skill_library.py` checks the files; `scripts/skill_library_adapt.py`
derives the English ones from a clone of the source, `scripts/skill_library_german.py`
seals the German ones.
"""

from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parent
MANIFEST: Final = ROOT / "manifest.yaml"
SKILLS: Final = ROOT / "skills"
GERMAN: Final = "SKILL.de.md"  # beside each SKILL.md
