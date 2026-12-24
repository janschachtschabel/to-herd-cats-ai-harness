"""Copying a Drive file as an attachment on the committed database (review M5 RA9-1,
RA9-3): the store writes with no transaction and no row held; the lock for AI is judged
afterwards, waiting for one being set; a copy refused then leaves its file to the due
loop, as a deleted attachment does. Google is stood in for (`Bench`)."""

import asyncio
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import delete, func, select, text, update

from app.core.errors import NotFound
from app.core.models_base import utcnow
from app.core.storage import LocalStorage
from app.core.storage_tombstones import GRACE, StorageTombstone
from app.modules.connectors.models import Purpose
from app.modules.drive.copying import Copy
from app.modules.drive.details import LinkDetails, Opened
from app.modules.drive.fetching import Fetching
from app.modules.drive.link_models import DriveLink
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.remote import RemoteFile
from app.modules.integrations.models import IntegrationSetting
from app.modules.users.models import User
from app.modules.wiki.models import Attachment, Page
from app.worker.due import DueLoop
from tests.factories import login
from tests.factories_calendar import actor_of
from tests.factories_connectors import secret_key
from tests.factories_drive_accounts import _oauth_stub, oauth_stub, public_url
from tests.factories_integrations import app_of, personal_connector
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.clock import SettableClock
from tests.support.oauth_stub import OAuthStub
from tests.test_wiki_attachment_commit import _files

__all__ = ["_oauth_stub", "oauth_stub", "public_url", "secret_key"]

CONTENT = b"%PDF-1.7\nZahlen"
FILE = RemoteFile("f-1", "Plan.pdf", "application/pdf", False, len(CONTENT), None, ("d-up",))


@dataclass
class Bench:
    """The member's page, her active connection and her link to `FILE` on another page
    (`holder`); `d-up` is a folder above it."""

    real_db: RealDb
    user: User
    page: uuid.UUID
    holder: uuid.UUID
    space: uuid.UUID
    account: uuid.UUID
    link: uuid.UUID

    async def copy(self) -> Attachment:
        async with self.real_db.database.session_factory() as session:
            actor = await actor_of(session, self.user)
            made = await Copy(session).as_attachment(actor, self.link, page_id=self.page)
            await session.commit()
            return made

    def new_link(self, page: uuid.UUID, file_id: str, **fields: Any) -> DriveLink:
        return DriveLink(
            org_id=self.user.org_id,
            space_id=self.space,
            page_id=page,
            account_id=self.account,
            file_id=file_id,
            title="Plan",
            mime="application/pdf",
            added_by_type="user",
            added_by_id=self.user.id,
            **fields,
        )

    async def count(self, model: Any) -> int:
        async with self.real_db.database.session_factory() as session:
            return int(await session.scalar(select(func.count()).select_from(model)) or 0)


