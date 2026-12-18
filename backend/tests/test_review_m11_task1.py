"""Review of M11 task 1 (`.superpowers/sdd/m11/review-task-1.md`, rulings-1.md).

R1-1 was ruled "document": its two tests state, as facts, what 1.0.0's statements meet
(the rollback rules in `docs/RELEASE-1.1.0.md` and `docs/MCP.md` rest on them). R1-2 to
R1-4 were fixed; their tests prove the fixes."""

import uuid

import pytest
from pydantic import SecretStr
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Forbidden, NotFound, ValidationFailed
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


async def test_r1_1_the_shared_list_of_1_0_0_meets_a_space_connector(
    oauth_ready: OAuthStub, ai_people: People, session: AsyncSession, make_space: MakeSpace
) -> None:
    """R1-1: 1.0.0 (`ce66f5c:backend/app/modules/connectors/repository.py`, `_mine`)
    asks for shared connectors with `owner_id IS NULL`, not `scope = 'shared'`. A
    space's connector meets that statement, and 1.0.0's `ConnectorOut` (scope:
    shared|personal) then fails the whole list (500): documented, not prevented."""
    await switch_on(ai_people.admin)
    admin = ai_people.users["admin"]
    space = await make_space(SpaceKind.TEAM, members=[(admin, SpaceRole.MODERATOR)])
    app = await app_of(session, admin, oauth_ready, Purpose.DRIVE)
    spaces = await space_connector(session, admin, space.id, Purpose.DRIVE, app)
    shared = await make_connector(ai_people.admin)
    found = await session.scalars(
        text("SELECT id FROM connector WHERE org_id = :org AND owner_id IS NULL"),
        {"org": admin.org_id},
    )
    assert set(found) == {uuid.UUID(shared["id"]), spaces.id}


async def test_r1_1_the_personal_list_of_1_0_0_meets_a_password_connector(
    ai_people: People, session: AsyncSession
) -> None:
    """R1-1, the personal side: 1.0.0 lists a person's connectors by `owner_id` alone;
    its `ConnectorOut.auth_kind` knows bearer|header|oauth, so one mailbox password
    fails her whole list of personal connectors there (500): documented, not
    prevented."""
    await switch_on(ai_people.admin)
    alice = ai_people.users["alice"]
    await personal_connector(session, alice, Purpose.MAIL)
    kinds = await session.scalars(
        text("SELECT auth_kind FROM connector WHERE org_id = :org AND owner_id = :me"),
        {"org": alice.org_id, "me": alice.id},
    )
    assert set(kinds) == {"password"}


async def test_r1_2_a_space_connector_of_an_unreadable_space_answers_like_an_unknown_id(
    people: People,
    oauth_egress: OAuthStub,
    public_url: str,
    secret_key: None,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    """R1-2: a connector of a space she cannot read answers like an unknown id, judged
    before any right (a guest lacks `drive.connect`, and would get 403 otherwise)."""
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
    """R1-3: a password connector's origin with a user part is refused (422
    `connector.origin_invalid`) before anything is recorded (hard rule 10, I10)."""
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
    except ValidationFailed as refused:
        assert refused.code == "connector.origin_invalid"
        return
    entries = await session.scalars(select(AuditLog).where(AuditLog.action == "connector.created"))
    assert not [e for e in entries if "geheim-im-ursprung" in str(e.details)]
    pytest.fail("an origin with a user part was accepted")


@pytest.mark.parametrize(
    "origin",
    [
        "imaps://imap.example.com:993?user=anna",
        "imaps://imap.example.com:993#geheim",
        "imaps://imap.example.com:993/INBOX",
        "https://imap.example.com",
        "imaps://:993",
        "imaps://imap.example.com:99999",
    ],
)
async def test_r1_3_a_password_origin_is_scheme_host_and_port_only(
    origin: str, ai_people: People, session: AsyncSession
) -> None:
    await switch_on(ai_people.admin)
    actor = await actor_of(session, ai_people.users["alice"])
    with pytest.raises(ValidationFailed) as refused:
        await purposes.create_personal(
            session,
            actor,
            purpose=Purpose.MAIL,
            kind=AuthKind.PASSWORD,
            origin=origin,
            secret=SecretStr("app-password-1"),
        )
    assert refused.value.code == "connector.origin_invalid"


async def test_r1_4_a_moderator_disconnects_a_space_access_with_the_switch_off(
    people: People,
    oauth_egress: OAuthStub,
    public_url: str,
    secret_key: None,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    """R1-4: disconnecting a space's access needs `drive.moderate` in the space only,
    never `drive.connect` or the switch (decision 3; decision 5: existing ones rest);
    an editor still may not."""
    admin, alice, bob = (people.users[n] for n in ("admin", "alice", "bob"))
    await switch_on(people.admin, mail=False)
    space = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR), (bob, SpaceRole.EDITOR)]
    )
    drive = await app_of(session, admin, oauth_egress, Purpose.DRIVE)
    connector = await space_connector(session, alice, space.id, Purpose.DRIVE, drive)
    await switch_on(people.admin, drive=False, mail=None)
    flows = FlowService(session)
    with pytest.raises(Forbidden):
        await flows.disconnect(
            await actor_of(session, bob),
            ConnectorScope.SPACE,
            connector.id,
            connector.version,
            purpose=Purpose.DRIVE,
        )
    done = await flows.disconnect(
        await actor_of(session, alice),
        ConnectorScope.SPACE,
        connector.id,
        connector.version,
        purpose=Purpose.DRIVE,
    )
    assert done.id == connector.id
    with pytest.raises(Forbidden):  # starting one still needs the switch
        await flows.start(
            await actor_of(session, alice),
            await session_id_of(session, alice),
            ConnectorScope.SPACE,
            connector.id,
            purpose=Purpose.DRIVE,
        )
