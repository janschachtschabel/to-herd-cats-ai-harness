"""The marks in the company's texts, filled in when they are written: `{d+2}` a day
counted from the Monday of the demo's calendar week, `{@anna}` a mention, `{#plans}` the
key of a ticket made before."""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.demo.api import Locale, mention
from app.demo.roster import EVERYONE

_MARK = re.compile(r"\{(?:d([+-]\d+)|@(\w+)|#(\w+))\}")


def day_in_words(day: date, locale: Locale) -> str:
    return f"{day:%d.%m.%Y}" if locale == "de" else f"{day.day} {day:%B %Y}"


@dataclass
class Words:
    locale: Locale
    monday: date
    ids: dict[str, str]  # the people's, by their key
    tickets: dict[str, str] = field(default_factory=dict)  # ticket keys, by our key

    def fill(self, text: str) -> tuple[str, tuple[str, ...]]:
        """The text as it is sent, and the ids of the people it mentions."""
        mentioned: list[str] = []

        def one(mark: re.Match[str]) -> str:
            day, person, ticket = mark.groups()
            if day:
                return day_in_words(self.monday + timedelta(days=int(day)), self.locale)
            if person:
                mentioned.append(self.ids[person])
                return mention(EVERYONE[person][0], self.ids[person])
            return self.tickets[ticket]

        return _MARK.sub(one, text), tuple(dict.fromkeys(mentioned))
