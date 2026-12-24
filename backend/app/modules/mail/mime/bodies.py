"""The one text a mail is shown as (plan M11 decision 12, audit AU7-3), from its inline
text parts as `parts.walk` laid them out. Pure.

- Parts of `multipart/mixed` (and of any other container but the next) belong together:
  a mail program that puts a picture between two paragraphs sends text, picture, text.
  They are joined in order, a blank line between them.
- Of `multipart/alternative` one branch is taken: the first that is plain text and not
  blank, else the first with HTML (or any text).
- Work stays bounded as for one part: every HTML part of a mail shares one budget of
  `html_text.MAX_NODES`, and all texts together `limit` characters; what does not fit
  is `truncated`. The groups nest at most `parts.MAX_NESTING` deep.
"""

from dataclasses import dataclass
from email.message import Message
from typing import NamedTuple

from app.core import html_text
from app.modules.mail.mime import parts, text

BETWEEN = "\n\n"


class Body(NamedTuple):
    text: str
    truncated: bool
    from_html: bool
    charset_known: bool


@dataclass(frozen=True, slots=True)
class _Leaf:
    """A plain part's text, or an HTML part still to be read (`html`)."""

    text: str = ""
    known: bool = True
    html: Message | None = None

    @property
    def blank(self) -> bool:
        return self.html is None and not self.text


def shown(texts: parts.Texts, limit: int) -> Body:
    leaves = [leaf for leaf in _leaves(texts) if not leaf.blank]
    budget = html_text.Budget()
    pieces: list[str] = []
    left = limit
    truncated = from_html = False
    known = True
    for leaf in leaves:
        room = left - (len(BETWEEN) if pieces else 0)
        if room <= 0:
            truncated = True
            break
        if leaf.html is None:
            piece, cut, readable = leaf.text[:room], len(leaf.text) > room, leaf.known
        else:
            markup, readable = parts.body_text(leaf.html)
            converted = html_text.to_text(markup, limit=room, budget=budget)
            piece, cut = text.clean(converted.text, header=False), converted.truncated
        truncated |= cut
        known &= readable
        if piece.strip():
            pieces.append(piece)
            left = room - len(piece)
            from_html |= leaf.html is not None
    return Body(BETWEEN.join(pieces), truncated, from_html, known)


def _leaves(node: parts.Texts | Message) -> list[_Leaf]:
    if isinstance(node, Message):
        if node.get_content_type() == "text/html":
            return [_Leaf(html=node)]
        body, known = parts.body_text(node)
        return [_Leaf(text.clean(body, header=False).rstrip(), known)]
    branches = [_leaves(item) for item in node.items]
    if not node.alternative:
        return [leaf for branch in branches for leaf in branch]
    filled = [branch for branch in branches if not all(leaf.blank for leaf in branch)]
    plain = (branch for branch in filled if all(leaf.html is None for leaf in branch))
    return next(plain, filled[0] if filled else [])
