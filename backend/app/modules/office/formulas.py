"""What the formulas of a workbook come to (spec 2027-01-01), pure: every formula is
worked out once, after the cells it names, and its result goes into the file beside it,
so that a preview, a search and a phone's viewer show it. A formula that would show an
error, that names itself or a cell outside the tables is refused with its cell. Work is
counted by cells read and their length, never timed, and so are the texts made."""

import math
from collections.abc import Iterator
from dataclasses import dataclass, field

from app.modules.office import formula_functions as functions
from app.modules.office.formula_functions import Value
from app.modules.office.formula_text import (
    COMPARISONS,
    Area,
    Call,
    FormulaProblem,
    Literal,
    Node,
    Operation,
    column_letters,
    parse,
)

MAX_WORK = 3_000_000
MAX_TEXTS = 2_000_000  # characters all texts of a workbook have together

type Cell = tuple[str, int, int]  # the sheet's folded name, row, column; 1-based


@dataclass(slots=True)
class Grid:
    """A sheet's cells as they will stand in the file; formulas begin with "="."""

    name: str
    rows: int
    columns: int
    values: dict[tuple[int, int], Value] = field(default_factory=dict)
    formulas: dict[tuple[int, int], str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Result:
    text: str
    value: float | str | bool


class CellProblem(ValueError):
    """A cell that cannot be written, in words for who wrote it."""

    def __init__(self, sheet: str, row: int, column: int, why: str) -> None:
        super().__init__(f"{sheet}!{column_letters(column)}{row}: {why}")


def work_out(grids: list[Grid]) -> dict[Cell, Result]:
    return _Workbook(grids).results()


class _Workbook:
    def __init__(self, grids: list[Grid]) -> None:
        self.grids = {grid.name.casefold(): grid for grid in grids}
        self.parsed: dict[Cell, tuple[Node, str]] = {}
        self.done: dict[Cell, Result] = {}
        self.work = 0
        self.texts = sum(
            len(value) for grid in grids for value in grid.values.values() if isinstance(value, str)
        )
        for key, grid in self.grids.items():
            for (row, column), formula in grid.formulas.items():
                cell = (key, row, column)
                try:
                    self.parsed[cell] = parse(formula)
                except FormulaProblem as problem:
                    raise self._at(cell, problem) from None

    def results(self) -> dict[Cell, Result]:
        for cell in self.parsed:
            if cell not in self.done:
                self._settle(cell)
        return self.done

    def _at(self, cell: Cell, problem: Exception) -> CellProblem:
        return CellProblem(self.grids[cell[0]].name, cell[1], cell[2], str(problem))

    def _settle(self, first: Cell) -> None:
        """`first` after all it rests on: a stack of its own, as a column that adds up
        from row to row is thousands of cells deep."""
        under_way = {first}
        stack = [(first, self._needs(first))]
        while stack:
            cell, needs = stack[-1]
            try:
                needed = next(needs, None)
                if needed is None:
                    self.done[cell] = Result(self.parsed[cell][1], self._value_of(cell))
                    under_way.discard(cell)
                    stack.pop()
                elif needed in under_way:
                    raise FormulaProblem("the formula rests on itself (a circular reference)")
                elif needed not in self.done:
                    under_way.add(needed)
                    stack.append((needed, self._needs(needed)))
            except FormulaProblem as problem:
                raise self._at(cell, problem) from None

    def _needs(self, cell: Cell) -> Iterator[Cell]:
        nodes = [self.parsed[cell][0]]
        while nodes:
            node = nodes.pop()
            if isinstance(node, Area):
                key = self._grid_of(node, cell[0])
                if self.grids[key].formulas:
                    yield from (at for at in self._cells(node, key) if at in self.parsed)
            elif isinstance(node, Operation):
                nodes.extend(node.sides)
            elif isinstance(node, Call):
                nodes.extend(node.arguments)

    def _grid_of(self, area: Area, own: str) -> str:
        key = own if area.sheet is None else area.sheet.casefold()
        grid = self.grids.get(key)
        if grid is None:
            raise FormulaProblem(f'there is no sheet named "{area.sheet}"')
        if area.bottom > grid.rows or area.right > grid.columns:
            last = f"{column_letters(grid.columns)}{grid.rows}"
            raise FormulaProblem(
                f'it names cells outside the table of "{grid.name}", which is A1:{last}'
            )
        return key

    def _cells(self, area: Area, key: str) -> Iterator[Cell]:
        self._charge((area.bottom - area.top + 1) * (area.right - area.left + 1))
        for row in range(area.top, area.bottom + 1):
            for column in range(area.left, area.right + 1):
                yield (key, row, column)

    def _charge(self, work: int) -> None:
        self.work += work
        if self.work > MAX_WORK:
            raise FormulaProblem(
                "the formulas read too many cells in all; build a running total on the "
                "row above instead of a growing range"
            )

    def _value_of(self, cell: Cell) -> float | str | bool:
        try:
            value = self._single(self.parsed[cell][0], cell[0])
        except OverflowError:
            raise FormulaProblem("the result is too large") from None
        if isinstance(value, str):
            self.texts += len(value)
            if self.texts > MAX_TEXTS:
                raise FormulaProblem("the texts of the workbook are too long together")
        return value or 0.0 if value is None or isinstance(value, float) else value  # no -0

    def _read(self, at: Cell) -> Value:
        if (result := self.done.get(at)) is not None:
            value: Value = result.value
        else:
            value = self.grids[at[0]].values.get(at[1:])
        if isinstance(value, str) and len(value) >= 32:
            self._charge(len(value) // 32)
        return value

    def _single(self, node: Node, own: str) -> Value:
        value = self._found(node, own)
        if isinstance(value, float) and not math.isfinite(value):
            raise OverflowError
        return value

    def _found(self, node: Node, own: str) -> Value:
        if isinstance(node, Literal):
            return node.value
        if isinstance(node, Area):
            if not node.single:
                raise FormulaProblem("a range stands where one cell is needed")
            self._charge(1)
            return self._read((self._grid_of(node, own), node.top, node.left))
        if isinstance(node, Call):
            return self._call(node, own)
        sides = [self._single(side, own) for side in node.sides]
        if node.sign in COMPARISONS:
            return functions.compare(node.sign, sides[0], sides[1])
        return functions.combine(node.sign, sides)

    def _call(self, call: Call, own: str) -> Value:
        if call.name == "IF":  # only the branch taken, as a spreadsheet does
            if functions.truth(self._single(call.arguments[0], own)):
                return self._single(call.arguments[1], own)
            return self._single(call.arguments[2], own) if len(call.arguments) > 2 else False
        return functions.call(call.name, [self._argument(one, own) for one in call.arguments])

    def _argument(self, node: Node, own: str) -> "Value | functions.Cells":
        if not isinstance(node, Area):
            return self._single(node, own)
        key = self._grid_of(node, own)
        return functions.Cells(
            node.bottom - node.top + 1,
            node.right - node.left + 1,
            [self._read(at) for at in self._cells(node, key)],
        )
