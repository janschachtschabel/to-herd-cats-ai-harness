"""The demo's whiteboard: Anna and Ben collect ideas for the kick-off, two groups in
frames, an arrow and a question beside them, and what the team voted for, through the public
API."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx

from app.demo.api import Locale, call


@dataclass(frozen=True)
class BoardTexts:
    title: str
    groups: tuple[str, str]
    programme: tuple[str, str, str]  # Anna's
    after: tuple[str, str]  # Ben's
    question: str
    leads: str  # on the arrow from the first idea to what comes of it


TEXTS: dict[Locale, BoardTexts] = {
    "de": BoardTexts(
        title="Ideen für den Kick-off",
        groups=("Programm", "Danach"),
        programme=(
            "Vorstellungsrunde: jede Person mit einem Foto vom letzten Projekt",
            "Zahlen vom ersten Quartal, höchstens zehn Minuten",
            "Offene Fragen sammeln und in Gruppen beantworten",
        ),
        after=("Protokoll noch am selben Tag ins Wiki", "Feedback: drei Fragen per Nachricht"),
        question="Wer bringt Kaffee und Kuchen mit?",
        leads="wird zu",
    ),
    "en": BoardTexts(
        title="Ideas for the kick-off",
        groups=("Programme", "Afterwards"),
        programme=(
            "Introductions: everyone brings a photo from their last project",
            "Figures for the first quarter, ten minutes at most",
            "Collect open questions and answer them in groups",
        ),
        after=("Minutes into the wiki the same day", "Feedback: three questions by message"),
        question="Who brings coffee and cake?",
        leads="turns into",
    ),
}


def _item(kind: str, text: str, **fields: Any) -> dict[str, Any]:
    return {"id": str(uuid.uuid4()), "kind": kind, "text": text, **fields}


def _frame(text: str, x: int, w: int) -> dict[str, Any]:
    return _item("frame", text, color="grey", x=x, y=0, w=w, h=300)


async def build(
    people: dict[str, httpx.AsyncClient], *, space_id: str, locale: Locale = "de"
) -> str:
    """Makes the board and gives its id; none where whiteboards are switched off."""
    if "board.use" not in (await call(people["anna"], "GET", "/api/auth/me"))["permissions"]:
        return ""
    texts = TEXTS[locale]
    board = await call(
        people["anna"], "POST", f"/api/spaces/{space_id}/boards", {"title": texts.title}
    )
    path = f"/api/boards/{board['id']}/changes"
    programme = [
        _item("note", text, color="yellow", x=30 + 230 * i, y=65, z=1)
        for i, text in enumerate(texts.programme)
    ]
    frames = [_frame(texts.groups[0], 0, 720), _frame(texts.groups[1], 860, 490)]
    await call(people["anna"], "POST", path, {"create": [*frames, *programme]})
    after = [
        _item("note", text, color="green", x=890 + 230 * i, y=65, z=1)
        for i, text in enumerate(texts.after)
    ]
    question = _item("text", texts.question, x=30, y=340, w=420, h=60, z=1)
    arrow = _item("connection", texts.leads, source_id=programme[2]["id"], target_id=after[0]["id"])
    cheer = _item("sticker", "🎉", x=1240, y=320, w=96, h=96, z=1)
    await call(people["ben"], "POST", path, {"create": [*after, question, arrow, cheer]})
    votes = [
        ("anna", programme[2], "up"),
        ("ben", programme[2], "up"),
        ("clara", programme[2], "up"),
        ("ben", programme[0], "up"),
        ("anna", after[1], "up"),
        ("clara", programme[0], "heart"),
    ]
    for person, item, symbol in votes:
        vote = f"/api/boards/{board['id']}/items/{item['id']}/votes/{symbol}"
        await call(people[person], "PUT", vote)
    return str(board["id"])
