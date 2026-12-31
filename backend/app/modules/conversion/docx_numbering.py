"""The numbers Word puts in front of its paragraphs (spec 2026-12-30), pure: they stand
in no paragraph, only as definitions beside the text, counted here as Word counts them,
so that "see item 3" still finds one."""

from app.modules.conversion.office_xml import Enough, Handler

_MOST = 20_000  # levels and lists defined; a real file holds a few hundred
_LEVELS = 9
_ROMAN = (
    (1000, "m"),
    (900, "cm"),
    (500, "d"),
    (400, "cd"),
    (100, "c"),
    (90, "xc"),
    (50, "l"),
    (40, "xl"),
    (10, "x"),
    (9, "ix"),
    (5, "v"),
    (4, "iv"),
    (1, "i"),
)


class _Level:
    def __init__(self) -> None:
        self.start = 1
        self.format = "decimal"
        self.pattern = ""


class Numbering(Handler):
    def __init__(self) -> None:
        self._levels: dict[tuple[str, int], _Level] = {}  # of an abstract list
        self._lists: dict[str, str] = {}  # a list's number → its abstract one
        self._starts: dict[tuple[str, int], int] = {}  # where a list begins anew
        self._counts: dict[str, list[int | None]] = {}
        self._begun: set[str] = set()
        self._abstract = self._list = ""
        self._place = 0
        self._level = _Level()

    def start(self, name: str, attributes: dict[str, str]) -> None:
        value = attributes.get("val", "")
        if name == "abstractNum":
            self._abstract, self._list = attributes.get("abstractNumId", ""), ""
        elif name == "num":
            self._list = attributes.get("numId", "")
        elif name == "abstractNumId" and self._list:
            self._lists[self._list] = value
        elif name in ("lvl", "lvlOverride"):
            self._place = _whole(attributes.get("ilvl", ""), 0)
            self._level = _Level()
            if name == "lvl" and not self._list:
                self._levels[self._abstract, self._place] = self._level
        elif name == "startOverride":
            self._starts[self._list, self._place] = _whole(value, 1)
        elif name == "start":
            self._level.start = _whole(value, 1)
        elif name == "numFmt":
            self._level.format = value
        elif name == "lvlText":
            self._level.pattern = value[:100]
        if len(self._levels) + len(self._lists) > _MOST:
            raise Enough

    def next(self, number: str, place: int) -> str:
        """The label of the list's next paragraph on that level; empty for a bullet."""
        abstract = self._lists.get(number, "")
        level = self._levels.get((abstract, place))
        if level is None or not 0 <= place < _LEVELS:
            return ""
        counts = self._counts.setdefault(abstract, [None] * _LEVELS)
        if number not in self._begun:
            self._begun.add(number)
            for at in range(_LEVELS):
                if (number, at) in self._starts:
                    counts[at] = None
        now = counts[place]
        first = self._starts.get((number, place), level.start)
        counts[place] = first if now is None else now + 1
        counts[place + 1 :] = [None] * (_LEVELS - place - 1)
        if level.format in ("bullet", "none"):
            return ""
        label = level.pattern
        for at in range(place + 1):
            if f"%{at + 1}" in label:
                shown = self._levels.get((abstract, at), level)
                count = counts[at] if counts[at] is not None else shown.start
                label = label.replace(f"%{at + 1}", _counted(count or 0, shown.format))
        return label.strip()


def _whole(value: str, otherwise: int) -> int:
    return int(value) if value.isdecimal() and len(value) < 7 else otherwise


def _counted(count: int, form: str) -> str:
    if form.endswith("Letter") and count > 0:
        # Word goes on from z with aa, bb, …
        found = chr(97 + (count - 1) % 26) * min((count - 1) // 26 + 1, 20)
    elif form.endswith("Roman") and 0 < count < 4000:
        found = ""
        for worth, letters in _ROMAN:
            found += letters * (count // worth)
            count %= worth
    else:
        return f"{count:02}" if form == "decimalZero" else str(count)
    return found.upper() if form.startswith("upper") else found
