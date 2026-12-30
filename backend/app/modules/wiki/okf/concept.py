"""A page as a concept of an OKF bundle and back: its front matter.

What the app leads is written anew (`title`, `tags`, a draft's `status`, who made the text);
every other property keeps its bytes, so what another tool wrote about its own concept
comes out as it came in. Properties no reader of YAML takes travel as text in a key of our
own: a concept is always valid."""

import json
import re
from dataclasses import dataclass, field

from app.modules.wiki.import_layout import page_title
from app.modules.wiki.vault import notes

DEFAULT_TYPE = "Wiki Page"
LOCK = "x-to-herd-cats-ai-locked"
RAW = "x-to-herd-cats-ai-properties"
_UNPRINTED = re.compile("[\x7f-\x9f\ufeff\ufffe\uffff\u2028\u2029]")
_DRAFT = re.compile(r"""(?mi)^status[ \t]*:[ \t]*["']?draft\b""")
_SCALARS = (str, int, float, bool)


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
    kind = (data or {}).get("type")
    if data is None or not (kind is None or (isinstance(kind, str) and kind.strip())):
        data, raw, properties, kind = {}, properties, "", None
    lines = [] if kind else [f"type: {DEFAULT_TYPE}"]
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
    led = {"title", "tags", LOCK, RAW}
    led |= {"status"} if draft else set()
    led |= {"generated"} if generated else set()
    led |= set() if kind else {"type"}
    if rest := notes.rest(properties, led):
        lines.append(rest)
    return "\n".join(["---", *lines, "---", body])


def read_concept(text: str, stem: str) -> Concept:
    """The concept in the file `<stem>.md`. One whose front matter cannot be read keeps it
    as written; it is a draft and locked when it seems to say so."""
    front, body = notes.split_front(
        text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    )
    data = notes.mapping(front)
    if data is None:
        draft = _DRAFT.search(front) is not None
        return Concept(page_title({}, body, stem), False, draft, LOCK in front, [], front, body)
    status, kind, tags = (
        _word(data.get("status")).lower(),
        _word(data.get("type")),
        data.get("tags"),
    )
    led = {"title", LOCK, RAW}
    led |= {"status"} if status in ("draft", "stable") else set()
    led |= {"type"} if kind in ("", DEFAULT_TYPE) else set()
    names = _names(tags)
    led |= {"tags"} if names is not None else set()
    raw = data.get(RAW)
    return Concept(
        title=page_title({"title": " ".join(_word(data.get("title")).split())}, body, stem),
        typed=bool(kind),
        draft=status == "draft",
        no_ai=LOCK in data and _word(data[LOCK]).lower() != "false",
        tags=names or [],
        properties=raw if isinstance(raw, str) else notes.rest(front, led),
        body=body,
    )


def description(properties: str) -> str:
    """The one sentence a page says about itself."""
    return " ".join(_word((notes.mapping(properties) or {}).get("description")).split())


def _word(value: object) -> str:
    return str(value).strip() if isinstance(value, _SCALARS) else ""


def _names(tags: object) -> list[str] | None:
    """A scalar is one tag, never split; None for what names no tags."""
    if tags is None:
        return []
    found = tags if isinstance(tags, list) else [tags]
    if not all(isinstance(tag, _SCALARS) for tag in found):
        return None
    return list(dict.fromkeys(filter(None, map(_word, found))))
