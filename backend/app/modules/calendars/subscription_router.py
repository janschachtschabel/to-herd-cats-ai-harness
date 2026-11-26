"""Calendar subscriptions (plan M10 task 8b): routes for the moderators of a space."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.calendars.subscription_schemas import (
    SubscriptionCreate,
    SubscriptionOut,
    SubscriptionUpdate,
)
from app.modules.calendars.subscriptions import NewSubscription, SubscriptionService

space_subscriptions = APIRouter(
    prefix="/spaces/{space_id}/calendar-subscriptions", tags=["calendar subscriptions"]
)
subscriptions = APIRouter(prefix="/calendar-subscriptions", tags=["calendar subscriptions"])


@space_subscriptions.get("", response_model=Page[SubscriptionOut])
async def list_subscriptions(
    space_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[SubscriptionOut]:
    """The space's subscriptions (`calendar.moderate`)."""
    page = await SubscriptionService(session).list(actor, space_id, params)
    return Page[SubscriptionOut](
        items=[SubscriptionOut.of(s) for s in page.items], next_cursor=page.next_cursor
    )


@space_subscriptions.post("", response_model=SubscriptionOut, status_code=201)
async def create_subscription(
    space_id: uuid.UUID, body: SubscriptionCreate, actor: ActorDep, session: SessionDep
) -> SubscriptionOut:
    """A new read-only calendar of the space, filled from the address by the worker
    (first fetch at once, then every `HERD_CALENDAR_SUBSCRIPTION_MINUTES`)."""
    new = NewSubscription(body.url, body.name, body.color, body.time_zone)
    return SubscriptionOut.of(await SubscriptionService(session).create(actor, space_id, new))


@subscriptions.get("/{subscription_id}", response_model=SubscriptionOut)
async def get_subscription(
    subscription_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> SubscriptionOut:
    return SubscriptionOut.of(await SubscriptionService(session).get(actor, subscription_id))


@subscriptions.patch("/{subscription_id}", response_model=SubscriptionOut)
async def update_subscription(
    subscription_id: uuid.UUID, body: SubscriptionUpdate, actor: ActorDep, session: SessionDep
) -> SubscriptionOut:
    found = await SubscriptionService(session).update(
        actor, subscription_id, body.version, url=body.url, paused=body.paused
    )
    return SubscriptionOut.of(found)


@subscriptions.delete("/{subscription_id}", status_code=204)
async def remove_subscription(
    subscription_id: uuid.UUID,
    version: Annotated[int, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Response:
    """Ends the subscription and archives its calendar."""
    await SubscriptionService(session).remove(actor, subscription_id, version)
    return Response(status_code=204)


@subscriptions.post("/{subscription_id}/fetch", response_model=SubscriptionOut, status_code=202)
async def fetch_subscription(
    subscription_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> SubscriptionOut:
    """Due at once (a paused one resumes): the worker fetches it in its next round."""
    found = await SubscriptionService(session).fetch_now(actor, subscription_id)
    return SubscriptionOut.of(found)
