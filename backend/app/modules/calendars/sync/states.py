"""The states, modes and providers of linked calendars (`models.py`, plan M10 task 13b),
as the database admits them."""

from enum import StrEnum


class Provider(StrEnum):
    GOOGLE = "google"
    CALDAV = "caldav"


class AccountState(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"
    FAILING = "failing"
    PAUSED = "paused"


class LinkMode(StrEnum):
    TWO_WAY = "two_way"
    READ_ONLY = "read_only"
    BUSY_ONLY = "busy_only"


class LinkStatus(StrEnum):
    OK = "ok"
    TOO_LARGE = "too_large"
    GONE = "gone"


class EventLinkState(StrEnum):
    PENDING = "pending"
    SYNCED = "synced"
    DIRTY = "dirty"
