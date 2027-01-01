"""Notifications about watched pages in the activity view (spec 2027-01-01-seitenbaum,
part C). A `page_watch` notification is seen while its page is published, outside the trash
and in a space the person belongs to (`member_spaces`: the lists' rule, never admin power);
the entry names the page, its space and who changed it last, never its text."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, Select, SQLColumnExpression, and_, exists, false
from sqlalchemy.orm import aliased

from app.modules.messaging.notification_models import Notification
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page, PageStatus

# Aliases made once: `PAGE` and `SPACE` are joined by the list, `SHOWN` is `seen`'s.
PAGE = aliased(Page, name="watched_page")
SPACE = aliased(Space, name="watched_space")
SHOWN = aliased(Page, name="seen_watched_page")


@dataclass(frozen=True, slots=True)
class PageEntry:
    id: uuid.UUID
    title: str
    space_id: uuid.UUID
    space_name: str


def seen(member_spaces: Select[uuid.UUID] | None) -> ColumnElement[bool]:
    if member_spaces is None:
        return false()
    found = (
        exists()
        .where(
            SHOWN.id == Notification.page_id,
            SHOWN.status == PageStatus.PUBLISHED,
            SHOWN.trashed_at.is_(None),
            SHOWN.space_id.in_(member_spaces.correlate(None)),
        )
        .correlate_except(SHOWN)
    )
    return and_(Notification.page_id.is_not(None), found)


def columns() -> list[SQLColumnExpression[Any]]:
    """The page's columns for the entry (the list joins `PAGE` and `SPACE`)."""
    return [PAGE.id, PAGE.title, PAGE.space_id, SPACE.name]


def entry(values: Sequence[object]) -> PageEntry | None:
    page_id, title, space_id, space_name = values
    if not isinstance(page_id, uuid.UUID) or not isinstance(space_id, uuid.UUID):
        return None
    return PageEntry(page_id, str(title), space_id, str(space_name))
