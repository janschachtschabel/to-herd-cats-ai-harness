"""The skill library shipped in the image (plan Schlusspaket, decisions 11 to 13).

`manifest.yaml` lists every skill: its name (the folder under `skills/`), category,
source path in `knowledge-work-plugins` at the pinned commit, the SHA-256 of the
source file and of the adapted one, and a title and summary in German and English.
The texts are Apache-2.0 (`LICENSE`), adapted for this app (`NOTICE`). Nothing here is
created, assigned or overwritten on its own: a person adopts a skill (Task 6), and
what she adopts is an ordinary skill, as untrusted to a run as any other.

`scripts/check_skill_library.py` checks the files; `scripts/skill_library_adapt.py`
derives them from a clone of the source.
"""

from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parent
MANIFEST: Final = ROOT / "manifest.yaml"
SKILLS: Final = ROOT / "skills"
