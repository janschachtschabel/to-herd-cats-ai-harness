"""The calendar providers this installation serves, by `Provider` value (plan M10 task
13c): the worker's sync loop (`worker/calendar_sync.py`) and the API's remote calendar
lists and connecting (`sync/links.py`, `sync/accounts.py`) ask the same ones. CalDAV
since task 15; Google comes with task 14. Tests serve the provider in memory here
(`monkeypatch.setitem`)."""

from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.provider import SyncProvider

PROVIDERS: dict[str, SyncProvider] = {"caldav": CalDavProvider()}
