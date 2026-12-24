"""Whole-app review, angle 3, finding G3-2: the due loop's cleanup runs its parts one
after the other with no guard between them (`worker/due_cleanup.cleanup_if_due`), so a
buried file the storage refuses to delete (an S3 store that is down or denies
`DeleteObject`) keeps the expiry upkeep from ever running: ended sessions, flows,
tombstoned events, ended drafts and backups whose process died all stay. Each part of
the cleanup must have its turn whatever the others did, as the round's parts do. Since
audit AU3-2 buried files go in a task of their own beside the round."""

import secrets
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.models_base import utcnow
from app.core.retention import upkeep_after
from app.core.storage_tombstone_repository import StorageTombstone
from app.core.storage_tombstones import GRACE
from app.modules.auth.models import UserSession
from app.modules.users.models import User
from app.modules.wiki.attachments import storage_key
from app.worker import due_cleanup
from app.worker.due import DueLoop
from tests.real_db import RealDb
from tests.support.clock import SettableClock


class _Refusing:
    async def delete(self, key: str) -> None:
        raise OSError("the store refuses")


async def test_a_file_the_store_refuses_to_delete_does_not_stop_the_expiry_upkeep(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = utcnow()
    async with real_db.database.session_factory() as session:
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        ended = now - upkeep_after("user_session") - timedelta(minutes=1)
        session.add(
            UserSession(
                org_id=owner.org_id,
                user_id=owner.id,
                token_hash=secrets.token_hex(32),
                expires_at=ended,
            )
        )
        session.add(
            StorageTombstone(
                org_id=owner.org_id,
                storage_key=storage_key(owner.org_id, secrets.token_hex(32)),
                buried_at=now - GRACE - timedelta(hours=1),
            )
        )
        await session.commit()
    monkeypatch.setattr(due_cleanup, "get_storage", lambda: _Refusing())
    loop = DueLoop(real_db.database, clock=SettableClock(now))
    with pytest.raises(OSError):  # the files' own task logs it (`files_loop`)
        await loop.remove_buried_files()
    assert await loop.cleanup_if_due() is not None
    async with real_db.database.session_factory() as session:
        sessions = await session.scalar(select(func.count()).select_from(UserSession))
    assert sessions == 0, "the expiry upkeep did not run behind the failing part"
