"""The time of one VEVENT as a series (plan M10 decision 10), for `reading` and
`reading_instances`: its start, length, rule, RDATEs and EXDATEs as the series' wall
times, and which occurrence a value written in the file names."""

from collections import Counter
from dataclasses import replace
from datetime import datetime

from app.modules.calendars import recurrence, recurrence_ids
from app.modules.calendars.ical import lines, problems, times
from app.modules.calendars.ical.budget import check_cost
from app.modules.calendars.ical.drafts import MAX_RDATES
from app.modules.calendars.ical.frame import Frame
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.recurrence import Series, SeriesInvalid


def read_series(
    part: lines.Component, frame: Frame, notes: Counter[str], *, single: bool
) -> tuple[times.Start, Series]:
    rules = [] if single else part.all("RRULE")
    added = [] if single else part.all("RDATE")
    if len(rules) > 1 or (not single and part.first("EXRULE") is not None):
        raise Skip(problems.RRULE_UNSUPPORTED)
    begin = times.start(part, frame, recurring=bool(rules or added))
    duration = times.length(part, begin, frame)
    removed = [] if single else part.all("EXDATE")
    try:
        rule = recurrence.check_rule(times.until(rules[0].raw, begin, frame)) if rules else None
        series = Series(
            start=begin.wall,
            duration=duration,
            tzid=begin.tzid,
            all_day=begin.all_day,
            rrule=rule,
            rdates=rdates(added, begin, frame, notes),
        )
    except SeriesInvalid as refused:
        raise Skip(problems.FROM_SERIES.get(refused.code, problems.TIME_INVALID)) from None
    parsed_rule = series.rule
    if parsed_rule is not None:
        first: datetime | None = None
        try:
            first = recurrence.check_series(series)
        except SeriesInvalid:
            notes[problems.RRULE_NEVER_MATCHES] = 1
            series = replace(series, rrule=None)
        frame.budget.spend(check_cost(parsed_rule, series.start, first))
    if removed:
        values = [m for prop in removed for m in times.moments(prop, begin, frame)]
        found = occurrences(series, values, frame)
        exdates = {found.get(value, value[0]) for value in values}
        series = replace(series, exdates=tuple(sorted(exdates)))
    return begin, series


def rdates(
    props: list[lines.Prop], begin: times.Start, frame: Frame, notes: Counter[str]
) -> tuple[datetime, ...]:
    """The first `MAX_RDATES` values written in `props`, as the series' wall times,
    sorted and once (re-check RC7a-4: a series' RDATEs are walked per pass)."""
    found: set[datetime] = set()
    left = MAX_RDATES
    for prop in props:
        values = lines.date_times(prop)
        kept = values[: max(left, 0)]
        if len(kept) < len(values):
            notes[problems.OVER_LIMIT] = 1
        tzid = prop.param("TZID")
        found.update(times.to_wall(value, tzid, begin, frame) for value in kept)
        left -= len(kept)
    return tuple(sorted(found))


def occurrences(
    series: Series, values: list[tuple[datetime, datetime | None]], frame: Frame
) -> dict[tuple[datetime, datetime | None], datetime]:
    """The recurrence id each value (a wall time, and the instant it was read from, if
    any) names: the wall time if the series has it, else the occurrence that starts at
    that instant (one in a gap, R7a-6)."""
    walls = recurrence_ids.named(series, (wall for wall, _ in values), frame.budget.spend)
    found = {value: value[0] for value in values if value[0] in walls}
    moments = {instant for wall, instant in values if instant is not None and wall not in walls}
    if moments:
        at = recurrence_ids.ids_at(series, moments, frame.budget.spend)
        for value in values:
            instant = value[1]
            if value not in found and instant is not None and instant in at:
                found[value] = at[instant]
    return found
