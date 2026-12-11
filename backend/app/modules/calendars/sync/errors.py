"""Errors the routes of linked calendars share (plan M10 task 13c)."""

from app.core.errors import AppError


class ProviderFailed(AppError):
    """The provider refused or failed (its code, never its words)."""

    status_code = 502
    code = "calendar_sync.unavailable"
