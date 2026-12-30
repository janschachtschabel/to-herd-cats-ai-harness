"""A note's text: its properties (YAML front matter), what of them the app leads, and the
body. What the app does not lead stays byte for byte, comments and broken YAML too."""

import json
import re
from collections.abc import Iterator, Set
from dataclasses import dataclass, field, replace

import yaml

from app.modules.wiki.models import MAX_PROPERTIES_CHARS
from app.modules.wiki.vault import code
from app.modules.wiki.vault.names import titled

_FENCE = "---"
_KEY = re.compile(
    r"""^(?:"([^"]+)"\s*|'([^']+)'\s*|([^\s#'"\-\[{:][^:#]*|-[^\s:][^:#]*)):(?:\s|$)"""
)
# Obsidian's own rule: what may stand in a tag, one character at least no digit.
_NO_TAG = "\u2000-\u206f\u2e00-\u2e7f'!\"#$%&()*+,.:;<=>?@^`{|}~\\[\\]\\\\\\s"
_TAG = re.compile(rf"(?:^|(?<=\s))#([^{_NO_TAG}]+)")
_NO_TAG_RUN = re.compile(rf"[{_NO_TAG}]+")
_PLAIN_TAG = re.compile(r"[^\W\d][\w/-]*")
_BRACKETS = re.compile(r"[\[\]{}]")
# What a YAML escape can say and no database or answer takes.
_UNSTORED = re.compile("[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]")
_MAX_NESTING = 20
_NESTED_BLOCKS = re.compile(r"(?m)^[ \t]*(?:[-?][ \t]+){21}")
_YAML_WORDS = {"true", "false", "null", "yes", "no", "on", "off", "y", "n"}


@dataclass(frozen=True, slots=True)
class Note:
    title: str | None = None  # only one the file name came from
    draft: bool = False
    no_ai: bool = False
    tags: list[str] = field(default_factory=list)
    properties: str = ""  # the rest of the front matter, as written
    body: str = ""


def read_note(text: str, stem: str, *, keep: Set[str] = frozenset()) -> Note:
    """The note in the file `<stem>.md`; properties named in `keep` are read, and stay
    among the others as written."""
    text = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    front, body = split_front(text)
    title, draft, no_ai, tags = None, False, False, list[str]()
    rest: list[str] = []
    for name, lines in _segments(front):
        if name in keep:
            rest.extend(lines)
        if name == "tags" and (found := _tags("\n".join(lines))) is not None:
            tags = found
        elif name == "title" and "title" not in keep and _is_title(lines, stem):
            title = _word(lines)
        elif name == "status" and (_word(lines) or "").lower() == "draft":
            draft = True
        elif name == "no_ai":
            no_ai = (_word(lines) or "").lower() != "false"
        elif name not in keep:
            rest.extend(lines)
    return Note(title, draft, no_ai, tags, "\n".join(rest).strip("\n"), body)


def _is_title(lines: list[str], stem: str) -> bool:
    """Whether the property says a page's title that the file name cannot; one that
    repeats it is the person's own."""
    given = _word(lines)
    return given is not None and given != stem and titled(stem, given)


def said(note: Note, body: str) -> Note:
    """What a note says, however its writer put it down, to compare it: its tags in one
    order, those in the text among them; `body` its text with links as the app writes them."""
    tags = {vault_tag(tag).lower() for tag in (*note.tags, *inline_tags(body))}
    return replace(note, tags=sorted(tags - {""}), body=body)


def write_note(note: Note) -> str:
    kept = {name for name, _ in _segments(note.properties)}
    lines: list[str] = []
    if note.title is not None:
        lines.append(f"title: {json.dumps(note.title, ensure_ascii=False)}")
    if note.tags and "tags" not in kept:
        lines.append(tags_property(note.tags))
    if note.draft:
        lines.append("status: draft")
    if note.no_ai:
        lines.append("no_ai: true")
    if note.properties:
        dropped = {"title"} if note.title is not None else set()
        dropped |= {"status"} if note.draft else set()
        for name, segment in _segments(note.properties):
            lines += [] if name in dropped else segment
    if not lines and split_front(note.body)[1] == note.body:
        return note.body
    return "\n".join([_FENCE, *lines, _FENCE, note.body])


def inline_tags(body: str) -> list[str]:
    """`#tags` in the text, each once, as first written."""
    where = code.Code(body)
    found: dict[str, str] = {}
    for match in _TAG.finditer(body):
        tag = match[1].strip("/")
        if tag and not tag.isdigit() and not where.holds(match.start(1)):
            found.setdefault(tag.lower(), tag)
    return list(found.values())


def vault_tag(name: str) -> str:
    """A tag of the app as Obsidian can write it."""
    return _NO_TAG_RUN.sub("-", name).strip("-/")


def listed(properties: str) -> list[tuple[str, list[str]]] | None:
    """The properties for reading, None when they are no YAML mapping."""
    try:
        data = _yaml(properties) if properties.strip() else {}
        if not isinstance(data, dict):
            return None
        return [(_shown(name), _values(value)) for name, value in data.items()]
    except ValueError:
        return None


