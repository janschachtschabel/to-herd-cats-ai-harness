"""What the details of an audit entry are called has a name in the administration: the
frontend's `features/admin/audit/names.ts` lists the names, and its own test demands a de
and an en word for each. Here they are read from the code: the literal details of every
audit writer, the fields a change compares (`snapshot`, the `…FIELDS` and `_AUDITED`
tuples beside it) and the request bodies whose field names are recorded as they are."""

import ast
import re
from pathlib import Path

from app.modules.calendars.subscription_schemas import SubscriptionUpdate
from app.modules.mail.schemas import MailboxChangeIn

APP = Path(__file__).resolve().parents[1] / "app"
NAMES = Path(__file__).resolve().parents[2] / "frontend/src/features/admin/audit/names.ts"
COMPARED = re.compile(r"^(_?FIELDS|_AUDITED(_FIELDS)?|STORED_FIELDS|SERIES_FIELDS|PRESENTATION)$")
WRITERS = {"record", "record_system", "_record", "_audit", "audit"}
# Said by the entry itself (whom and what it concerns) or never shown.
NOT_SHOWN = {"member_id"}


def _strings(node: ast.AST) -> set[str]:
    return {
        n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }


def _called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def _keys(node: ast.AST | None) -> set[str]:
    """The names a dict literal writes (`{**more, "name": …}` too)."""
    if not isinstance(node, ast.Dict):
        return set()
    return {k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}


def _in_details(function: ast.AST) -> set[str]:
    """Names a function puts into its variable `details` before recording it."""
    found: set[str] = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Assign | ast.AnnAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and target.id == "details":
                    found |= _keys(node.value)
                if isinstance(target, ast.Subscript) and ast.unparse(target.value) == "details":
                    found |= _strings(target.slice)
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "details.update":
            found |= {key for arg in node.args for key in _keys(arg)}
    return found


def _built(tree: ast.AST) -> set[str]:
    """`_in_details` of every function that writes to the log, and what a function whose
    name says details hands back."""
    found: set[str] = set()
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        inside = list(ast.walk(function))
        if any(isinstance(n, ast.Call) and _called(n) in WRITERS for n in inside):
            found |= _in_details(function)
        if "details" in function.name:
            found |= {k for n in inside if isinstance(n, ast.Return) for k in _keys(n.value)}
    return found


def _written() -> set[str]:
    found = set(MailboxChangeIn.model_fields) | set(SubscriptionUpdate.model_fields)
    for path in APP.rglob("*.py"):
        source = path.read_text()
        if not re.search(r"audit\.recorder|STORED_FIELDS|\.audit\(", source):
            continue
        tree = ast.parse(source)
        found |= _built(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and COMPARED.match(t.id) for t in node.targets
            ):
                keys = node.value.keys if isinstance(node.value, ast.Dict) else [node.value]
                for key in keys:
                    found |= _strings(key) if key else set()
            if isinstance(node, ast.Call) and _called(node) == "snapshot":
                found |= {s for arg in node.args[1:] for s in _strings(arg)}
            if isinstance(node, ast.Call) and _called(node) in WRITERS:
                for arg in [*node.args, *(k.value for k in node.keywords)]:
                    found |= _keys(arg)
    return found


def test_every_detail_written_is_named_in_the_administration() -> None:
    written = _written() - NOT_SHOWN
    listed = set(re.findall(r"^  '([a-z_]+)',$", NAMES.read_text().split("AUDIT_DETAILS")[1], re.M))
    assert len(written) > 80, "the scan lost its way"
    assert sorted(written - listed) == []
