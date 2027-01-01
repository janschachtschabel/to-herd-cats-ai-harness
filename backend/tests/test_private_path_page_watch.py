"""The private path of a watched page (spec 2027-01-01-seitenbaum, part C): what a change
of it writes into the outbox holds ids alone, never the page's title, path or text; and
whoever is told is told only what she may read."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event, EventOutbox
from app.modules.messaging.notification_models import Notification
from app.modules.page_watch.handlers import notify_on_page_watch
from tests.factories_wiki import Wiki, new_page, publish, wiki

__all__ = ["wiki"]

TITLE, TEXT = "Gehaltsrunde Walnuss", "Kolibri bekommt mehr"


async def test_only_ids_leave_the_page(wiki: Wiki, session: AsyncSession) -> None:
    made = await new_page(wiki.moderator, wiki.space_id, TITLE, content_md=TEXT)
    page = await publish(wiki.moderator, made)
    for name in ("viewer", "editor"):
        url = f"/api/pages/{page['id']}/watch"
        watched = await wiki.clients[name].put(url, json={"with_children": True})
        assert watched.status_code == 204, watched.text
    changed = select(EventOutbox).where(EventOutbox.type == "page.changed")
    for row in list(await session.scalars(changed)):
        await notify_on_page_watch(session, Event.of(row))
    await session.flush()

    told = select(Notification.user_id).where(Notification.page_id.is_not(None))
    assert set(await session.scalars(told)) == {wiki.users["viewer"].id, wiki.users["editor"].id}
    payloads = json.dumps([row.payload for row in await session.scalars(select(EventOutbox))])
    for word in ("Gehaltsrunde", "Walnuss", "walnuss", "Kolibri"):
        assert word not in payloads
    for client in (wiki.admin, wiki.outsider):
        shown = (await client.get("/api/activity")).text
        assert "Walnuss" not in shown
