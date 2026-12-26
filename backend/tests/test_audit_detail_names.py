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


def _written() -> set[str]:
    found = set(MailboxChangeIn.model_fields) | set(SubscriptionUpdate.model_fields)
    for path in APP.rglob("*.py"):
        source = path.read_text()
        if "audit.recorder" not in source and "STORED_FIELDS" not in source:
            continue
        for node in ast.walk(ast.parse(source)):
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
                    if isinstance(arg, ast.Dict):
                        found |= {
                            k.value
                            for k in arg.keys
                            if isinstance(k, ast.Constant) and isinstance(k.value, str)
                        }
    return found


def test_every_detail_written_is_named_in_the_administration() -> None:
    written = _written() - NOT_SHOWN
    listed = set(re.findall(r"^  '([a-z_]+)',$", NAMES.read_text().split("AUDIT_DETAILS")[1], re.M))
    assert len(written) > 80, "the scan lost its way"
    assert sorted(written - listed) == []
