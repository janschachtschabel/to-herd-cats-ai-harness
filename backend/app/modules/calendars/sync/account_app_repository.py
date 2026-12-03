"""Which calendar app each of a person's Google accounts connects through (review
R17-10): the app's name by the account's connector, in the actor's organisation."""

import uuid
from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors.models import Connector
from app.modules.oauth.models import OAuthClient


class AccountAppRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def names(self, connector_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, str]:
        """The app's name by connector id, for connectors that connect through an app
        (OAuth); a CalDAV account's connector has none and is absent."""
        if not connector_ids:
            return {}
        rows = await self.session.execute(
            select(Connector.id, OAuthClient.name)
            .join(
                OAuthClient,
                (OAuthClient.id == Connector.oauth_client_id)
                & (OAuthClient.org_id == Connector.org_id),
            )
            .where(Connector.org_id == self.org_id, Connector.id.in_(list(connector_ids)))
        )
        return {connector_id: name for connector_id, name in rows.tuples()}