def rest(front: str, led: Set[str]) -> str:
    """The front matter without the keys in `led`."""
    lines = [line for name, segment in _segments(front) if name not in led for line in segment]
    return "\n".join(lines).strip("\n")


def front_of(text: str) -> str:
    """The front matter of a text, empty without one."""
    return split_front(text.removeprefix("\ufeff").replace("\r\n", "\n"))[0]


def tags_property(tags: list[str]) -> str:
    return "\n".join(["tags:", *(f"  - {_quoted(tag)}" for tag in tags)])


def mapping(front: str) -> dict[object, object] | None:
    """The front matter as data, None when it is no YAML mapping, says a key twice or
    holds a line that would end it."""
    names = [name for name, _ in _segments(front) if name is not None]
    if closes(front) or len(names) != len(set(names)):
        return None
    try:
        data = _yaml(front) if front.strip() else {}
        str(data)  # a number may have more digits than Python writes
    except ValueError:
        return None
    return {} if data is None else data if isinstance(data, dict) else None


def closes(properties: str) -> bool:
    """Whether a line would end the front matter before its end."""
    return any(line.rstrip() == _FENCE for line in properties.split("\n"))


def _values(value: object) -> list[str]:
    if value is None:
        return []
    return [_shown(v) for v in value] if isinstance(value, list) else [_shown(value)]


def _yaml(text: str) -> object:
    """The YAML read safely; `ValueError` for what no person writes: aliases (a few bytes
    can stand for gigabytes), deep nesting (its reading grows with the square), and more
    than a page keeps."""
    if len(text) > MAX_PROPERTIES_CHARS:
        raise ValueError("too long")
    depth = deepest = 0
    for char in _BRACKETS.findall(text):
        depth += 1 if char in "[{" else -1
        deepest = max(deepest, depth)
    if deepest > _MAX_NESTING or _NESTED_BLOCKS.search(text):
        raise ValueError("nested too deep")
    try:
        if any(isinstance(e, yaml.AliasEvent) for e in yaml.parse(text, yaml.SafeLoader)):
            raise ValueError("an alias")
        return yaml.safe_load(text)
    except (yaml.YAMLError, RecursionError, ArithmeticError, LookupError) as error:
        raise ValueError("no YAML") from error
    except (AttributeError, TypeError) as error:  # its readers of `!!bool x`, `!!timestamp x`
        raise ValueError("no YAML") from error


def _shown(value: object) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, dict | list):
        value = json.dumps(value, ensure_ascii=False, default=str, skipkeys=True)
    return "" if value is None else _UNSTORED.sub("", str(value))


def split_front(text: str) -> tuple[str, str]:
    """(front matter, body); without one the text is the body."""
    if not text.startswith(f"{_FENCE}\n"):
        return "", text
    end = text.find(f"\n{_FENCE}", len(_FENCE))
    while end != -1:
        after = end + 1 + len(_FENCE)
        line_end = text.find("\n", after)
        rest = text[after:] if line_end == -1 else text[after:line_end]
        if not rest.strip():
            front = text[len(_FENCE) + 1 : end + 1].rstrip("\n")
            if front.strip() and all(name is None for name, _ in _segments(front)):
                return "", text  # between two rules stands text, no property
            return front, "" if line_end == -1 else text[line_end + 1 :]
        end = text.find(f"\n{_FENCE}", after)
    return "", text


def _segments(front: str) -> Iterator[tuple[str | None, list[str]]]:
    """The front matter by top-level key, each with the lines that belong to it."""
    if not front:
        return
    name: str | None = None
    lines: list[str] = []
    for line in front.split("\n"):
        match = _KEY.match(line)
        if match or line.startswith("#"):
            if lines:
                yield name, lines
            name = (match[1] or match[2] or match[3]).strip() if match else None
            lines = [line]
        else:
            lines.append(line)
    yield name, lines


def _loaded(text: str) -> object:
    try:
        data = _yaml(text)
        str(data)  # a number may have more digits than Python writes
    except ValueError:
        return None
    return next(iter(data.values())) if isinstance(data, dict) and len(data) == 1 else None


def _word(lines: list[str]) -> str | None:
    value = _loaded("\n".join(lines))
    return None if value is None or isinstance(value, dict | list) else _shown(value)


def _tags(segment: str) -> list[str] | None:
    """The tags a `tags` property names, None when it names something else."""
    value = _loaded(segment)
    if value is None:
        return [] if segment.partition(":")[2].strip() in ("", "null", "~", "[]") else None
    if isinstance(value, str):
        value = re.split(r"[,\s]+", value)
    if not isinstance(value, list):
        value = [value]
    if any(isinstance(item, dict | list) for item in value):
        return None
    names = (_shown(item).strip().removeprefix("#") for item in value)
    return list(dict.fromkeys(name for name in names if name))


def _quoted(tag: str) -> str:
    if _PLAIN_TAG.fullmatch(tag) and tag.lower() not in _YAML_WORDS:
        return tag
    return json.dumps(tag, ensure_ascii=False)
