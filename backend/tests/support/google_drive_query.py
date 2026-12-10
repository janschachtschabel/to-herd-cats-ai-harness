"""The Drive stub's reading of a `files.list` query (`q`), as Google documents it for
the terms the client sends: `'<id>' in parents`, `fullText contains '<text>'`,
`name contains '<text>'`, `trashed = true|false`, `mimeType = '<type>'` (or `!=`),
joined by `and`, `or`, `not` and parentheses. `fullText contains` matches as Drive
does (review M11 task 2, R2-6): the text's words, in order, as whole words of the
file's name or text, the last one also as a word's prefix; never inside a word.
Strings are in single quotes with `\\'`
and `\\\\` as their only escapes; anything else is `ValueError` (the stub answers 400),
so a query the client spelled wrong never matches by accident."""

import re
from collections.abc import Callable
from dataclasses import dataclass

_WORD = re.compile(r"\w+")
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


def _words(text: str) -> list[str]:
    return [w.casefold() for w in _WORD.findall(text)]


def full_text(needle: str, haystack: str) -> bool:
    """Whether Drive's `fullText contains` finds `needle` in `haystack`."""
    wanted, words = _words(needle), _words(haystack)
    if not wanted:
        return False
    *whole, last = wanted
    for at in range(len(words) - len(wanted) + 1):
        if words[at : at + len(whole)] == whole and words[at + len(whole)].startswith(last):
            return True
    return False


class _Parser:
    def __init__(self, q: str, searched: list[str], parents: list[str] | None) -> None:
        self.items = tokens(q)
        self.at = 0
        self.searched = searched
        self.parents = parents if parents is not None else []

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
            self.parents.append(value)
            return lambda item: value in item.parents
        term = self.take("word")
        if term in ("fullText", "name"):
            self.take("word", "contains")
            text = self.take("str")
            self.searched.append(text)
            if term == "name":
                return lambda item: text.lower() in item.name.lower()
            return lambda item: full_text(text, f"{item.name}\n{item.text}")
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


def parse(q: str, searched: list[str], parents: list[str] | None = None) -> Test:
    """The query's test; texts searched for are appended to `searched` as decoded, the
    folders named by `in parents` to `parents`."""
    parser = _Parser(q, searched, parents)
    test = parser.either()
    if parser.peek() is not None:
        raise ValueError("trailing tokens")
    return test
