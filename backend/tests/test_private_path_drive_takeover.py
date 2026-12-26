"""The private path of taking a Drive file over as a page (plan M11 task 6, I1, I4): the
file's name and text reach the new page, its source link and the answer to who took
it over, and nothing else: no outbox payload, live note, audit entry of Drive, log
line or error. The page is a draft: readers of the space who see no drafts do not see
it. (The page's own `page.created` audit names its path, as for every page: from then
on it is the wiki's page, not Drive's file.)"""

import json
import logging

import pytest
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
from tests.test_drive_takeover import DOC, attached, page_of, take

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
# A word of letters no id, time or address in a payload or log record can hold by chance.
WORD = "Geheimzahlen"
TEXT = f"Vertrauliche {WORD} im Anhang"


async def test_a_taken_over_file_reaches_the_page_and_nothing_else(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    exports = {"text/markdown": TEXT.encode()}
    link = await attached(people, linked_file, drive_google, "g-pay", DOC, exports=exports)
    drive_google.state.files["g-pay"].name = NAME
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    page = r.json()["page"]
    assert (page["title"], page["content_md"]) == (NAME, TEXT)
    # A draft: carol reads the space but no drafts; outsiders learn nothing.
    assert (await people.carol.get(f"/api/pages/{page['id']}")).status_code == 404
    assert (await people.gast.get(f"/api/pages/{page['id']}")).status_code == 404
    # Refusals carry codes only.
    r = await people.bob.post(page_of(link["id"]), json={"space_id": str(linked_file.space.id)})
    assert r.status_code == 404 and NAME not in r.text and TEXT not in r.text
    texts = [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    audits = list(await session.scalars(select(AuditLog)))
    texts += [json.dumps(a.details) for a in audits if a.action != "page.created"]
    texts += [str(r.__dict__) for r in caplog.records if r.name.startswith("app")]
    assert not any(NAME in t or WORD in t for t in texts)
    assert "drive.taken_over" in {a.action for a in audits}
