"""What a Drive or mail connector gives and to whom (plan M11 decision 6, task 1): a
password is stored `enc:` only and never becomes a header, every connector serves its
own purpose alone, the key's rotation covers passwords, and a moved app takes a
space's connectors with it."""

import uuid
from itertools import product

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import secrets
from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.modules.ai.secret_rotation import rotate_secrets
from app.modules.connectors import credentials, purposes
from app.modules.connectors.models import AuthKind, Connector, Purpose
from app.modules.oauth import tokens
from app.modules.oauth.clients import ClientService
from app.modules.oauth.schemas import ClientUpdate
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_connectors import PERSONAL, make_connector
from tests.factories_dms import People
from tests.factories_integrations import (
    MAIL_ORIGIN,
    PASSWORD,
    app_of,
    personal_connector,
    space_connector,
    switch_on,
)
from tests.factories_purposes import calendar_connector, sync_on
from tests.factories_spaces import MakeSpace
from tests.support.oauth_stub import OAuthStub


async def _fresh(session: AsyncSession, connector_id: uuid.UUID) -> Connector | None:
    return await session.get(Connector, connector_id, populate_existing=True)


async def test_a_password_connector_is_enc_only_and_never_becomes_a_header(
    ai_people: People,
    session: AsyncSession,
    make_space: MakeSpace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await switch_on(ai_people.admin)
    alice = ai_people.users["alice"]
    made = await personal_connector(session, alice, Purpose.MAIL)
    assert made.auth_kind == AuthKind.PASSWORD and made.header_name is None
    assert made.secret_ref is not None and made.secret_ref.startswith("enc:")
    assert PASSWORD not in made.secret_ref
    assert credentials.password_for(made, Purpose.MAIL).get_secret_value() == PASSWORD
    with pytest.raises(credentials.WrongKind):
        credentials.headers_for(made, Purpose.MAIL)
    with pytest.raises(credentials.WrongKind):
        await credentials.credential_headers(made, Purpose.MAIL)
    # A reference typed as the password stays the password: never resolved as `env:`.
    actor = await actor_of(session, alice)
    typed = await purposes.create_personal(
        session,
        actor,
        purpose=Purpose.MAIL,
        kind=AuthKind.PASSWORD,
        origin=MAIL_ORIGIN,
        secret=SecretStr("env:HERD_SECRET_KEY"),
    )
    assert credentials.password_for(typed, Purpose.MAIL).get_secret_value() == (
        "env:HERD_SECRET_KEY"
    )
    # Drive takes no password; neither kind takes a header or bearer for these purposes.
    for purpose, kind in ((Purpose.DRIVE, AuthKind.PASSWORD), (Purpose.MAIL, AuthKind.BEARER)):
        with pytest.raises(ValidationFailed) as refused:
            await purposes.create_personal(
                session,
                actor,
                purpose=purpose,
                kind=kind,
                origin=MAIL_ORIGIN,
                secret=SecretStr(PASSWORD),
            )
        assert refused.value.code == "connector.auth_kind_invalid"
    # The M8 routes never take the kind.
    for body in (
        {"name": "P", "auth_kind": "password", "secret": {"value": "x"}},
        {"name": "P", "auth_kind": "bearer", "secret": {"value": "x"}},
    ):
        r = await ai_people.admin.post(PERSONAL, json=body)
        assert (r.status_code == 422) == (body["auth_kind"] == "password"), r.text
    # Without a key nothing is stored: 422 `secrets.key_missing`, for a space's too.
    space = await make_space(SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR)])
    monkeypatch.setattr(get_settings(), "secret_key", None)
    for make in (
        personal_connector(session, alice, Purpose.MAIL),
        space_connector(session, alice, space.id, Purpose.MAIL),
    ):
        with pytest.raises(ValidationFailed) as refused:
            await make
        assert refused.value.code == "secrets.key_missing"


