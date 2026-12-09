"""The Drive stub's reading of a `files.list` query (`q`), as Google documents it for
the terms the client sends: `'<id>' in parents`, `fullText contains '<text>'`,
`name contains '<text>'`, `trashed = true|false`, `mimeType = '<type>'` (or `!=`),
joined by `and`, `or`, `not` and parentheses. Strings are in single quotes with `\\'`
and `\\\\` as their only escapes; anything else is `ValueError` (the stub answers 400),
so a query the client spelled wrong never matches by accident."""

import re
from collections.abc import Callable
from dataclasses import dataclass

_TOKEN = re.compile(r"\s*(?:(?P<str>'(?:[^'\\]|\\.)*')|(?P<op>!=|=|\(|\))|(?P<word>[A-Za-z]+))")


@dataclass(frozen=True, slots=True)
class Item:
    """What a query is judged on."""

    name: str
    text: str
    parents: tuple[str, ...]
    trashed: bool
    mime: str


type Test = Callable[[Item], bool]


def _unquote(raw: str) -> str:
    body, out, i = raw[1:-1], [], 0
    while i < len(body):
        if body[i] == "\\":
            if i + 1 >= len(body) or body[i + 1] not in "'\\":
                raise ValueError("unknown escape")
            out.append(body[i + 1])
            i += 2
        else:
            out.append(body[i])
            i += 1
    return "".join(out)


def tokens(q: str) -> list[tuple[str, str]]:
    found, at = [], 0
    while at < len(q):
        if q[at:].strip() == "":
            break
        match = _TOKEN.match(q, at)
        if match is None:
            raise ValueError("unreadable query")
        kind = match.lastgroup
        assert kind is not None
        value = match.group(kind)
        found.append((kind, _unquote(value) if kind == "str" else value))
        at = match.end()
    return found


class _Parser:
    def __init__(self, q: str, searched: list[str]) -> None:
        self.items = tokens(q)
        self.at = 0
        self.searched = searched

    def peek(self) -> tuple[str, str] | None:
        return self.items[self.at] if self.at < len(self.items) else None

    def take(self, kind: str, value: str | None = None) -> str:
        token = self.peek()
        if token is None or token[0] != kind or (value is not None and token[1] != value):
            raise ValueError("unexpected token")
        self.at += 1
        return token[1]

    def either(self) -> Test:
        tests = [self.both()]
        while self.peek() == ("word", "or"):
            self.at += 1
            tests.append(self.both())
        return lambda item: any(t(item) for t in tests)

    def both(self) -> Test:
        tests = [self.unary()]
        while self.peek() == ("word", "and"):
            self.at += 1
            tests.append(self.unary())
        return lambda item: all(t(item) for t in tests)

    def unary(self) -> Test:
        if self.peek() == ("word", "not"):
            self.at += 1
            inner = self.unary()
            return lambda item: not inner(item)
        if self.peek() == ("op", "("):
            self.at += 1
            inner = self.either()
            self.take("op", ")")
            return inner
        return self.atom()

    def atom(self) -> Test:
        token = self.peek()
        if token is not None and token[0] == "str":
            value = self.take("str")
            self.take("word", "in")
            self.take("word", "parents")
            return lambda item: value in item.parents
        term = self.take("word")
        if term in ("fullText", "name"):
            self.take("word", "contains")
            text = self.take("str")
            self.searched.append(text)
            if term == "name":
                return lambda item: text.lower() in item.name.lower()
            return lambda item: text.lower() in f"{item.name}\n{item.text}".lower()
        if term == "trashed":
            self.take("op", "=")
            flag = self.take("word")
            if flag not in ("true", "false"):
                raise ValueError("not a boolean")
            return lambda item: item.trashed == (flag == "true")
        if term == "mimeType":
            op = self.take("op")
            mime = self.take("str")
            if op not in ("=", "!="):
                raise ValueError("unknown operator")
            return lambda item: (item.mime == mime) == (op == "=")
        raise ValueError("unknown term")


def parse(q: str, searched: list[str]) -> Test:
    """The query's test; texts searched for are appended to `searched` as decoded."""
    parser = _Parser(q, searched)
    test = parser.either()
    if parser.peek() is not None:
        raise ValueError("trailing tokens")
    return test
