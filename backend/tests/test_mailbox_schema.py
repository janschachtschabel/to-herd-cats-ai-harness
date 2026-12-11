"""What the database holds about mailboxes (plan M11 task 11): a mailbox is a person's
or a space's, never both; an IMAP mailbox carries its address, user name and both
endpoints, a Gmail one none of the endpoints (its address once the first consent told
it); a pause always has its reason; a connector that goes leaves the row without it."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors.models import AuthKind, Connector, ConnectorScope, Purpose
from app.modules.mail.models import Mailbox, MailboxState
from app.modules.spaces.models import SpaceKind
from app.modules.users.models import User
from tests.factories_spaces import MakeSpace


def _imap(user: User, **changes: Any) -> Mailbox:
    fields: dict[str, Any] = {
        "org_id": user.org_id,
        "owner_id": user.id,
        "kind": "imap",
        "address": "anna@example.test",
        "label": "Anna",
        "username": "anna@example.test",
        "imap_host": "imap.example.test",
        "imap_port": 993,
        "imap_security": "tls",
        "smtp_host": "smtp.example.test",
        "smtp_port": 465,
        "smtp_security": "tls",
        "state": MailboxState.ACTIVE.value,
    }
    fields.update(changes)
    return Mailbox(**fields)


def _gmail(user: User, **changes: Any) -> Mailbox:
    fields: dict[str, Any] = {
        "org_id": user.org_id,
        "owner_id": user.id,
        "kind": "gmail",
        "label": "Gmail",
        "state": MailboxState.NEEDS_RECONNECT.value,
    }
    fields.update(changes)
    return Mailbox(**fields)


async def _refused(session: AsyncSession, row: Mailbox) -> None:
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            session.add(row)
            await session.flush()


async def test_the_database_holds_a_mailbox_to_its_kind_and_owner(
    session: AsyncSession, make_user: Callable[..., Any], make_space: MakeSpace
) -> None:
    user = await make_user()
    space = await make_space(SpaceKind.TEAM)
    async with session.begin_nested():
        session.add(_imap(user))
        session.add(_gmail(user))  # no address before the first consent
        session.add(_imap(user, owner_id=None, space_id=space.id))
        await session.flush()
    await _refused(session, _imap(user, space_id=space.id))  # both owners
    await _refused(session, _imap(user, owner_id=None))  # neither
    await _refused(session, _imap(user, smtp_host=None))
    await _refused(session, _imap(user, address=None))
    await _refused(session, _imap(user, imap_security="none"))
    await _refused(session, _imap(user, smtp_port=0))
    await _refused(session, _imap(user, kind="pop3"))
    await _refused(session, _gmail(user, imap_host="imap.gmail.com"))
    await _refused(session, _imap(user, state="paused"))  # a pause without its reason
    await _refused(session, _imap(user, pause_code="failures"))  # a reason not paused
    await _refused(session, _imap(user, state="paused", pause_code="whim"))
    await _refused(session, _imap(user, label=""))
    async with session.begin_nested():
        session.add(_imap(user, state="paused", pause_code="failures"))
        await session.flush()


async def test_a_removed_connector_leaves_the_row_without_it(
    session: AsyncSession, make_user: Callable[..., Any]
) -> None:
    user = await make_user()
    connector = await personal_connector_for(session, user)
    box = _imap(user, connector_id=connector)
    session.add(box)
    await session.flush()
    assert box.shown_state == MailboxState.ACTIVE
    await session.execute(delete(Connector).where(Connector.id == connector))
    await session.refresh(box)
    assert box.connector_id is None
    assert box.shown_state == MailboxState.NEEDS_RECONNECT
    paused = _imap(user, state="paused", pause_code="switch_off")
    assert paused.shown_state == MailboxState.PAUSED  # a pause wins


async def personal_connector_for(session: AsyncSession, user: User) -> uuid.UUID:
    """A mail password connector of the person, made behind the services' rights."""
    connector = Connector(
        org_id=user.org_id,
        owner_id=user.id,
        scope=ConnectorScope.PERSONAL,
        name=f"mail:{uuid.uuid4()}",
        auth_kind=AuthKind.PASSWORD,
        secret_ref="enc:not-read-here",
        purpose=Purpose.MAIL,
    )
    session.add(connector)
    await session.flush()
    return connector.id
