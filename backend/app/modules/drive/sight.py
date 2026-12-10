"""Who sees a Drive link, as SQL over `drive_link` (plan M11 decision 7, task 4): the one
rule, for other modules' lists and tools as for the links' own queries.

- `readable_links_sql(actor)`: links whose target the actor reads, for lists across
  targets: in a space she belongs to (`member_space_ids`, never admin power); a page
  she sees there (outside the trash; a draft only where she sees drafts), a ticket
  where she reads tickets, the space itself. A route naming one target judges that
  target instead (`links.py`, admin power audited there).
- `way_in_sql()`: links that open a way in through a space's connection
  (`LinkRepository.folders_via`, review M11a MA-1): a ticket's, the space's own, or a
  page's while it is published and outside the trash, whoever asks (a draft is never a
  way in for a non-moderator).
- `locked_sql(alias)`: a link locked for AI, by its own `no_ai` or its page's.
- `locked_elsewhere_sql()`: another link of the same file in the organisation is
  locked; it never says which or where.
- `for_agents_sql(org_id, location)`: what agents may know of at all (I8): the link's
  space admits AI for the run's data location (`ai_space_ids`; `none` never), and
  neither the link nor any link of the same file anywhere is locked. It is no reader's
  rule on its own: it says nothing of drafts, the trash or the run's read scope, so
  every caller (task 17's agent tools) combines it with `readable_links_sql` of the
  run's actor or the run's read scope, and proves a link on a draft and on a trashed
  page stays unseen (review M11 R4-5, RC4-1)."""

import uuid

from sqlalchemy import ColumnElement, and_, exists, not_, or_, select
from sqlalchemy.orm import aliased

from app.core.access import Action, Actor, draft_space_ids, member_space_ids, space_ids_with
from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.drive.link_models import DriveLink
from app.modules.wiki.models import Page, PageStatus
from app.modules.wiki.repository import page_seen

# Made once (an alias is a reference cycle of its own).
_OTHER = aliased(DriveLink, name="other_link")
_PAGE = aliased(Page, name="link_page")


def readable_links_sql(actor: Actor) -> ColumnElement[bool]:
    members = member_space_ids(actor)
    seen_page = select(Page.id).where(
        Page.id == DriveLink.page_id, page_seen(actor.org_id, members, draft_space_ids(actor))
    )
    return and_(
        DriveLink.org_id == actor.org_id,
        DriveLink.space_id.in_(members),
        or_(
            and_(DriveLink.page_id.is_not(None), exists(seen_page)),
            and_(
                DriveLink.ticket_id.is_not(None),
                DriveLink.space_id.in_(space_ids_with(actor, Action.TICKET_READ)),
            ),
            DriveLink.space_target,
        ),
    )


def way_in_sql() -> ColumnElement[bool]:
    live_page = select(_PAGE.id).where(
        _PAGE.id == DriveLink.page_id,
        _PAGE.trashed_at.is_(None),
        _PAGE.status == PageStatus.PUBLISHED,
    )
    return or_(DriveLink.page_id.is_(None), exists(live_page))


def locked_sql(link: type[DriveLink]) -> ColumnElement[bool]:
    page_locked = select(_PAGE.id).where(_PAGE.id == link.page_id, _PAGE.no_ai)
    return or_(link.no_ai, exists(page_locked))


def _same_file_locked(*, other_than_self: bool) -> ColumnElement[bool]:
    found = select(_OTHER.id).where(
        _OTHER.org_id == DriveLink.org_id,
        _OTHER.file_id == DriveLink.file_id,
        locked_sql(_OTHER),
    )
    if other_than_self:
        found = found.where(_OTHER.id != DriveLink.id)
    return exists(found)


def locked_elsewhere_sql() -> ColumnElement[bool]:
    return _same_file_locked(other_than_self=True)


def for_agents_sql(org_id: uuid.UUID, location: DataLocation | None = None) -> ColumnElement[bool]:
    """Never alone: combine with `readable_links_sql` or the run's read scope (R4-5)."""
    return and_(
        DriveLink.org_id == org_id,
        DriveLink.space_id.in_(ai_space_ids(org_id, location)),
        not_(_same_file_locked(other_than_self=False)),
    )
