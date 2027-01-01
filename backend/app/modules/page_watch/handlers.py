"""The outbox handler of watched pages, registered by name; the worker imports this module
(`app/worker/handlers.py`).

`notify_on_page_watch`, for `page.changed` (only published pages emit it, an import never;
a live session once a minute, `wiki/events.py`): a `page_watch` notification for everyone
who watches the page, or one above it with everything below, and reads its space now as a
member; never for the person who changed it. What an agent writes is told to all. Nothing
happens when the page is gone, in the trash or a draft by then.

An entry she has not read stays the one and names who changed the page last; one she read
or has done is replaced; a change of her own takes it away (she saw the page). Idempotent:
a second delivery finds an entry not older than its cause."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event
from app.modules.messaging.notification_repository import NotificationRepository
from app.modules.messaging.notifications import announce, withdrawn_as
from app.modules.messaging.thread_repository import PageThreadRepository
from app.modules.page_watch.repository import PageWatchRepository
from app.modules.wiki.events import PAGE_CHANGED
from app.modules.wiki.models import PageStatus
from app.worker.registry import handler


async def notify_on_page_watch(session: AsyncSession, event: Event) -> None:
    if event.type != PAGE_CHANGED or event.subject_type != "page":
        return
    page = await PageThreadRepository(session, event.org_id).page(event.subject_id)
    if page is None or page.trashed_at is not None or page.status != PageStatus.PUBLISHED:
        return
    people = await PageWatchRepository(session, event.org_id).watchers(page, but=event.actor.id)
    told = NotificationRepository(session, event.org_id)
    author = event.actor.id
    if author and await told.drop_about_page(author, page.id, event.created_at):
        await withdrawn_as(session, event.acting, author)
    for notification in await told.renew_about_page(people, page.id, event.actor, event.created_at):
        await announce(session, event, notification)


handler((PAGE_CHANGED,), "notify_on_page_watch")(notify_on_page_watch)
