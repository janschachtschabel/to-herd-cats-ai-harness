"""A page as a concept of an OKF bundle and back: its front matter.

What the app leads is written anew (`title`, `tags`, a draft's `status`, who made the text);
every other property keeps its bytes, so what another tool wrote about its own concept
comes out as it came in. Properties no reader of YAML takes travel as text in a key of our
own: a concept is always valid."""

import json
import re
from dataclasses import dataclass, field

from app.modules.wiki.import_layout import LOCKS, OKF_LOCK, page_title
from app.modules.wiki.models import MAX_PROPERTIES_CHARS
from app.modules.wiki.vault import front_yaml, notes

DEFAULT_TYPE = "Wiki Page"
LOCK = OKF_LOCK
RAW = "x-to-herd-cats-ai-properties"
_UNPRINTED = re.compile("[\x7f-\x9f\ufeff\ufffe\uffff\u2028\u2029]")
_DRAFT = re.compile(r"""(?mi)^["']?status["']?[ \t]*:[ \t]*["']?draft\b""")
# What a lock says where the front matter cannot be read: anything but a plain `false`.
_LOCKED = re.compile(rf"""(?mi)^["']?(?:{"|".join(LOCKS)})["']?[ \t]*:(?![ \t]*false[ \t]*$)""")
_LED = frozenset({"title", "type", "status", "tags", RAW, *LOCKS})


@dataclass(frozen=True, slots=True)
class Concept:
    title: str
    typed: bool = False  # it says its `type`, as every concept must
    draft: bool = False
    no_ai: bool = False
    tags: list[str] = field(default_factory=list)
    properties: str = ""  # the rest of the front matter, as written
    body: str = ""


def quoted(text: str) -> str:
    """A YAML string that JSON reads too."""
    return _UNPRINTED.sub(lambda m: f"\\u{ord(m[0]):04x}", json.dumps(text, ensure_ascii=False))


def write_concept(
    title: str,
    body: str,
    *,
    properties: str = "",
    tags: list[str] | None = None,
    draft: bool = False,
    locked: bool = False,
    generated: tuple[str, str] | None = None,
) -> str:
    """`generated`: (who, when) the text comes from, None to leave what the properties say."""
    data, raw = notes.mapping(properties), ""
    kind = word_of(properties, "type")
    lost = tags and "tags" in names_of(properties) and _names(_told(properties, "tags")) is None
    typed = kind or _told(properties, "type") is None
    if data is None or lost or not typed or not _by_line(properties):
        data, raw, properties, kind = {}, properties, "", ""
    is_text = isinstance(data.get("type"), str)  # as the format asks; `2024` is a number
    lines = [] if is_text else [f"type: {quoted(kind) if kind else DEFAULT_TYPE}"]
    lines.append(f"title: {quoted(title)}")
    if tags:
        lines += ["tags:", *(f"  - {quoted(tag)}" for tag in tags)]
    if draft:
        lines.append("status: draft")
    if generated:
        lines.append(f"generated: {{by: {quoted(generated[0])}, at: {quoted(generated[1])}}}")
    if locked:
        lines.append(f"{LOCK}: true")
    if raw:
        lines.append(f"{RAW}: {quoted(raw)}")
    led = {"title", LOCK, RAW}
    led |= {"tags"} if tags else set()
    led |= {"status"} if draft or _word(data.get("status")).lower() == "draft" else set()
    led |= {"generated"} if generated else set()
    led |= set() if is_text else {"type"}
    if rest := notes.rest(properties, led):
        lines.append(rest)
    return "\n".join(["---", *lines, "---", body])


def _by_line(properties: str) -> bool:
    """Whether each property begins a line with its name, so that others can stand beside
    it: `{a: 1}` and `? a` do not."""
    return all(
        name is not None or all(not line.strip() or line.startswith("#") for line in lines)
        for name, lines in notes.segments(properties)
    )


def read_concept(text: str, stem: str) -> Concept:
    """The concept in the file `<stem>.md`. One whose front matter cannot be read keeps it
    as written; it is a draft and locked when it seems to say so."""
    front, body = notes.split(text)
    if len(notes.rest(front, _LED)) > MAX_PROPERTIES_CHARS:
        front = notes.rest(front, {"generated"})  # what an export added to a full page
    said = _said(front)
    if said is None:
        draft = _DRAFT.search(front) is not None
        locked = _LOCKED.search(front) is not None
        return Concept(page_title({}, body, stem), False, draft, locked, [], front, body)
    status, kind, names = (
        _word(said.get("status")).lower(),
        _word(said.get("type")),
        _names(said.get("tags")),
    )
    led = {"title", RAW, *LOCKS}
    led |= {"status"} if status == "draft" else set()
    led |= {"type"} if said.get("type") is None or kind == DEFAULT_TYPE else set()
    led |= {"tags"} if names is not None else set()
    raw = said.get(RAW)
    return Concept(
        title=page_title({"title": " ".join(_word(said.get("title")).split())}, body, stem),
        typed=bool(kind),
        draft=status == "draft",
        no_ai=any(name in said and _word(said[name]).lower() != "false" for name in LOCKS),
        tags=names or [],
        properties=raw if isinstance(raw, str) else notes.rest(front, led),
        body=body,
    )


def names_of(front: str) -> set[str]:
    """The properties a front matter names, told line by line: whatever they say."""
    return {name for name, _ in notes.segments(front) if name is not None}


def word_of(front: str, name: str) -> str:
    """The one word or sentence a property says, empty for anything else."""
    return _word(_told(front, name))


def _told(front: str, name: str) -> object:
    """What one property says; None for nothing, a mapping for what cannot be read."""
    for found, lines in notes.segments(front):
        if found == name:
            try:
                return _value(lines)
            except ValueError:
                return {}
    return None


def description(properties: str) -> str:
    """The one sentence a page says about itself."""
    return " ".join(word_of(properties, "description").split())


def _said(front: str) -> dict[object, object] | None:
    """What the front matter says, None when it cannot be read. What the app leads is read
    on its own, as text: a title may be `No`, and beside a page's many properties there is
    room for what the app writes."""
    data = notes.mapping(notes.rest(front, _LED))
    if data is None:
        return None
    seen: set[object] = set()
    for name, lines in notes.segments(front):
        if name in _LED:
            if name in seen:
                return None
            seen.add(name)
            try:
                data[name] = _value(lines, limit=6 * MAX_PROPERTIES_CHARS + 100)
            except ValueError:
                return None
    return data


def _value(lines: list[str], limit: int = MAX_PROPERTIES_CHARS) -> object:
    data = front_yaml.load("\n".join(lines), texts=True, limit=limit)
    if not isinstance(data, dict) or len(data) != 1:
        raise ValueError("no property")
    value: object = next(iter(data.values()))
    return value


def _word(value: object) -> str:
    return str(value).strip() if isinstance(value, str | int | float) else ""


def _names(tags: object) -> list[str] | None:
    """A scalar is one tag, never split; None for what names no tags."""
    if tags is None:
        return []
    found = [tag for tag in tags if tag is not None] if isinstance(tags, list) else [tags]
    if not all(isinstance(tag, str | int | float) for tag in found):
        return None
    return list(dict.fromkeys(filter(None, map(_word, found))))
