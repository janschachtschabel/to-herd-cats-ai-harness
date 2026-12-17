"""What the times of one event are read against (`times.py`): the calendar's zone, the
resolver of TZIDs and the budget, each TZID resolved once per event (R7a-1)."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime

from app.modules.calendars.ical import lines, problems
from app.modules.calendars.ical import zones as ical_zones
from app.modules.calendars.ical.budget import Budget, OverBudget
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.ical.zones import Resolver
from app.modules.calendars.recurrence_rule import (
    LAST_YEAR,
    Freq,
    RuleInvalid,
    parse_rule,
)

_WALL_PROPS = ("DTSTART", "DTEND", "RDATE", "EXDATE", "RECURRENCE-ID")

# The wall times a VTIMEZONE is checked at for one event (R7a-1): enough to find a
# definition that departs from a zone at the event's times, not one check per EXDATE.
MAX_ZONE_WALLS = 32


@dataclass(slots=True)
class Frame:
    """What the times of one event (its series and overrides) are read against: each
    TZID resolves once per event (R7a-1), against at most `MAX_ZONE_WALLS` of the wall
    times written in it (the first written, then a spread of the rest)."""

    default_zone: str
    resolver: Resolver
    walls: dict[str, list[datetime]]  # per TZID, the wall times written in it (sampled)
    years: dict[str, tuple[int, ...]]  # per TZID, the years its VTIMEZONE is compared in
    budget: Budget
    _zones: dict[str, str] = field(default_factory=dict)  # a zone, or a problem code

    @classmethod
    def of(
        cls,
        default_zone: str,
        resolver: Resolver,
        parts: Iterable[lines.Component],
        budget: Budget,
    ) -> "Frame":
        walls: dict[str, list[datetime]] = {}
        end: int | None = None  # the year a rule ends in (at the latest)
        for part in parts:
            rule = part.first("RRULE")
            if rule is not None and (start := part.first("DTSTART")) is not None:
                end = _rule_end(rule.raw, start.raw)
            for name in _WALL_PROPS:
                for prop in part.all(name):
                    tzid = prop.param("TZID")
                    if tzid is None:
                        continue
                    try:
                        values = lines.date_times(prop)
                    except Skip:
                        continue
                    found = [v for v in values if isinstance(v, datetime)]
                    if found:
                        walls.setdefault(tzid, []).extend(found)
        spans = {
            tzid: ical_zones.years(values[0].year, max(end or 0, *(v.year for v in values)))
            for tzid, values in walls.items()
        }
        return cls(default_zone, resolver, {k: _spread(v) for k, v in walls.items()}, spans, budget)

    def zone(self, tzid: str) -> str:
        if tzid not in self._zones:
            try:
                self._zones[tzid] = self.resolver.resolve(
                    tzid, self.walls.get(tzid, []), self.years.get(tzid, ()), self.budget
                )
            except Skip as skip:
                self._zones[tzid] = skip.code
        found = self._zones[tzid]
        if found == problems.OVER_BUDGET:
            raise OverBudget()
        if found in problems.CODES:
            raise Skip(found)
        return found


def _rule_end(rule: str, start: str) -> int | None:
    """The year a rule written at the start `start` ends in at the latest (its UNTIL,
    or its COUNT of whole periods); None if it cannot be read; endless: the last year."""
    try:
        parsed = parse_rule(rule.strip().removeprefix("RRULE:"))
        first = lines.date_time(start.split(",", 1)[0]).year
    except (RuleInvalid, Skip):
        return None
    if parsed.until is not None:
        return parsed.until.year
    if parsed.count is None:
        return LAST_YEAR
    days = {Freq.DAILY: 1, Freq.WEEKLY: 7, Freq.MONTHLY: 31, Freq.YEARLY: 366}[parsed.freq]
    return min(first + parsed.count * parsed.interval * days // 365 + 1, LAST_YEAR)


def _spread(walls: list[datetime]) -> list[datetime]:
    """The first wall time (the start), then at most `MAX_ZONE_WALLS - 1` of the others,
    spread evenly over them in order."""
    if len(walls) <= MAX_ZONE_WALLS:
        return walls
    rest = sorted(set(walls[1:]))
    room = MAX_ZONE_WALLS - 1
    if len(rest) <= room:
        return [walls[0], *rest]
    return [walls[0], *(rest[index * (len(rest) - 1) // (room - 1)] for index in range(room))]
