"""A spreadsheet formula read into a tree (spec 2027-01-01), pure: English function
names, commas between arguments, a point in numbers. What is not named here is refused
with words the writer can act on, so nothing that reaches outside the workbook
(WEBSERVICE, HYPERLINK, DDE, another file) ever stands in a file."""

import math
import re
from dataclasses import dataclass
from typing import NamedTuple

from app.modules.office.signs import plain

MAX_LENGTH = 1_000
MAX_DEPTH = 40
MAX_OPERATIONS = 100
MAX_TEXT = MAX_ARGUMENTS = 255  # Excel refuses a file with more
# Name -> least and most arguments (None: any number).
FUNCTIONS: dict[str, tuple[int, int | None]] = {
    "SUM": (1, None),
    "AVERAGE": (1, None),
    "MEDIAN": (1, None),
    "MIN": (1, None),
    "MAX": (1, None),
    "COUNT": (1, None),
    "COUNTA": (1, None),
    "ROUND": (2, 2),
    "ROUNDUP": (2, 2),
    "ROUNDDOWN": (2, 2),
    "ABS": (1, 1),
    "IF": (2, 3),
    "AND": (1, None),
    "OR": (1, None),
    "NOT": (1, 1),
    "SUMIF": (2, 3),
    "AVERAGEIF": (2, 3),
    "COUNTIF": (2, 2),
}
_TOKEN = re.compile(
    r"""\s*(?:
      (?P<number>\d+(?:\.\d+)?(?:[eE][+-]?\d{1,3})?(?![\w.]))
    | (?P<string>"(?:[^"]|"")*")
    | (?P<ref>\$?(?P<c1>[A-Za-z]{1,3})\$?(?P<r1>[1-9]\d{0,6})
        (?::\$?(?P<c2>[A-Za-z]{1,3})\$?(?P<r2>[1-9]\d{0,6}))?(?![\w.(!:]))
    | (?P<name>[^\W\d][\w.]*)
    | (?P<sign><=|>=|<>|[-+*/^&=<>(),%])
    )""",
    re.VERBOSE | re.ASCII,
)
_SHEET = re.compile(r"\s*(?:'((?:[^']|'')+)'|([^\W\d][\w.]*))!")
COMPARISONS = frozenset({"=", "<>", "<", ">", "<=", ">="})
# How tightly two-sided signs bind; Excel reads every one of them from the left.
_BINDS = dict.fromkeys(COMPARISONS, 1) | {"&": 2, "+": 3, "-": 3, "*": 4, "/": 4, "^": 5}


class FormulaProblem(ValueError):
    """Why a formula is refused, for who wrote it."""


@dataclass(frozen=True, slots=True)
class Literal:
    value: float | str | bool


@dataclass(frozen=True, slots=True)
class Area:
    """Cells of a sheet (None: the formula's own), 1-based; `single`: one cell."""

    sheet: str | None
    top: int
    left: int
    bottom: int
    right: int
    single: bool


@dataclass(frozen=True, slots=True)
class Operation:
    sign: str  # "neg", "pos" and "%" take one side
    sides: tuple["Node", ...]


@dataclass(frozen=True, slots=True)
class Call:
    name: str
    arguments: tuple["Node", ...]


type Node = Literal | Area | Operation | Call


@dataclass(frozen=True, slots=True)
class _Token:
    kind: str
    text: str
    node: Literal | Area | None = None


class Parsed(NamedTuple):
    node: Node
    text: str  # as it is written into the file: names in capitals, sheets in quotes


def parse(formula: str) -> Parsed:
    """A formula that begins with "="."""
    if len(formula) > MAX_LENGTH:
        raise FormulaProblem(f"the formula is longer than {MAX_LENGTH} characters")
    formula = formula.replace("\r\n", "\n")
    if plain(formula) != formula:
        raise FormulaProblem("it holds a sign no spreadsheet can store")
    tokens = _tokens(formula[1:])
    return Parsed(_Parser(tokens).whole(), "=" + "".join(token.text for token in tokens))


def column_number(letters: str) -> int:
    number = 0
    for letter in letters.upper():
        number = number * 26 + ord(letter) - 64
    return number


