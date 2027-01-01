"""The signs and functions a formula may use (`formula_text.FUNCTIONS`), as a
spreadsheet works them out; what would show an error there is a `FormulaProblem`."""

import math
import operator
import re
import statistics
import unicodedata
from collections.abc import Callable, Sequence
from decimal import ROUND_DOWN, ROUND_HALF_UP, ROUND_UP, Decimal
from typing import Any, NamedTuple

from app.modules.office import days
from app.modules.office.formula_text import FormulaProblem

type Value = float | str | bool | None  # None: an empty cell


class Cells(NamedTuple):
    """What the cells of a reference hold, row by row."""

    rows: int
    columns: int
    values: list[Value]


_ORDERS: dict[str, Callable[[Any, Any], bool]] = {
    "=": operator.eq,
    "<>": operator.ne,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
}
_ROUNDS = {"ROUND": ROUND_HALF_UP, "ROUNDUP": ROUND_UP, "ROUNDDOWN": ROUND_DOWN}
_CRITERION = re.compile(r"(<=|>=|<>|<|>|=)?(.*)", re.DOTALL)
_NUMBER = re.compile(r" *([+-]?\d+(?:\.\d+)?(?:E[+-]?\d+)?)(%?) *", re.ASCII | re.IGNORECASE)


def number(value: Value) -> float:
    if value is None:
        return 0.0
    if isinstance(value, str):
        raise FormulaProblem(f'it calculates with the text "{value[:40]}"')
    return float(value)


def truth(value: Value) -> bool:
    return number(value) != 0


