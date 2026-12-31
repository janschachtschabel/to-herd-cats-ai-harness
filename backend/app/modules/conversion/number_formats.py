"""How a worksheet shows a number (spec 2026-12-30), pure: dates and times by the
cell's number format, percentages, any other number as it is stored. No currency, no
rounding, no separators: the value counts, not its looks."""

import re
from datetime import datetime, timedelta
from enum import Enum

from app.modules.conversion.office_xml import Handler


class Shown(Enum):
    NUMBER = 1
    DATE = 2  # with its time of day, where it has one
    TIME = 3
    DURATION = 4  # hours beyond a day
    PERCENT = 5


# The formats every file knows by number alone (ECMA-376, 18.8.30), the East Asian
# ones included.
_BUILT_IN = {
    **dict.fromkeys((9, 10), Shown.PERCENT),
    **dict.fromkeys((*range(14, 18), 22, *range(27, 37), *range(50, 59)), Shown.DATE),
    **dict.fromkeys((18, 19, 20, 21, 45, 47), Shown.TIME),
    46: Shown.DURATION,
}
_FIRST_OWN = 164
_DURATION = re.compile(r"\[(?:h+|m+|s+)\]", re.IGNORECASE)
_NO_CODE = re.compile(r'"[^"]*"|\\.|_.|\*.|\[[^\]]*\]')  # texts, fillers, colours
_LATEST = 2_958_466  # the serial of 1 January 10000
_EPOCHS = {False: datetime(1899, 12, 30), True: datetime(1904, 1, 1)}


def shown_by(code: str) -> Shown:
    """What a format's code makes of a number; its first section decides."""
    if _DURATION.search(code):
        return Shown.DURATION
    bare = _NO_CODE.sub("", code[:1000]).partition(";")[0].lower()
    if "general" in bare or "standard" in bare:
        return Shown.NUMBER
    if any(letter in bare for letter in "yjdt") or ("m" in bare and not set(bare) & set("hs")):
        return Shown.DATE
    if any(letter in bare for letter in "hs"):
        return Shown.TIME
    return Shown.PERCENT if "%" in bare else Shown.NUMBER


class Formats(Handler):
    """`styles.xml`: how each cell style shows a number, by the style's place."""

    def __init__(self) -> None:
        self._codes: dict[str, Shown] = {}
        self._styles: list[Shown] = []
        self._cells = False

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name == "numFmt":
            self._codes[attributes.get("numFmtId", "")] = shown_by(attributes.get("formatCode", ""))
        elif name == "cellXfs":
            self._cells = True
        elif name == "xf" and self._cells:
            self._styles.append(self._of(attributes.get("numFmtId", "0")))

    def end(self, name: str) -> None:
        if name == "cellXfs":
            self._cells = False

    def _of(self, number: str) -> Shown:
        if number in self._codes:
            return self._codes[number]
        known = number.isdecimal() and len(number) < 4 and int(number) < _FIRST_OWN
        return _BUILT_IN.get(int(number), Shown.NUMBER) if known else Shown.NUMBER

    def style(self, place: str) -> Shown:
        at = int(place) if place.isdecimal() and len(place) < 7 else 0
        return self._styles[at] if at < len(self._styles) else Shown.NUMBER


def number(value: str, shown: Shown, *, from_1904: bool) -> str:
    """The stored `value` as the format shows it; as stored where it is no number."""
    try:
        amount = float(value)
    except ValueError:
        return value
    if shown is Shown.PERCENT and abs(amount) < 1e12:
        return f"{amount * 100:.10g} %"
    if shown not in (Shown.NUMBER, Shown.PERCENT) and 0 <= amount < _LATEST:
        return _moment(amount, shown, from_1904)
    if len(value) < 16 or value.removeprefix("-").isdecimal():  # an order number stays whole
        return value
    if amount.is_integer() and abs(amount) < 1e16:
        return f"{amount:.0f}"
    # 0.1 + 0.2 is stored as 0.30000000000000004; Excel itself shows 15 digits.
    return f"{amount:.15g}"


def _moment(serial: float, shown: Shown, from_1904: bool) -> str:
    seconds = round(serial * 86_400)
    if shown is Shown.DURATION:
        return f"{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}"
    if not from_1904 and serial < 60:  # Excel counts a 29 February 1900
        seconds += 86_400
    try:
        moment = _EPOCHS[from_1904] + timedelta(seconds=seconds)
    except OverflowError:
        return f"{serial:.15g}"
    time = moment.strftime("%H:%M:%S" if moment.second else "%H:%M")
    if shown is Shown.TIME:
        return time
    day = moment.date().isoformat()
    return day if seconds % 86_400 == 0 else f"{day} {time}"
