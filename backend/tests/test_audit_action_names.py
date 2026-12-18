"""Every action the backend writes into the audit log has a name in the
administration (plan Schlusspaket Task 8, Task 7's A1/A2): the frontend's
`features/admin/audit/actions.ts` lists them, and its own test demands a de and an en
name for each. Here the actions are read from the code: the action argument of every
call of an audit writer (`record`, `record_system`, the helpers that pass theirs on),
as a literal, a constant, a local name, a conditional or a parameter its callers fill."""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app"
FRONTEND = Path(__file__).resolve().parents[2] / "frontend/src/features/admin/audit/actions.ts"
ACTION = re.compile(r"^[a-z_]+\.[a-z_]+$")
WRITERS = {"record": 2, "record_system": 2}
RECORDER = "app.modules.audit.recorder"


def _name(func: ast.expr) -> str | None:
    if isinstance(func, ast.Attribute):
        return func.attr
    return func.id if isinstance(func, ast.Name) else None


class _Code:
    def __init__(self) -> None:
        self.calls: dict[str, list[tuple[ast.Call, ast.AST | None, str]]] = {}
        self.constants: dict[str, dict[str, set[str]]] = {}
        self.imports: dict[str, dict[str, str]] = {}
        for path in APP.rglob("*.py"):
            module = "app." + ".".join(path.relative_to(APP).with_suffix("").parts)
            self._index(module.removesuffix(".__init__"), ast.parse(path.read_text()))

    def _index(self, module: str, tree: ast.Module) -> None:
        code = self
        constants = self.constants.setdefault(module, {})
        imports = self.imports.setdefault(module, {})
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    imports[alias.asname or alias.name] = node.module

        class Visitor(ast.NodeVisitor):
            owner: ast.FunctionDef | ast.AsyncFunctionDef | None = None

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                self._inside(node)

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                self._inside(node)

            def _inside(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
                outer, self.owner = self.owner, node
                self.generic_visit(node)
                self.owner = outer

            def visit_Call(self, node: ast.Call) -> None:
                if name := _name(node.func):
                    code.calls.setdefault(name, []).append((node, self.owner, module))
                self.generic_visit(node)

            def visit_Assign(self, node: ast.Assign) -> None:
                pairs: list[tuple[ast.expr, ast.expr]] = [(t, node.value) for t in node.targets]
                for target in node.targets:
                    if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                        pairs += list(zip(target.elts, node.value.elts, strict=False))
                for left, right in pairs if self.owner is None else []:
                    if (
                        isinstance(left, ast.Name)
                        and isinstance(right, ast.Constant)
                        and isinstance(right.value, str)
                        and ACTION.match(right.value)
                    ):
                        constants.setdefault(left.id, set()).add(right.value)
                self.generic_visit(node)

        Visitor().visit(tree)

    def actions(self) -> tuple[set[str], list[str]]:
        found: set[str] = set()
        unknown: list[str] = []
        followed: set[tuple[int, str]] = set()
        seen_locals: set[tuple[int, str]] = set()

        def resolve(expr: ast.expr | None, owner: ast.AST | None, module: str) -> None:
            if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
                found.add(expr.value)
            elif isinstance(expr, ast.IfExp):
                resolve(expr.body, owner, module)
                resolve(expr.orelse, owner, module)
            elif isinstance(expr, ast.Name) and isinstance(
                owner, (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                params = [a.arg for a in owner.args.posonlyargs + owner.args.args]
                params += [a.arg for a in owner.args.kwonlyargs]
                local = [
                    node.value
                    for node in ast.walk(owner)
                    if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == expr.id for t in node.targets)
                ]
                if local and (id(owner), expr.id) not in seen_locals:
                    seen_locals.add((id(owner), expr.id))
                    for value in local:
                        resolve(value, owner, module)
                elif local:
                    pass
                elif expr.id in params:
                    follow(owner, expr.id, module)
                elif not constant(expr.id, module):
                    unknown.append(ast.unparse(expr))
            elif isinstance(expr, ast.Name) and constant(expr.id, module):
                pass
            else:
                unknown.append(ast.unparse(expr) if expr is not None else "?")

        def constant(name: str, module: str) -> bool:
            values = self.constants.get(module, {}).get(name)
            if values is None and name in self.imports.get(module, {}):
                values = self.constants.get(self.imports[module][name], {}).get(name)
            found.update(values or ())
            return values is not None

        def follow(function: ast.FunctionDef | ast.AsyncFunctionDef, param: str, home: str) -> None:
            if (id(function), param) in followed:
                return
            followed.add((id(function), param))
            positional = [a.arg for a in function.args.posonlyargs + function.args.args]
            if positional and positional[0] in ("self", "cls"):
                positional = positional[1:]
            for call, owner, module in self.calls.get(function.name, []):
                if function.name.startswith("_") and module != home:
                    continue
                argument = next((k.value for k in call.keywords if k.arg == param), None)
                if argument is None and param in positional:
                    index = positional.index(param)
                    argument = call.args[index] if index < len(call.args) else None
                if argument is not None:
                    resolve(argument, owner, module)

        for writer, index in WRITERS.items():
            for call, owner, module in self.calls.get(writer, []):
                written_here = module == RECORDER and isinstance(call.func, ast.Name)
                imported = self.imports.get(module, {}).get(writer) == RECORDER
                if not (written_here or (imported and isinstance(call.func, ast.Name))):
                    continue
                argument = next((k.value for k in call.keywords if k.arg == "action"), None)
                if argument is None and len(call.args) > index:
                    argument = call.args[index]
                if argument is not None:
                    resolve(argument, owner, module)
        return {a for a in found if ACTION.match(a)}, unknown


def test_every_action_written_is_named_in_the_administration() -> None:
    written, unknown = _Code().actions()
    assert unknown == []
    # Written as rows of their own in `audit/recorder.py`, not through `record`.
    written |= {"space.admin_access", "agent.admin_access", "calendar.private_read"}
    listed = set(re.findall(r"^  '([a-z_]+\.[a-z_]+)',$", FRONTEND.read_text(), re.M))
    assert len(written) > 150, "the scan lost its way"
    assert sorted(written - listed) == []
    assert sorted(listed - written) == []
