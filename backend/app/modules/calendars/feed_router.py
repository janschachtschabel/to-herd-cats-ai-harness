"""Calendar feeds (plan M10 task 8a, decision 11): one's own feeds (`feeds`, session
routes: list, make, revoke) and the fetch (`feed_fetch`), which takes no session and
no CSRF header but HTTP Basic with the feed's token as the password. Every refused
fetch is 401 with `WWW-Authenticate: Basic` and no body (`feed_auth.denied`); a fetch
is a read, so the write limit does not count it; a right token is limited to
`feed_auth.FETCH_LIMIT` fetches in `FETCH_WINDOW` (429 with `Retry-After`, no body)."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core.clock import SYSTEM_CLOCK
from app.core.config import get_settings
from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, ReadingSessionDep, SessionDep
from app.modules.calendars import feed_auth, feed_serving
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.feeds import FeedService, NewFeed

feeds = APIRouter(prefix="/calendar/feeds", tags=["calendar feeds"])
feed_fetch = APIRouter(prefix="/calendar/feeds", tags=["calendar feeds"])

_ICS = "text/calendar; charset=utf-8"
_HEADERS = {"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-cache"}
_ANSWERS: dict[int | str, dict[str, Any]] = {
    200: {"content": {"text/calendar": {}}},
    401: {"description": "Any refusal: `WWW-Authenticate: Basic`, no body."},
    429: {"description": "More than 30 fetches in 10 minutes: `Retry-After`, no body."},
    503: {"description": "A busy-only feed without `HERD_SECRET_KEY`."},
}


class FeedOut(BaseModel):
    """`calendar_id` null: "Meine Termine" (the events one organises or is invited
    to). `last_used_at`: the minute of the last fetch."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    calendar_id: uuid.UUID | None
    busy_only: bool
    created_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None


class FeedCreatedOut(FeedOut):
    """`secret`: the feed's token, shown this once and stored nowhere: the password of
    `GET /api/calendar/feeds/{id}.ics` (any user name)."""

    secret: str


class FeedIn(BaseModel):
    """A feed of one calendar one lists (`calendar_id`) or of "Meine Termine" (null);
    `busy_only` writes every event as busy time alone. `second_factor_code`: the
    current TOTP code, needed when one has TOTP on."""

    model_config = ConfigDict(extra="forbid")

    calendar_id: uuid.UUID | None = None
    busy_only: bool = False
    second_factor_code: Annotated[str, Field(max_length=32)] | None = None


@feeds.get("", response_model=Page[FeedOut])
async def list_my_feeds(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[FeedOut]:
    """My feeds, newest first (revoked ones too, for a month)."""
    page = await FeedService(session).list(actor, params)
    return Page[FeedOut](
        items=[FeedOut.model_validate(f) for f in page.items], next_cursor=page.next_cursor
    )


@feeds.post("", response_model=FeedCreatedOut, status_code=201)
async def create_feed(body: FeedIn, actor: ActorDep, session: SessionDep) -> FeedCreatedOut:
    """A new feed (`calendar.feed`; at most 10 not revoked, 409 `calendar.feed_limit`)."""
    created = await FeedService(session).create(
        actor, NewFeed(body.calendar_id, body.busy_only), code=body.second_factor_code
    )
    return FeedCreatedOut(**_out(created.feed), secret=created.token)


@feeds.delete("/{feed_id}", status_code=204)
async def revoke_feed(feed_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> Response:
    """Ends one of my feeds for good (idempotent)."""
    await FeedService(session).revoke(actor, feed_id)
    return Response(status_code=204)


@feed_fetch.get("/{feed_id}.ics", response_class=StreamingResponse, responses=_ANSWERS)
async def fetch_feed(
    feed_id: str, request: Request, session: SessionDep, reading: ReadingSessionDep
) -> Response:
    """The feed as an `.ics` file, streamed, for a calendar client: HTTP Basic, the
    feed's token as the password. It shows what its person may list now."""
    address = request.client.host if request.client else None
    password = feed_auth.password_of(request.headers.get("authorization"))
    try:
        resolved = await feed_auth.resolve(
            session, feed_auth.feed_id_of(feed_id), password, address
        )
    except feed_auth.FeedDenied:
        return feed_auth.denied()
    except feed_auth.FeedThrottled as refused:
        return feed_auth.throttled(refused)
    prepared = await feed_serving.prepare(session, resolved, get_settings())
    chunks = feed_serving.chunks(reading, prepared, SYSTEM_CLOCK.now())
    return StreamingResponse(chunks, media_type=_ICS, headers=_HEADERS)


def _out(feed: CalendarFeed) -> dict[str, Any]:
    return FeedOut.model_validate(feed).model_dump()
