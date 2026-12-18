"""Review wave 1 (final package, Tasks 2 and 5): the guards hold what they say."""

import shutil
from pathlib import Path

from app.skill_library import ROOT
from scripts.check_skill_library import problems
from tests.test_demo_imports import FORBIDDEN, _imports, _reaches


def _copy(tmp_path: Path) -> Path:
    root = tmp_path / "skill_library"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("__pycache__"))
    return root


def test_a_licence_without_its_terms_is_refused(tmp_path: Path) -> None:
    # RW1-2: the check reads only the first line and "END OF TERMS AND CONDITIONS".
    root = _copy(tmp_path)
    (root / "LICENSE").write_text(
        "Apache License\nVersion 2.0, January 2004\n"
        "You may not use these files commercially.\nEND OF TERMS AND CONDITIONS\n",
        encoding="utf-8",
    )
    assert any("LICENSE" in line for line in problems(root))


def _offenders(tmp_path: Path, source: str) -> set[str]:
    path = tmp_path / "builder.py"
    path.write_text(source, encoding="utf-8")
    return {name for name in _imports(path) if _reaches(name, FORBIDDEN)}


def test_the_demo_guard_sees_a_module_imported_by_its_parent(tmp_path: Path) -> None:
    # RW1-3: `from app.core import db` and `from app import modules` reach what S2
    # forbids, and so does a relative import out of `app/demo`.
    assert _offenders(tmp_path, "from app.core import db\n")
    assert _offenders(tmp_path, "from app import modules\n")
    assert _offenders(tmp_path, "from ..modules.users import repository\n")
