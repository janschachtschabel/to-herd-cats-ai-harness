"""No transaction and no pooled connection is held while a mail provider answers (plan
M11 task 12, I5): on the committed database, each inbox route ends its transaction
before the provider is asked, and writes the outcome in a short one after."""

from typing import IO, Any

import pytest

from app.core.config import get_settings
from app.modules.mail import providers
from app.modules.mail.provider import Fetched, Listing
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories import login
from tests.factories_inbox import attachment, message, messages, with_attachment
from tests.factories_integrations import switch_on
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import _mail_stubs, connect_imap, mail_egress, mail_stubs, secret_key
from tests.real_db import MakeRealClient, RealDb
from tests.support.imap_stub_box import Mail

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "secret_key"]


async def test_no_database_connection_is_held_during_a_provider_call(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner, member = await make_real_client(), await make_real_client()
    await login(owner, real_db.owner_email)
    await login(member, real_db.member_email)
    await switch_on(owner, drive=False, mail=True)
    box = await connect_imap(member, mail_egress)
    stub = mail_egress.imap["tls"]
    # Beyond the text budget, with an attachment its first part lists: fetched whole.
    monkeypatch.setattr(get_settings(), "mail_text_fetch_bytes", 4096)
    uid = stub.state.box.put(Mail(with_attachment(b"x" * 20_000, "daten.bin")))
    remote_id = f"{stub.state.box.validity}-{uid}"
    pool = real_db.database.engine.pool
    held: dict[str, int] = {}
    real = providers.PROVIDERS["imap"]

    class Watching(ImapProvider):
        async def list_inbox(self, access: Any, before: Any, limit: int) -> Listing:
            held["list"] = pool.checkedout()  # type: ignore[attr-defined]
            return await real.list_inbox(access, before, limit)

        async def search(self, access: Any, text: str, before: Any, limit: int) -> Listing:
            held["search"] = pool.checkedout()  # type: ignore[attr-defined]
            return await real.search(access, text, before, limit)

        async def fetch_text(self, access: Any, remote_id: str, max_bytes: int) -> Fetched:
            held["fetch_text"] = pool.checkedout()  # type: ignore[attr-defined]
            return await real.fetch_text(access, remote_id, max_bytes)

        async def fetch_to(self, access: Any, remote_id: str, file: IO[bytes], cap: int) -> int:
            held["fetch_to"] = pool.checkedout()  # type: ignore[attr-defined]
            return await real.fetch_to(access, remote_id, file, cap)

    monkeypatch.setitem(providers.PROVIDERS, "imap", Watching())
    for url, expect in (
        (messages(box["id"]), 200),
        (f"{messages(box['id'])}/search?q=Hallo", 200),
        (message(box["id"], remote_id), 200),
        (attachment(box["id"], remote_id, 0), 200),
    ):
        r = await member.get(url)
        assert r.status_code == expect, r.text
    assert held == {"list": 0, "search": 0, "fetch_text": 0, "fetch_to": 0}
