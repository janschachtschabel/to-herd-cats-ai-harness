"""The demo's builders live in the image (`app/demo`, plan Schlusspaket Task 2) and
speak to the installation over HTTP only (invariant S2): no builder imports a module,
the database or SQLAlchemy, and the app never imports `scripts`, which the image does
not hold."""

import ast
import subprocess
import sys
from pathlib import Path

import app
import app.demo

FORBIDDEN = ("app.modules", "app.core.db", "sqlalchemy")
# The files of `app/demo` that may reach the database (Task 3: the load from the
# administration); the builders never.
MAY_REACH_THE_DATABASE = frozenset(
    {
        "models.py",
        "repository.py",
        "router.py",
        "runner.py",
        "service.py",
        "standing.py",
        "task_session.py",
    }
)


def _imports(path: Path, package: str = "app.demo") -> set[str]:
    """Every module a file names: `import a.b`, `from a import b` as `a` and `a.b` (a
    name may be a module), relative imports resolved against `package` (review RW1-3)."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = _absolute(node, package)
            found.add(base)
            found |= {f"{base}.{alias.name}" for alias in node.names}
    return found


def _absolute(node: ast.ImportFrom, package: str) -> str:
    if node.level == 0:
        return node.module or ""
    parts = package.split(".")
    stem = parts[: len(parts) - (node.level - 1)]
    return ".".join([*stem, node.module] if node.module else stem)


def _package_of(path: Path, root: Path) -> str:
    return ".".join(["app", *path.parent.relative_to(root).parts])


def _reaches(name: str, roots: tuple[str, ...]) -> bool:
    return any(name == root or name.startswith(f"{root}.") for root in roots)


def test_the_demo_only_speaks_http() -> None:
    root = Path(app.demo.__file__).parent
    app_root = Path(app.__file__).parent
    builders = [
        p
        for p in sorted(root.rglob("*.py"))
        if p.parent != root or p.name not in MAY_REACH_THE_DATABASE
    ]
    assert len(builders) > 10  # the check is not vacuous
    offenders = {
        f"{path.relative_to(root)}: {name}"
        for path in builders
        for name in _imports(path, _package_of(path, app_root))
        if _reaches(name, FORBIDDEN)
    }
    assert offenders == set()


def test_the_app_never_imports_scripts() -> None:
    root = Path(app.__file__).parent
    offenders = {
        f"{path.relative_to(root)}: {name}"
        for path in sorted(root.rglob("*.py"))
        for name in _imports(path, _package_of(path, root))
        if _reaches(name, ("scripts",))
    }
    assert offenders == set()


def test_the_demo_imports_without_scripts(tmp_path: Path) -> None:
    # As in the image: neither the backend's directory nor `scripts` on the path.
    probe = (
        "import sys, app.demo.build; assert not any(m.startswith('scripts') for m in sys.modules)"
    )
    done = subprocess.run(
        [sys.executable, "-I", "-c", probe], cwd=tmp_path, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr


# Layers (hard rule 3, review RM-10): only the repositories of `app/demo` hold SQL; the
# service, the runner and the task's session ask `DemoRepository` (or a module's own).
SQL_CALLS = ("session.get(", "session.execute(", "session.scalar(", "session.scalars(", "select(")


def test_only_repositories_of_the_demo_speak_sql() -> None:
    root = Path(app.demo.__file__).parent
    offenders = {
        f"{path.name}: {call}"
        for path in sorted(root.glob("*.py"))
        if not path.name.endswith("repository.py")
        for call in SQL_CALLS
        if call in path.read_text(encoding="utf-8")
    }
    assert offenders == set()
