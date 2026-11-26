"""What reading leaves out, by code (plan M10 decision 10: "Unlesbares wird gezählt und
im Ergebnis je Code genannt, nie stillschweigend verworfen").

A code that skips an event counts once per skipped event (an override once per
override); a code for something an event keeps without (a cut text, an alarm it cannot
take) counts once per event that keeps it.
"""

UNREADABLE = "ical.unreadable"  # no calendar in the data, or a component never ends
LINE_UNREADABLE = "ical.line_unreadable"  # a content line without a name or value
NOT_AN_EVENT = "ical.not_an_event"  # VTODO, VJOURNAL, VFREEBUSY and others
OVER_LIMIT = "ical.over_limit"  # an event beyond the limit, an override beyond MAX_OVERRIDES
OVER_BUDGET = "ical.over_budget"  # read after the work bound of one file was spent
EVENT_UNREADABLE = "ical.event_unreadable"  # an event the reader failed on (last guard)
EVENT_REJECTED = "ical.event_rejected"  # the database refused writing it (a constraint)

UID_MISSING = "ical.uid_missing"  # no UID, or one longer than drafts.MAX_UID
DUPLICATE_UID = "ical.duplicate_uid"  # a second series with a UID already read
TIME_INVALID = "ical.time_invalid"  # no or unreadable start, end or duration
TIME_OUT_OF_RANGE = "ical.time_out_of_range"  # outside the years 1900 to 2399
TIME_ZONE_UNKNOWN = "ical.time_zone_unknown"  # no IANA, Windows or matching VTIMEZONE
# a TZID or a VTIMEZONE beyond a structural cap (`zones.MAX_TZID`, `MAX_TZID_SEGMENTS`,
# `vtimezone.MAX_*`): never looked up or compared
TIME_ZONE_TOO_LARGE = "ical.time_zone_too_large"
RRULE_INVALID = "ical.rrule_invalid"
RRULE_UNSUPPORTED = "ical.rrule_unsupported"  # below DAILY, BYHOUR, EXRULE, two RRULEs
OVERRIDE_UNMATCHED = "ical.override_unmatched"  # no such occurrence of its series
OVERRIDE_ORPHANED = "ical.override_orphaned"  # its series is not in the file
OVERRIDE_UNSUPPORTED = "ical.override_unsupported"  # RANGE=THISANDFUTURE

RRULE_NEVER_MATCHES = "ical.rrule_never_matches"  # read as its start alone
ATTENDEE_DROPPED = "ical.attendee_dropped"  # no mailto address, or beyond the limit
ALARM_UNSUPPORTED = "ical.alarm_unsupported"  # after the start, absolute, too early
TEXT_CUT = "ical.text_cut"  # a title, place or text beyond its length
TEXT_REPLACED = "ical.text_replaced"  # no UTF-8: broken characters replaced (once)
SEQUENCE_CAPPED = "ical.sequence_capped"  # a SEQUENCE beyond 2^31 - 1, read as that

CODES = frozenset(
    {
        UNREADABLE,
        LINE_UNREADABLE,
        NOT_AN_EVENT,
        OVER_LIMIT,
        OVER_BUDGET,
        EVENT_UNREADABLE,
        EVENT_REJECTED,
        UID_MISSING,
        DUPLICATE_UID,
        TIME_INVALID,
        TIME_OUT_OF_RANGE,
        TIME_ZONE_UNKNOWN,
        TIME_ZONE_TOO_LARGE,
        RRULE_INVALID,
        RRULE_UNSUPPORTED,
        OVERRIDE_UNMATCHED,
        OVERRIDE_ORPHANED,
        OVERRIDE_UNSUPPORTED,
        RRULE_NEVER_MATCHES,
        ATTENDEE_DROPPED,
        ALARM_UNSUPPORTED,
        TEXT_CUT,
        TEXT_REPLACED,
        SEQUENCE_CAPPED,
    }
)

# A series' refusal (`recurrence.SeriesInvalid.code`) as the problem it is in a file.
FROM_SERIES = {
    "event.rrule_invalid": RRULE_INVALID,
    "event.rrule_unsupported": RRULE_UNSUPPORTED,
    "event.time_out_of_range": TIME_OUT_OF_RANGE,
    "event.invalid_time": TIME_INVALID,
    "event.invalid_time_zone": TIME_ZONE_UNKNOWN,
}


class Skip(Exception):
    """The component cannot be read; `code` says why."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code