async def test_rotating_the_key_rotates_password_connectors(
    people: People,
    session: AsyncSession,
    secret_key: None,
    make_space: MakeSpace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await switch_on(people.admin)
    alice = people.users["alice"]
    space = await make_space(SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR)])
    made = [
        await personal_connector(session, alice, Purpose.MAIL),
        await space_connector(session, alice, space.id, Purpose.MAIL),
    ]
    before = {c.id: c.secret_ref for c in made}
    monkeypatch.setattr(get_settings(), "secret_key_previous", get_settings().secret_key)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("n" * 48))
    await rotate_secrets(session)
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    rows = (await session.scalars(select(Connector).where(Connector.id.in_(before)))).all()
    assert len(rows) == 2
    for row in rows:
        assert row.secret_ref is not None and row.secret_ref != before[row.id]
        assert secrets.resolve(row.secret_ref).get_secret_value() == PASSWORD


async def test_a_connector_is_used_only_for_its_purpose(
    people: People,
    oauth_egress: OAuthStub,
    session: AsyncSession,
    secret_key: None,
    oauth_units: None,
) -> None:
    """Every pairing of a connector's purpose and the purpose a caller asks for."""
    await switch_on(people.admin)
    await sync_on(people.admin)
    admin = people.users["admin"]
    mcp = await _fresh(session, uuid.UUID((await make_connector(people.admin))["id"]))
    assert mcp is not None
    drive_app = await app_of(session, admin, oauth_egress, Purpose.DRIVE)
    by_purpose = {
        Purpose.MCP: mcp,
        Purpose.CALENDAR: await calendar_connector(session, admin),
        Purpose.DRIVE: await personal_connector(session, admin, Purpose.DRIVE, drive_app),
        Purpose.MAIL: await personal_connector(session, admin, Purpose.MAIL),
    }
    for (own, connector), asked in product(by_purpose.items(), Purpose):
        if own == asked:
            continue
        with pytest.raises(credentials.WrongPurpose):
            credentials.headers_for(connector, asked)
        with pytest.raises(credentials.WrongPurpose):
            await credentials.credential_headers(connector, asked)
        with pytest.raises(credentials.WrongPurpose):
            credentials.password_for(connector, asked)
        with pytest.raises(credentials.WrongPurpose):
            await tokens.renew(connector.org_id, connector.id, used=None, purpose=asked)
    # Each for its own: a header for MCP and the calendar, a password only for mail.
    assert credentials.headers_for(mcp) == {"Authorization": "Bearer tok-1"}
    assert credentials.password_for(by_purpose[Purpose.MAIL], Purpose.MAIL)
    for own in (Purpose.MCP, Purpose.CALENDAR):
        with pytest.raises(credentials.WrongKind):
            credentials.password_for(by_purpose[own], own)


async def test_a_moved_app_takes_the_spaces_connectors_with_it(
    people: People,
    oauth_egress: OAuthStub,
    session: AsyncSession,
    secret_key: None,
    make_space: MakeSpace,
) -> None:
    """`connectors/moving.py`: a secret goes only where it was given, for a space's
    access as for a person's."""
    await switch_on(people.admin)
    admin, alice = people.users["admin"], people.users["alice"]
    space = await make_space(SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR)])
    drive = await app_of(session, admin, oauth_egress, Purpose.DRIVE)
    gone = [
        await space_connector(session, alice, space.id, Purpose.DRIVE, drive),
        await personal_connector(session, alice, Purpose.DRIVE, drive),
    ]
    kept = await space_connector(session, alice, space.id, Purpose.MAIL)
    change = ClientUpdate(token_endpoint=f"{oauth_egress.url}/token2", version=drive.version)
    await ClientService(session, Purpose.DRIVE).update(
        await actor_of(session, admin), drive.id, change
    )
    for connector in gone:
        assert await _fresh(session, connector.id) is None
    assert await _fresh(session, kept.id) is not None
