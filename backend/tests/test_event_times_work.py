"""What checking an event's times costs, counted (plan M10 task 7b: an import bounds its
expansion work): `event_times.check(..., spend=)` charges every pass over the series
(the rule's first match, the gaps between occurrences, the end of the last one) by the
periods it scanned and the wall times it found (`recurrence_cost`), so a rule that
matches rarely costs what it scans, not what it finds. Without `spend` nothing
changes."""

from datetime import UTC, datetime

import pytest

from app.modules.calendars.event_times import Times, check

START = datetime(2026, 1, 5, 9, tzinfo=UTC)
END = datetime(2026, 1, 5, 10, tzinfo=UTC)


def _cost(rule: str | None, *, rdates: tuple[datetime, ...] = ()) -> int:
    spent: list[int] = []
    check(
        Times(starts_at=START, ends_at=END, tzid="Europe/Berlin", rrule=rule, rdates=rdates),
        "UTC",
        spend=spent.append,
    )
    return sum(spent)


def test_a_single_event_costs_next_to_nothing() -> None:
    assert _cost(None) < 50


def test_an_ordinary_endless_series_costs_a_few_periods() -> None:
    """One weekday a week, or one date a year, has gaps of at least a period
    (`recurrence_gaps.gap_floor`): its first two occurrences are read, no sample."""
    assert _cost("FREQ=WEEKLY") < 100
    assert _cost("FREQ=YEARLY") < 200


def test_an_endless_series_with_more_per_period_costs_its_sample() -> None:
    cost = _cost("FREQ=WEEKLY;BYDAY=MO,TU")
    assert 1_000 < cost < 20_000  # 1,000 occurrences sampled for their gaps


@pytest.mark.parametrize(
    "rule",
    [
        "FREQ=DAILY;BYMONTH=2;BYMONTHDAY=29;BYDAY=MO;COUNT=10",
        "FREQ=DAILY;BYMONTH=2;BYMONTHDAY=29;BYDAY=MO;UNTIL=23990101T000000Z",
    ],
)
def test_a_rule_that_matches_rarely_costs_what_it_scans(rule: str) -> None:
    """These scan their daily periods up to 2399 (about 0.15 to 0.3 s each)."""
    assert _cost(rule) > 100_000


def test_an_endless_rare_rule_costs_the_way_to_its_second_occurrence() -> None:
    """Endless, it is scanned for its first match and the next one (28 years of daily
    periods), never toward 2399."""
    assert 5_000 < _cost("FREQ=DAILY;BYMONTH=2;BYMONTHDAY=29;BYDAY=MO") < 50_000


def test_a_long_counted_series_costs_its_occurrences() -> None:
    assert _cost("FREQ=WEEKLY;COUNT=5000") > 20_000


def test_rdates_far_ahead_are_charged_by_their_own_passes() -> None:
    """The gaps next to RDATEs beyond the sample are read where they lie (the rule
    jumps there): each such pass costs what it scans, not the way from the start."""
    far = tuple(datetime(2300 + n, 3, 4, 10) for n in range(50))
    assert _cost("FREQ=WEEKLY", rdates=far) < 100_000


def test_without_spend_checking_is_unchanged() -> None:
    plain = check(Times(starts_at=START, ends_at=END, tzid="Europe/Berlin"), "UTC")
    assert plain.recurs_until == END
