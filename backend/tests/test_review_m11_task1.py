"""Review of M11 task 1 (proofs, all failing on purpose; see
`.superpowers/sdd/m11/review-task-1.md`)."""

import uuid

import pytest
from pydantic import SecretStr
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFound, ValidationFailed
from app.modules.audit.models import AuditLog
from app.modules.connectors import purposes
from app.modules.connectors.models import AuthKind, ConnectorScope, Purpose
from app.modules.oauth.flow import FlowService
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_connectors import make_connector
from tests.factories_dms import People
from tests.factories_integrations import app_of, personal_connector, space_connector, switch_on
from tests.factories_purposes import session_id_of
from tests.factories_spaces import MakeSpace
from tests.support.oauth_stub import OAuthStub


async def test_r1_1_the_shared_list_of_1_0_0_does_not_meet_a_space_connector(
    oauth_ready: OAuthStub, ai_people: People, session: AsyncSession, make_space: MakeSpace
) -> None:
    """R1-1: 1.0.0 (`ce66f5c:backend/app/modules/connectors/repository.py`, `_mine`)
    asks for shared connectors with `owner_id IS NULL`, not `scope = 'shared'` (the
    plan's premise in decision 6). A space's connector meets that statement, and
    1.0.0's `ConnectorOut` (scope: shared|personal) then fails the whole list."""
    await switch_on(ai_people.admin)
    admin = ai_people.users["admin"]
    space = await make_space(SpaceKind.TEAM, members=[(admin, SpaceRole.MODERATOR)])
    app = await app_of(session, admin, oauth_ready, Purpose.DRIVE)
    await space_connector(session, admin, space.id, Purpose.DRIVE, app)
    shared = await make_connector(ai_people.admin)
    found = await session.scalars(
        text("SELECT id FROM connector WHERE org_id = :org AND owner_id IS NULL"),
        {"org": admin.org_id},
    )
    assert set(found) == {uuid.UUID(shared["id"])}


async def test_r1_1_the_personal_list_of_1_0_0_meets_no_kind_it_cannot_show(
    ai_people: People, session: AsyncSession
) -> None:
    """R1-1, the personal side: 1.0.0 lists a person's connectors by `owner_id` alone;
    its `ConnectorOut.auth_kind` knows bearer|header|oauth, so one mailbox password
    fails her whole list of personal connectors there (500)."""
    await switch_on(ai_people.admin)
    alice = ai_people.users["alice"]
    await personal_connector(session, alice, Purpose.MAIL)
    kinds = await session.scalars(
        text("SELECT auth_kind FROM connector WHERE org_id = :org AND owner_id = :me"),
        {"org": alice.org_id, "me": alice.id},
    )
    assert set(kinds) <= {"bearer", "header", "oauth"}


async def test_r1_2_a_space_connector_of_an_unreadable_space_answers_like_an_unknown_id(
    people: People,
    oauth_egress: OAuthStub,
    public_url: str,
    secret_key: None,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    """R1-2: `FlowService._space_repo` looks the connector up before it asks for the
    connect right, so whoever lacks `drive.connect` (a guest; anyone while the switch
    is off) gets 403 for a real id and 404 for an unknown one, in a space she cannot
    read."""
    admin, alice, gast = (people.users[n] for n in ("admin", "alice", "gast"))
    await switch_on(people.admin, mail=False)
    space = await make_space(SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR)])
    drive = await app_of(session, admin, oauth_egress, Purpose.DRIVE)
    connector = await space_connector(session, alice, space.id, Purpose.DRIVE, drive)
    flows = FlowService(session)
    actor = await actor_of(session, gast)
    session_id = await session_id_of(session, gast)
    answers = []
    for connector_id in (uuid.uuid4(), connector.id):
        try:
            await flows.start(
                actor, session_id, ConnectorScope.SPACE, connector_id, purpose=Purpose.DRIVE
            )
        except Exception as refused:  # noqa: BLE001 -- the kind of refusal is the point
            answers.append(type(refused))
    assert answers[0] is NotFound
    assert answers[1] is answers[0]


async def test_r1_3_a_password_origin_with_a_user_part_never_reaches_the_audit(
    ai_people: People, session: AsyncSession
) -> None:
    """R1-3: a password connector's origin is recorded as given (printable, `://`,
    at most 300 characters) and written into the audit entry; `bare_origin` refuses a
    user part, this path does not, so `imaps://user:password@host` lands in the audit
    (hard rule 10, I10)."""
    await switch_on(ai_people.admin)
    actor = await actor_of(session, ai_people.users["alice"])
    try:
        await purposes.create_personal(
            session,
            actor,
            purpose=Purpose.MAIL,
            kind=AuthKind.PASSWORD,
            origin="imaps://anna:geheim-im-ursprung@imap.example.com:993",
            secret=SecretStr("app-password-1"),
        )
    except ValidationFailed:
        return
    entries = await session.scalars(select(AuditLog).where(AuditLog.action == "connector.created"))
    assert not [e for e in entries if "geheim-im-ursprung" in str(e.details)]
    pytest.fail("an origin with a user part was accepted")
