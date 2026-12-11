"""The mail intake's fixtures (plan M11 task 15b): `intake` is `taking`'s team space
(„Post“: Alice moderator, Bob editor, Carol viewer) with its team mailbox's intake
switched on at `T0`; `incoming` makes a mail; `Intake.round` runs one round of the poll
loop on savepoints of the test's connection (`Beside`, one mailbox at a time) at the
fixture's clock and gives what it counted. `ready` does the same on the committed
database (`real_db`). Test modules import the fixtures (`__all__`)."""

import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings, get_settings
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail import intake_switch, metrics
from app.modules.mail.models import Mailbox
from app.modules.mail.provider import Access, Fetched, MailProvider, News
from app.modules.mail.providers import PROVIDERS
from app.modules.mail.wire.imap_provider import ImapProvider
from app.modules.tickets.models import WorkItem
from app.worker.mail_poll import MailPoll
from tests.factories import login
from tests.factories_dms import People
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import imap_body, of, row
from tests.factories_takeover import Taking
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.support.imap_stub_box import Mail

T0 = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)  # the intake switched on
ARRIVED = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)  # mails arrive after it


class Beside:
    """A `Database` whose sessions are savepoints on the test session's connection."""

    def __init__(self, session: AsyncSession) -> None:
        self.session_factory = async_sessionmaker(
            bind=session.bind, join_transaction_mode="create_savepoint", expire_on_commit=False
        )


def incoming(
    n: int,
    *,
    subject: str | None = None,
    sender: str = "Kundin <kundin@example.test>",
    message_id: str | None = "",
    in_reply_to: str | None = None,
    references: str | None = None,
    body: str = "Hallo",
) -> bytes:
    """Mail `n` (Message-ID `<in-n@example.test>` unless given; None: none)."""
    mid = f"<in-{n}@example.test>" if message_id == "" else message_id
    head = f"From: {sender}\r\nTo: post@example.test\r\nSubject: {subject or f'Anfrage {n}'}\r\n"
    if mid is not None:
        head += f"Message-ID: {mid}\r\n"
    if in_reply_to is not None:
        head += f"In-Reply-To: {in_reply_to}\r\n"
    if references is not None:
        head += f"References: {references}\r\n"
    head += "Date: Sun, 1 Mar 2026 09:00:00 +0000\r\nContent-Type: text/plain; charset=utf-8\r\n"
    return (head + f"\r\n{body}\r\n").encode()


@dataclass
class Intake:
    taking: Taking
    clock: SettableClock
    counted: list[str] = field(default_factory=list)

    @property
    def box_id(self) -> str:
        return self.taking.box.id

    def put(self, raw: bytes, *, at: datetime = ARRIVED, uid: int | None = None) -> str:
        """Into the IMAP stub's inbox; the mail's remote id."""
        box = self.taking.box.imap.state.box
        return f"{box.validity}-{box.put(Mail(raw, at), uid)}"

    def loop(
        self,
        session: AsyncSession,
        *,
        providers: Mapping[str, MailProvider] = PROVIDERS,
        settings: Settings | None = None,
        paused: bool = False,
    ) -> MailPoll:
        return MailPoll(
            Beside(session),  # type: ignore[arg-type]
            clock=self.clock,
            paused=lambda: paused,
            settings=(lambda: settings) if settings is not None else get_settings,
            providers=providers,
        )

    async def round(self, session: AsyncSession, **kw: Any) -> list[str]:
        """One round; the outcomes it counted."""
        before = len(self.counted)
        await self.loop(session, **kw).round()
        return self.counted[before:]


@pytest.fixture
async def intake(
    people: People, taking: Taking, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> Intake:
    clock = SettableClock(T0)
    monkeypatch.setattr(intake_switch, "CLOCK", clock)
    made = Intake(taking, clock)
    original = metrics.took

    def took(outcome: str) -> None:
        made.counted.append(outcome)
        original(outcome)

    monkeypatch.setattr(metrics, "took", took)
    stored = await row(session, taking.box.id)
    assert stored is not None
    r = await people.alice.patch(
        of(taking.box.id), json={"version": stored.version, "intake": True}
    )
    assert r.status_code == 200, r.text
    return made


async def mailbox(session: AsyncSession, mailbox_id: object) -> Mailbox:
    found = await row(session, mailbox_id)
    assert found is not None
    return found


async def tickets(session: AsyncSession, space_id: object) -> list[WorkItem]:
    """The space's tickets, oldest first."""
    found = await session.scalars(
        select(WorkItem)
        .where(WorkItem.space_id == uuid.UUID(str(space_id)))
        .order_by(WorkItem.number)
        .execution_options(populate_existing=True)
    )
    return list(found)


@dataclass
class Ready:
    """A team mailbox with its intake on, on the committed database."""

    client: AsyncClient  # its moderator (the database's owner)
    space_id: str
    mailbox_id: str


async def ready(
    real_db: RealDb, make_real_client: MakeRealClient, stubs: MailStubs, clock: SettableClock
) -> Ready:
    async with real_db.database.session_factory() as session, session.begin():
        session.add(IntegrationSetting(org_id=real_db.org_id, mail_enabled=True))
    client = await make_real_client()
    await login(client, real_db.owner_email)
    space = await client.post("/api/spaces", json={"kind": "team", "name": "Post"})
    assert space.status_code == 201, space.text
    space_id = str(space.json()["id"])
    r = await client.post(f"/api/spaces/{space_id}/mailboxes", json=imap_body(stubs))
    assert r.status_code == 201, r.text
    box = r.json()["mailbox"]
    switched = intake_switch.CLOCK
    intake_switch.CLOCK = clock
    try:
        r = await client.patch(of(box["id"]), json={"version": box["version"], "intake": True})
    finally:
        intake_switch.CLOCK = switched
    assert r.status_code == 200, r.text
    return Ready(client, space_id, str(box["id"]))


type Hook = Callable[[str], Awaitable[None]]


class Hooked:
    """The real IMAP provider with hooks before `news` and before each `fetch_text`
    (given the mail's remote id); counts the calls."""

    def __init__(self, *, news: Hook | None = None, fetch: Hook | None = None) -> None:
        self.real = ImapProvider()
        self.on_news, self.on_fetch = news, fetch
        self.calls: list[str] = []

    async def news(self, access: Access, since: str | None, floor: datetime) -> News:
        self.calls.append("news")
        if self.on_news is not None:
            await self.on_news(since or "")
        return await self.real.news(access, since, floor)

    async def fetch_text(self, access: Access, remote_id: str, max_bytes: int) -> Fetched:
        self.calls.append(f"fetch {remote_id}")
        if self.on_fetch is not None:
            await self.on_fetch(remote_id)
        return await self.real.fetch_text(access, remote_id, max_bytes)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.real, name)

    @property
    def providers(self) -> Mapping[str, MailProvider]:
        return {"imap": self}  # type: ignore[dict-item]