def column_letters(number: int) -> str:
    letters = ""
    while number:
        number, rest = divmod(number - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def _tokens(text: str) -> list[_Token]:
    tokens = []
    at = 0
    text = text.rstrip()
    while at < len(text):
        sheet = _SHEET.match(text, at)
        found = _TOKEN.match(text, sheet.end() if sheet else at)
        if found is None or (sheet and found["ref"] is None):
            raise FormulaProblem(_unread(text[sheet.end() if sheet else at :].lstrip()))
        tokens.append(_token(found, sheet))
        at = found.end()
    return tokens


def _unread(rest: str) -> str:
    if rest.startswith(";"):
        return "arguments are separated by commas, not semicolons"
    if rest.startswith("["):
        return "references to other files are not allowed"
    if rest.startswith(":") or re.match(r"\$?[A-Za-z]{1,3}:", rest):
        return "a range names its rows, like B2:B10"
    return f'"{rest[:20]}" cannot be read'


def _token(found: re.Match[str], named: re.Match[str] | None) -> _Token:
    if (text := found["number"]) is not None:
        if not math.isfinite(float(text)):
            raise FormulaProblem("it names a number too large for a spreadsheet")
        return _Token("value", text, Literal(float(text)))
    if (text := found["string"]) is not None:
        value = text[1:-1].replace('""', '"')
        if len(value) > MAX_TEXT:
            raise FormulaProblem(f"a text in a formula has at most {MAX_TEXT} characters")
        return _Token("value", text, Literal(value))
    if (text := found["ref"]) is not None:
        if named is None:
            return _Token("ref", text.upper(), _area(found, None))
        # Always in quotes: without them Excel takes a sheet named Q1 for a cell.
        sheet = named[1].replace("''", "'") if named[1] is not None else named[2]
        written = "'" + sheet.replace("'", "''") + f"'!{text.upper()}"
        return _Token("ref", written, _area(found, sheet))
    if (text := found["name"]) is not None:
        if text.upper() in ("TRUE", "FALSE"):
            return _Token("value", text.upper(), Literal(text.upper() == "TRUE"))
        return _Token("name", text.upper())
    return _Token("sign", found["sign"])


def _area(found: re.Match[str], sheet: str | None) -> Area:
    row, column = int(found["r1"]), column_number(found["c1"])
    if found["c2"] is None:
        return Area(sheet, row, column, row, column, single=True)
    other_row, other_column = int(found["r2"]), column_number(found["c2"])
    return Area(
        sheet,
        min(row, other_row),
        min(column, other_column),
        max(row, other_row),
        max(column, other_column),
        single=False,
    )


def _misplaced(token: _Token) -> FormulaProblem:
    hint = " (a decimal number is written with a point)" if token.text == "," else ""
    return FormulaProblem(f'"{token.text[:30]}" is out of place{hint}')


class _Parser:
    def __init__(self, tokens: list[_Token]) -> None:
        self.tokens = tokens
        self.at = 0
        self.depth = 0
        self.operations = 0

    def whole(self) -> Node:
        node = self._side(1)
        if self.at < len(self.tokens):
            raise _misplaced(self.tokens[self.at])
        return node

    def _operation(self, sign: str, *sides: Node) -> Operation:
        self.operations += 1
        if self.operations > MAX_OPERATIONS:
            raise FormulaProblem(f"the formula has more than {MAX_OPERATIONS} operations")
        return Operation(sign, sides)

    def _next(self) -> _Token | None:
        return self.tokens[self.at] if self.at < len(self.tokens) else None

    def _takes(self, sign: str) -> bool:
        token = self._next()
        if token is None or token.kind != "sign" or token.text != sign:
            return False
        self.at += 1
        return True

    def _side(self, least: int) -> Node:
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise FormulaProblem("the formula is nested too deeply")
        node = self._single()
        while True:
            token = self._next()
            binds = _BINDS.get(token.text, 0) if token and token.kind == "sign" else 0
            if token is None or binds < least:
                break
            self.at += 1
            node = self._operation(token.text, node, self._side(binds + 1))
        self.depth -= 1
        return node

    def _single(self) -> Node:
        """A value with its own minus (which binds tighter than ^ in Excel) and %."""
        minus = False
        while True:
            if self._takes("-"):
                minus = not minus
            elif not self._takes("+"):
                break
        node = self._value()
        if minus:
            node = self._operation("neg", node)
        while self._takes("%"):
            node = self._operation("%", node)
        return node

    def _value(self) -> Node:
        token = self._next()
        if token is None:
            raise FormulaProblem("the formula ends too early")
        self.at += 1
        if token.node is not None:
            return token.node
        if token.kind == "name":
            return self._call(token.text)
        if token.text == "(":
            node = self._side(1)
            if not self._takes(")"):
                raise FormulaProblem("a closing parenthesis is missing")
            return node
        raise _misplaced(token)

    def _call(self, name: str) -> Node:
        if not self._takes("(") or name not in FUNCTIONS:
            raise FormulaProblem(
                f'"{name[:30]}" is not known here. Functions: {", ".join(FUNCTIONS)}'
            )
        arguments: list[Node] = []
        if not self._takes(")"):
            arguments.append(self._side(1))
            while self._takes(","):
                arguments.append(self._side(1))
            if not self._takes(")"):
                raise FormulaProblem(f"the arguments of {name} do not end with a parenthesis")
        least, most = FUNCTIONS[name]
        if not least <= len(arguments) <= (most or MAX_ARGUMENTS):
            raise FormulaProblem(f"{name} has the wrong number of arguments")
        return Call(name, tuple(arguments))
