"""The subscription routes hide what someone may not see (`tests/route_table.py`, guard
`subscription`, plan M10 task 8b): a subscription in a team space without a role
answers exactly like an id nobody has."""

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
from app.modules.calendars.subscriptions import NewSubscription, SubscriptionService
from app.modules.spaces.models import Space
from app.modules.users.models import User
from tests.route_table import BODIES, ROUTES, concrete


async def test_subscription_routes_hide_subscriptions_of_unseen_spaces(
    member_client: AsyncClient,
    team_space: Space,
    session: AsyncSession,
    owner_user: User,
    subscription_key: None,
) -> None:
    actor = Actor(owner_user.org_id, Principal.user(owner_user.id), SystemRole.OWNER, frozenset())
    made = await SubscriptionService(session).create(
        actor, team_space.id, NewSubscription("https://cal.example.org/geheim.ics", "Geheim")
    )
    checked = 0
    for method, template, guard in ROUTES:
        if guard == "subscription":
            for subscription_id in (made.id, None):  # this one, and an id nobody has
                path = concrete(template, subscription_id=subscription_id)
                body = BODIES.get((method, template))
                response = await member_client.request(method, path, json=body)
                assert response.status_code == 404, (method, template, response.text)
                assert response.json()["error"]["code"] == "subscription.not_found"
            checked += 1
    assert checked == 4
