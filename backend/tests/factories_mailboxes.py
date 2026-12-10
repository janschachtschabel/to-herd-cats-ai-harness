"""Mailboxes through the API (plan M11 task 11): `mailing` (the IMAP and SMTP stubs
reachable, the secret key set, the organisation's mail switch on), the body of an IMAP
connection to the stubs and helpers that connect one and read its row and the audit.
Test modules import the fixtures (`__all__`)."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.connectors.models import Connector
from app.modules.mail.models import Mailbox
from tests.factories_connectors import secret_key
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_mail import PASSWORD, USER, MailStubs, _mail_stubs, mail_egress, mail_stubs

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]

MAILBOXES = "/api/mailboxes"
ADMIN = "/api/admin/mailboxes"


def space_mailboxes(space_id: object) -> str:
    return f"/api/spaces/{space_id}/mailboxes"


def of(mailbox_id: object) -> str:
    return f"{MAILBOXES}/{mailbox_id}"


@pytest.fixture
async def mailing(people: People, mail_egress: MailStubs, secret_key: None) -> MailStubs:
    await switch_on(people.admin, drive=False, mail=True)
    return mail_egress


def imap_body(stubs: MailStubs, **changes: Any) -> dict[str, Any]:
    """An IMAP mailbox on the stubs, TLS from the first byte on both."""
    body: dict[str, Any] = {
        "kind": "imap",
        "address": USER,
        "username": USER,
        "password": PASSWORD,
        "imap_host": "imap.test",
        "imap_port": stubs.imap["tls"].port,
        "imap_security": "tls",
        "smtp_host": "smtp.test",
        "smtp_port": stubs.smtp["tls"].port,
        "smtp_security": "tls",
    }
    body.update(changes)
    return body


async def connect_imap(
    client: AsyncClient,
    stubs: MailStubs,
    *,
    space_id: object = None,
    expect: int = 201,
    **changes: Any,
) -> dict[str, Any]:
    """The answer (with `expect`): on success the connected mailbox, else the error."""
    url = space_mailboxes(space_id) if space_id is not None else MAILBOXES
    r = await client.post(url, json=imap_body(stubs, **changes))
    assert r.status_code == expect, r.text
    found: dict[str, Any] = r.json()
    return found["mailbox"] if expect == 201 else found


async def row(session: AsyncSession, mailbox_id: object) -> Mailbox | None:
    return await session.scalar(
        select(Mailbox)
        .where(Mailbox.id == uuid.UUID(str(mailbox_id)))
        .execution_options(populate_existing=True)
    )


async def connector_of(session: AsyncSession, mailbox_id: object) -> Connector | None:
    found = await row(session, mailbox_id)
    if found is None or found.connector_id is None:
        return None
    return await session.scalar(
        select(Connector)
        .where(Connector.id == found.connector_id)
        .execution_options(populate_existing=True)
    )


async def audits(session: AsyncSession, action: str) -> list[AuditLog]:
    found = await session.scalars(
        select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.created_at)
    )
    return list(found)
