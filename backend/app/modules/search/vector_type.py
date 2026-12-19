"""`herd_vector.vector(n)` as a column type (plan M5 rest decision 16), without the
pgvector package: a vector goes to PostgreSQL as its text form `[a,b,...]`, cast in
the statement, and comes back as that text, read into floats. The schema is named
in every use, so nothing depends on a `search_path` (`core/vector_extension.py`)."""

from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import String, cast, type_coerce
from sqlalchemy.engine import Dialect
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.types import TypeDecorator, UserDefinedType

from app.core.vector_extension import SCHEMA


def as_text(values: Sequence[float]) -> str:
    return "[" + ",".join(repr(float(v)) for v in values) + "]"


def from_text(value: str) -> list[float]:
    inner = value.strip()[1:-1]
    return [float(v) for v in inner.split(",")] if inner else []


class _AsText(TypeDecorator[Sequence[float]]):
    """The bound value: a vector written as its text form."""

    impl = String
    cache_ok = True

    def process_bind_param(self, value: Sequence[float] | None, dialect: Dialect) -> str | None:
        return None if value is None else as_text(value)


class Vector(UserDefinedType[list[float]]):
    cache_ok = True

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension

    def get_col_spec(self, **kw: Any) -> str:
        return f"{SCHEMA}.vector({self.dimension})"

    def bind_expression(self, bindvalue: Any) -> ColumnElement[list[float]]:
        return cast(type_coerce(bindvalue, _AsText()), self)

    def result_processor(self, dialect: Dialect, coltype: object) -> Callable[[Any], Any]:
        def process(value: Any) -> list[float] | None:
            return None if value is None else from_text(value)

        return process
