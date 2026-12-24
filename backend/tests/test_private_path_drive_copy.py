"""The private path of copying a Drive file as an attachment (plan M5 rest task 9, U1,
I1): the file's name and bytes reach the attachment and the answer to who copied it,
and nothing else: no outbox payload, audit entry of Drive, log line, metric or error.
(The attachment's own `attachment.uploaded` audit names its file name, as for every
upload: from then on it is the page's file, not Drive's.)"""

import json
import logging

import pytest
from prometheus_client import generate_latest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from tests.factories_dms import People
from tests.factories_drive import LinkedFile, linked_file
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_copy import a_page, copy
from tests.test_drive_takeover import attached

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]

NAME = "Gehaltsliste Vorstand"
TEXT = "Vertrauliche Zahlen Zinnober"


async def test_a_copied_file_reaches_the_attachment_and_nothing_else(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    link = await attached(
        people, linked_file, drive_google, "f-pay", "text/plain", content=TEXT.encode()
    )
    drive_google.state.files["f-pay"].name = NAME
    page = await a_page(people.alice, linked_file.space.id)
    r = await copy(people.alice, link, page)
    assert r.status_code == 201, r.text
    made = r.json()
    assert made["filename"] == f"{NAME}.txt" and TEXT not in r.text
    # The page is a draft: carol reads the space but no drafts; outsiders learn nothing.
    for other in (people.carol, people.gast):
        r = await other.get(f"/api/attachments/{made['id']}")
        assert r.status_code == 404 and NAME not in r.text
    # Refusals carry codes only: no connection of bob's, a type that is not allowed.
    r = await copy(people.bob, link, page)
    assert r.status_code == 404 and NAME not in r.text and TEXT not in r.text
    drive_google.state.files["f-pay"].content = b"<svg>" + TEXT.encode()
    r = await copy(people.alice, link, page)
    assert r.status_code == 415 and NAME not in r.text and TEXT not in r.text
    texts = [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    audits = list(await session.scalars(select(AuditLog)))
    texts += [json.dumps(a.details) for a in audits if a.action != "attachment.uploaded"]
    texts += [str(r.__dict__) for r in caplog.records if r.name.startswith("app")]
    texts.append(generate_latest().decode())
    assert not any("Gehaltsliste" in t or "Zinnober" in t for t in texts)
    assert "drive.copied" in {a.action for a in audits}
