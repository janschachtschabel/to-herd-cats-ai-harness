"""The calendar providers this installation serves, by `Provider` value (plan M10 task
13c): the worker's sync loop (`worker/calendar_sync.py`) and the API's remote calendar
lists (`sync/links.py`) ask the same ones. Empty until tasks 14 and 15 add Google and
CalDAV; tests serve the provider in memory here (`monkeypatch.setitem`)."""

from app.modules.calendars.sync.provider import SyncProvider

PROVIDERS: dict[str, SyncProvider] = {}