def text(value: Value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return value if isinstance(value, str) else format(value, ".15g").upper()


def compare(sign: str, left: Value, right: Value) -> bool:
    return _ORDERS[sign](_rank(left, right), _rank(right, left))


def _rank(value: Value, other: Value) -> tuple[int, float | tuple[str, str]]:
    """Numbers before texts before truth values; an empty cell is the other's nothing."""
    if value is None:
        if isinstance(other, str):
            return _rank("", other)
        return (2, 0.0) if isinstance(other, bool) else (0, 0.0)
    if isinstance(value, bool):
        return (2, float(value))
    return (1, _word(value)) if isinstance(value, str) else (0, _seen(value))


def _word(value: str) -> tuple[str, str]:
    """An ä stands beside the a, as in a dictionary, and is still another letter. Only a
    text's beginning is taken apart: it is dear, and nobody orders texts by more."""
    folded = value.casefold()
    parts = unicodedata.normalize("NFD", folded[:255])
    return "".join(sign for sign in parts if not unicodedata.combining(sign)), folded


def _seen(value: float) -> float:
    """A number as a spreadsheet compares and rounds it, by 15 digits: 0.1+0.2 is 0.3."""
    return value if value.is_integer() else float(f"{value:.15g}")


def _sum(left: float, right: float) -> float:
    """What is only the noise of two numbers that cancel out is nothing."""
    total = left + right
    if left.is_integer() and right.is_integer():
        return total
    return 0.0 if abs(total) < max(abs(left), abs(right)) * 2**-48 else total


def combine(sign: str, sides: Sequence[Value]) -> float | str:
    if sign == "&":
        joined = text(sides[0]) + text(sides[1])
        if len(joined) > 32_767:
            raise FormulaProblem("the text it makes is too long for a cell")
        return joined
    numbers = [number(side) for side in sides]
    if sign == "neg":
        return -numbers[0] or 0.0  # never -0
    if sign == "%":
        return numbers[0] / 100
    left, right = numbers
    if sign == "/":
        if right == 0:
            raise FormulaProblem("it divides by zero; guard it, like IF(B2=0,0,A2/B2)")
        return left / right
    if sign == "^":
        return _power(left, right)
    return left * right if sign == "*" else _sum(left, right if sign == "+" else -right)


def _power(base: float, exponent: float) -> float:
    try:
        result = base**exponent
    except ZeroDivisionError:
        result = 0j
    if isinstance(result, complex) or (base == 0 and exponent == 0):
        raise FormulaProblem("this power has no result")
    return float(result)


def call(name: str, arguments: Sequence[Value | Cells]) -> float | str | bool:
    if name in ("SUMIF", "AVERAGEIF", "COUNTIF"):
        return _conditional(name, arguments)
    if name == "COUNT":
        return float(len(_numbers(arguments, strict=False)))
    if name == "COUNTA":
        return float(sum(value is not None for value in _all(arguments)))
    if name in ("AND", "OR"):
        truths = [value != 0 for value in _numbers(arguments, truths=True)]
        if not truths:
            raise FormulaProblem(f"{name} has nothing to judge")
        return all(truths) if name == "AND" else any(truths)
    if name in ("NOT", "ABS", *_ROUNDS):
        single = [_one(argument) for argument in arguments]
        if name == "NOT":
            return not truth(single[0])
        if name == "ABS":
            return abs(number(single[0]))
        return _rounded(number(single[0]), number(single[1]), _ROUNDS[name])
    return _gathered(name, _numbers(arguments))


def _gathered(name: str, numbers: list[float]) -> float:
    if name == "SUM":
        return math.fsum(numbers)
    if not numbers:
        if name in ("MIN", "MAX"):
            return 0.0
        raise FormulaProblem(f"{name} finds no number in the cells it names")
    if name == "AVERAGE":
        return math.fsum(numbers) / len(numbers)
    if name == "MEDIAN":
        return statistics.median(numbers)
    return min(numbers) if name == "MIN" else max(numbers)


def _all(arguments: Sequence[Value | Cells]) -> list[Value]:
    values: list[Value] = []
    for argument in arguments:
        values.extend(argument.values if isinstance(argument, Cells) else [argument])
    return values


def _numbers(
    arguments: Sequence[Value | Cells], *, strict: bool = True, truths: bool = False
) -> list[float]:
    """The numbers among cells (texts and empty ones passed over, truth values too but
    where `truths` are what is asked); a value written into the call must be one."""
    numbers: list[float] = []
    for argument in arguments:
        if isinstance(argument, Cells):
            numbers.extend(
                float(value)
                for value in argument.values
                if isinstance(value, int | float) and (truths or not isinstance(value, bool))
            )
        elif strict or not isinstance(argument, str):
            numbers.append(number(argument))
    return numbers


def _one(argument: Value | Cells) -> Value:
    if not isinstance(argument, Cells):
        return argument
    if len(argument.values) != 1:
        raise FormulaProblem("a range stands where one cell is needed")
    return argument.values[0]


def _rounded(value: float, digits: float, how: str) -> float:
    places = int(digits)
    if not -15 <= places <= 15:
        raise FormulaProblem("it rounds to too many digits")
    if not math.isfinite(value) or abs(value) >= 1e15:
        return value
    # What is seen, not the binary value: 1.005 rounds to 1.01.
    return float(Decimal(repr(_seen(value))).quantize(Decimal(1).scaleb(-places), rounding=how))


def _conditional(name: str, arguments: Sequence[Value | Cells]) -> float:
    asked = arguments[0]
    if not isinstance(asked, Cells):
        raise FormulaProblem(f"{name} begins with a range")
    fits = _criterion(_one(arguments[1]))
    if name == "COUNTIF":
        return float(sum(fits(value) for value in asked.values))
    counted = arguments[2] if len(arguments) > 2 else asked
    if not isinstance(counted, Cells) or counted[:2] != asked[:2]:
        raise FormulaProblem(f"the two ranges of {name} differ in size")
    chosen = [
        value
        for value, by in zip(counted.values, asked.values, strict=True)
        if fits(by) and isinstance(value, int | float) and not isinstance(value, bool)
    ]
    return _gathered("SUM" if name == "SUMIF" else "AVERAGE", [float(one) for one in chosen])


def _criterion(wanted: Value) -> Callable[[Value], bool]:
    if isinstance(wanted, bool):
        return lambda value: value is wanted
    if not isinstance(wanted, str):
        return _by_number("=", wanted or 0.0)
    found = _CRITERION.fullmatch(wanted)
    assert found is not None  # the pattern takes every text
    sign, rest = found[1] or "=", found[2]
    if any(mark in rest for mark in "*?~"):
        raise FormulaProblem("patterns with * or ? are not supported in a condition")
    if (read := _read_as_number(rest)) is not None:
        return _by_number(sign, read)
    if sign == "=" and rest.upper() in ("TRUE", "FALSE"):
        return _criterion(rest.upper() == "TRUE")
    target = _word(rest)

    def fits(value: Value) -> bool:
        if isinstance(value, str) or (value is None and not rest):
            return _ORDERS[sign](_word(value or ""), target)
        return sign == "<>"

    return fits


def _read_as_number(value: str) -> float | None:
    found = _NUMBER.fullmatch(value)
    if found is None:
        return days.read(value)
    return float(found[1]) / (100 if found[2] else 1)


def _by_number(sign: str, target: float) -> Callable[[Value], bool]:
    """Equal to it is a text that reads as the number, too (an article's number in a text
    column); larger or smaller only numbers are."""
    target = _seen(target)
    equal = sign in ("=", "<>")

    def fits(value: Value) -> bool:
        if equal and isinstance(value, str) and (read := _read_as_number(value)) is not None:
            value = read
        if isinstance(value, int | float) and not isinstance(value, bool):
            return _ORDERS[sign](_seen(value), target)
        return sign == "<>"

    return fits