@pytest.fixture
async def bench(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    oauth_stub: OAuthStub,
    public_url: str,
    secret_key: None,
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Bench:
    client = await make_real_client()
    await login(client, real_db.member_email)
    space = (await client.get("/api/spaces")).json()["items"][0]["id"]
    pages = []
    for title in ("Akte", "Quelle"):
        r = await client.post(f"/api/spaces/{space}/pages", json={"title": title})
        assert r.status_code == 201, r.text
        pages.append(uuid.UUID(r.json()["id"]))
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        user = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert owner is not None and user is not None
        session.add(IntegrationSetting(org_id=real_db.org_id, drive_enabled=True))
        await session.flush()
        app = await app_of(session, owner, oauth_stub, Purpose.DRIVE)
        connector = await personal_connector(session, user, Purpose.DRIVE, app)
        account = DriveAccount(
            org_id=user.org_id,
            owner_id=user.id,
            connector_id=connector.id,
            state=AccountState.ACTIVE,
            google_sub_hash="0" * 16 + "." + "0" * 64,
        )
        session.add(account)
        await session.flush()
        made = Bench(real_db, user, pages[0], pages[1], uuid.UUID(space), account.id, uuid.uuid4())
        link = made.new_link(made.holder, FILE.id)
        link.id = made.link
        session.add(link)

    async def opening(*_: Any, **__: Any) -> Opened:
        return Opened(FILE, account.id, None)  # type: ignore[arg-type]

    class Client:
        async def download_to(self, file: Any, into: Any, *_: Any, **__: Any) -> None:
            into.write(CONTENT)

    async def fetch(self: Any, actor: Any, opened: Any, linked: Any, named: Any, take: Any) -> Any:
        await self.between()
        return FILE, await take(Client(), FILE), frozenset({FILE.id, "d-up"})

    monkeypatch.setattr(LinkDetails, "opening", opening)
    monkeypatch.setattr(Fetching, "fetch", fetch)
    return made


def _before_storing(monkeypatch: pytest.MonkeyPatch, act: Any) -> None:
    original = LocalStorage.put

    async def put(self: LocalStorage, *args: Any, **kwargs: Any) -> int:
        await act()
        return await original(self, *args, **kwargs)

    monkeypatch.setattr(LocalStorage, "put", put)


async def test_nothing_is_held_while_the_store_writes(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RA9-3: whoever disconnects, or switches Drive off, waits for no store."""
    looked = []

    async def look() -> None:
        async with bench.real_db.database.session_factory() as other:
            for model, row in ((DriveAccount, bench.account), (DriveLink, bench.link)):
                stmt = select(model.id).where(model.id == row).with_for_update(nowait=True)
                looked.append(await other.scalar(stmt))
            open_ones = text(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                " AND state LIKE 'idle in transaction%'"
            )
            looked.append(await other.scalar(open_ones))

    _before_storing(monkeypatch, look)
    await bench.copy()
    assert looked == [bench.account, bench.link, 0]


def _locked_link(bench: Bench) -> Any:
    return update(DriveLink).where(DriveLink.id == bench.link).values(no_ai=True)


def _locked_page(bench: Bench) -> Any:
    return update(Page).where(Page.id == bench.holder).values(no_ai=True)


@pytest.mark.parametrize("lock", ["link", "page", "new_link", "folder_above"])
async def test_a_lock_being_set_is_waited_for(bench: Bench, lock: str) -> None:
    """RA9-1: one written but not yet committed when the copy is judged counts."""
    async with bench.real_db.database.session_factory() as holder:
        if lock == "link":
            await holder.execute(_locked_link(bench))
        elif lock == "page":
            await holder.execute(_locked_page(bench))
        else:
            file_id = FILE.id if lock == "new_link" else "d-up"
            # As `LinkStore.store` makes a link that is locked from the start.
            await LinkRepository(holder, bench.user.org_id).hold_file(file_id)
            holder.add(bench.new_link(bench.page, file_id, no_ai=True))
            await holder.flush()
        copying = asyncio.create_task(bench.copy())
        await waiting_for_locks(bench.real_db, 1)
        await holder.commit()
    assert (await copying).no_ai is True


async def test_a_lock_set_after_the_judgement_waits_for_the_copy(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """So of the two either is first: never a lock committed before an open copy."""
    original = LinkRepository.any_locked
    setting: list[asyncio.Task[None]] = []

    async def lock() -> None:
        async with bench.real_db.database.session_factory() as other:
            await other.execute(_locked_link(bench))
            await other.commit()

    async def judged(self: LinkRepository, file_ids: Any) -> bool:
        found = await original(self, file_ids)
        setting.append(asyncio.create_task(lock()))
        await waiting_for_locks(bench.real_db, 1)
        return found

    monkeypatch.setattr(LinkRepository, "any_locked", judged)
    assert (await bench.copy()).no_ai is False
    await setting[0]


async def test_a_copy_refused_after_storing_leaves_its_file_to_the_due_loop(
    bench: Bench, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def detach() -> None:
        async with bench.real_db.database.session_factory() as other:
            await other.execute(delete(DriveLink).where(DriveLink.id == bench.link))
            await other.commit()

    _before_storing(monkeypatch, detach)
    with pytest.raises(NotFound) as refused:
        await bench.copy()
    assert refused.value.code == "drive.link_not_found"
    assert await bench.count(Attachment) == 0
    assert await bench.count(StorageTombstone) == 1
    assert len(_files(data_dir)) == 1
    loop = DueLoop(bench.real_db.database, clock=SettableClock(utcnow() + 2 * GRACE))
    assert await loop.remove_buried_files() == 1
    assert _files(data_dir) == []


async def test_a_copy_that_is_made_keeps_its_file(bench: Bench, data_dir: Path) -> None:
    await bench.copy()
    loop = DueLoop(bench.real_db.database, clock=SettableClock(utcnow() + 2 * GRACE))
    assert await loop.remove_buried_files() == 0
    assert (await bench.count(Attachment), await bench.count(StorageTombstone)) == (1, 0)
    assert len(_files(data_dir)) == 1


async def test_what_is_refused_already_stores_nothing(
    bench: Bench, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = Fetching.fetch

    async def then(self: Any, *args: Any) -> Any:
        found = await original(self, *args)
        async with bench.real_db.database.session_factory() as other:
            await other.execute(
                update(DriveAccount)
                .where(DriveAccount.id == bench.account)
                .values(state=AccountState.NEEDS_RECONNECT)
            )
            await other.commit()
        return found

    monkeypatch.setattr(Fetching, "fetch", then)
    with pytest.raises(NotFound) as refused:
        await bench.copy()
    assert refused.value.code == "drive.file_not_found"
    assert _files(data_dir) == []
    assert await bench.count(StorageTombstone) == 0
