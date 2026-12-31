"""The administration's load of the demo (plan Schlusspaket Task 3, decision 7) builds
only what a browser could see without anything outside the installation: no stub, no
model, no TOTP key file, no `HERD_DEMO_AI_*` (review RW1-10). The stub helpers live in
the image for the command (`scripts/demo_seed.py`) alone."""

import ast
from pathlib import Path

import app.demo
from app.demo import runner
from app.demo.build import NEEDS, built_parts

DEMO = Path(app.demo.__file__).parent
# The files the load from the administration runs.
LOAD_FILES = ("runner.py", "service.py", "router.py", "idle_agents.py", "standing.py")
# The parts only the command builds: they need a model, a stub or a key file.
COMMAND_ONLY = frozenset({"ai", "automations", "mcp", "oidc", "drive", "mail", "totp"})
# Builders that open clients of their own, read `HERD_DEMO_AI_*` or write a file.
STUB_MODULES = frozenset({"ai", "ai_model", "automations", "mcp", "oidc", "drive", "mail", "totp"})
# What `seed` may be given by the load: nothing that names a stub, model or file (the
# owner's language does not).
SEED_KEYWORDS = frozenset(
    {"admin", "people_password", "settle", "wait_seconds", "parts", "on_part", "locale"}
)


def _tree(name: str) -> ast.Module:
    return ast.parse((DEMO / name).read_text(encoding="utf-8"))


def test_the_load_builds_only_the_parts_without_stubs() -> None:
    assert runner.UI_PARTS == frozenset(
        {"pages", "messaging", "tickets", "sprints", "boards", "calendar", "company"}
    )
    assert runner.UI_PARTS.isdisjoint(COMMAND_ONLY)
    assert built_parts(runner.UI_PARTS) == runner.UI_PARTS  # each with what it needs
    assert all(NEEDS.get(part, frozenset()) <= runner.UI_PARTS for part in runner.UI_PARTS)


def test_the_load_passes_seed_no_stub_model_or_file() -> None:
    calls = [
        node
        for node in ast.walk(_tree("runner.py"))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "seed"
    ]
    assert len(calls) == 1
    keywords = {keyword.arg for keyword in calls[0].keywords}
    assert keywords <= SEED_KEYWORDS, keywords - SEED_KEYWORDS
    parts = next(k.value for k in calls[0].keywords if k.arg == "parts")
    assert isinstance(parts, ast.Name) and parts.id == "UI_PARTS"


def test_the_load_reaches_no_stub_helper() -> None:
    reached = set()
    for name in LOAD_FILES:
        for node in ast.walk(_tree(name)):
            if isinstance(node, ast.ImportFrom) and node.module == "app.demo":
                reached |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app.demo."):
                reached.add((node.module or "").removeprefix("app.demo."))
            elif isinstance(node, ast.Attribute) and node.attr == "from_env":
                reached.add("from_env")
            elif isinstance(node, ast.Constant) and node.value == "HERD_DEMO_AI_KIND":
                reached.add("HERD_DEMO_AI_*")
    assert reached.isdisjoint(STUB_MODULES | {"from_env", "HERD_DEMO_AI_*"}), reached
