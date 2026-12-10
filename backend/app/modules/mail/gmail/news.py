"""What arrived in a Gmail inbox (plan M11 decisions 11 and 16, task 10), the news of
the intake (Task 15b), at most `NEWS_LIMIT` mails a call, oldest first.

- With a cursor `h.<id>`: `history.list` after that history id, `messageAdded` with
  the label INBOX, up to `HISTORY_PAGES` pages; records are taken whole until
  `NEWS_LIMIT` mails are found, and the cursor goes on after the last record taken
  (else Gmail's current history id once the history is read to its end). Mails gone
  since are left out.
- Without a cursor, or when Gmail says the history no longer reaches back (404, the
  `reset`): the account's current history id first (`users.getProfile`), then the
  inbox walked newest first since the floor (`q=after:` a day before it, each mail
  judged by its own `internalDate`: at or after the floor, unknown taken), a page of
  `NEWS_LIMIT` a call; the cursor `r.<id>.<page>` goes on with the walk, and once it
  ends `h.<id>`, so what arrived during the walk comes through the history. Every
  page is Gmail's own listing in one order, so no mail comes twice within a walk; one
  that arrives while a walk is under way may come once in the walk and once by the
  history (the intake's index takes it once, Task 15b). `remote_ids.news_under_way`
  says a walk is under way (ask again at once, keeping the floor). A walk's page Gmail
  no longer takes (400) starts the walk anew, as a reset."""

from datetime import datetime, timedelta

from app.modules.mail import remote_ids
from app.modules.mail.gmail import mapping
from app.modules.mail.gmail.asking import Asking
from app.modules.mail.gmail.reading import heads
from app.modules.mail.provider import Listed, News
from app.modules.mail.remote_ids import GmailNews

NEWS_LIMIT = 50
HISTORY_PAGES = 4
HISTORY_SIZE = 100  # records a history page asks for
HISTORY_BYTES = 1024 * 1024
LIST_BYTES = 64 * 1024
PROFILE_BYTES = 16_000


async def news(asking: Asking, since: str | None, floor: datetime) -> News:
    at = remote_ids.gmail_news_cursor(since) if since is not None else None
    if at is None:
        return await _walk(asking, GmailNews(await _now(asking)), floor, reset=False)
    if at.page is not None:
        return await _walk(asking, at, floor, reset=False)
    onward = await _onward(asking, at.history)
    if onward is not None:
        return onward
    return await _walk(asking, GmailNews(await _now(asking)), floor, reset=True)


async def _now(asking: Asking) -> int:
    answer = await asking.get("profile", {"fields": "historyId"}, PROFILE_BYTES)
    return mapping.history_id_of(mapping.json_object(answer.body))


async def _onward(asking: Asking, history: int) -> News | None:
    """The news after `history`; None when Gmail's history no longer reaches it."""
    params: dict[str, str] = {
        "startHistoryId": str(history),
        "historyTypes": "messageAdded",
        "labelId": "INBOX",
        "maxResults": str(HISTORY_SIZE),
    }
    ids: dict[str, None] = {}
    cursor = history
    for _ in range(HISTORY_PAGES):
        answer = await asking.get("history", params, HISTORY_BYTES, allow=(404,))
        if answer.status == 404:
            return None
        page = mapping.history_of(mapping.json_object(answer.body))
        for record, added in page.records:
            ids.update(dict.fromkeys(added))
            cursor = max(cursor, record)
            if len(ids) >= NEWS_LIMIT:
                return await _news(asking, list(ids), cursor)
        if page.next is None:
            return await _news(asking, list(ids), max(cursor, page.history_id))
        params["pageToken"] = page.next
    return await _news(asking, list(ids), cursor)


async def _news(asking: Asking, ids: list[str], history: int) -> News:
    items = await heads(asking, ids)
    return News(items, remote_ids.gmail_news_text(GmailNews(history)), False)


async def _walk(asking: Asking, at: GmailNews, floor: datetime, *, reset: bool) -> News:
    params: dict[str, str] = {
        "labelIds": "INBOX",
        "maxResults": str(NEWS_LIMIT),
        "q": mapping.after(floor - timedelta(days=1)),
    }
    if at.page is not None:
        params["pageToken"] = at.page
    answer = await asking.get("messages", params, LIST_BYTES, allow=(400,) if at.page else ())
    if answer.status == 400:  # a walk's page Gmail no longer takes: the walk anew
        return await _walk(asking, GmailNews(await _now(asking)), floor, reset=True)
    ids, following = mapping.ids_of(mapping.json_object(answer.body))
    found = await heads(asking, ids[:NEWS_LIMIT])
    items = [item for item in reversed(found) if _since(item, floor)]
    try:
        cursor = remote_ids.gmail_news_text(GmailNews(at.history, following))
    except ValueError:
        raise mapping.Unreadable() from None
    return News(items, cursor, reset)


def _since(item: Listed, floor: datetime) -> bool:
    return item.date is None or item.date >= floor
