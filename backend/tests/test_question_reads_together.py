"""What stands behind many questions is judged together (`agents/told.py`): each question
gets the verdict it would get alone, and the number of statements does not grow with the
questions of a long chat."""

import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import event, select, update

from app.core.permissions import SpaceRole
from app.modules.agents import told
from app.modules.agents.ask_models import QuestionReads
from app.modules.agents.run_models import StopReason
from app.modules.ai.models import DataLocation
from app.modules.drive.link_models import DriveLink
from app.modules.messaging.models import Message
from app.modules.spaces.models import AiPolicy, Space, SpaceKind
from app.modules.tickets.models import WorkItem
from app.modules.wiki.models import Attachment, Page
from tests.factories_assistant import Chatting, chatting
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["chatting"]


@dataclass
class Asked:
    """A person's direct message with an agent in which her chat asked questions."""

    chatting: Chatting
    space: Space
    base: Message
    made: list[uuid.UUID] = field(default_factory=list)

    @property
    def session(self) -> Any:
        return self.chatting.bench.session

    async def page(self) -> str:
        alice = self.chatting.bench.people.alice
        page = await publish(alice, await new_page(alice, self.space.id, "S", content_md="x"))
        return str(page["id"])

    async def question(
        self, *behind: uuid.UUID, released: bool = False, row: bool = True, **read: Any
    ) -> uuid.UUID:
        """A question whose chat had read `read` and been given the questions `behind`."""
        base = self.base
        message = Message(
            org_id=base.org_id,
            conversation_id=base.conversation_id,
            author_type=base.author_type,
            author_id=base.author_id,
            kind=base.kind,
            body_md="Frage",
            created_at=base.created_at + timedelta(microseconds=len(self.made) + 1),
        )
        self.session.add(message)
        await self.session.flush()
        self.made.append(message.id)
        if row:
            spaces = read.pop("spaces", [])
            noted = {**read, **({"told": [str(one) for one in behind]} if behind else {})}
            self.session.add(
                QuestionReads(
                    message_id=message.id,
                    org_id=base.org_id,
                    released=released,
                    reads={"spaces": spaces, "read": noted},
                )
            )
            await self.session.flush()
        return message.id

    async def refused(self, *asked: uuid.UUID) -> set[uuid.UUID]:
        return await told.refused(self.session, self.base.org_id, set(asked), DataLocation.EXTERNAL)


@pytest_asyncio.fixture
async def asked(chatting: Chatting, make_space: MakeSpace) -> AsyncIterator[Asked]:
    bench = chatting.bench
    members = [(bench.people.users["alice"], SpaceRole.EDITOR)]
    space = await make_space(SpaceKind.OPEN, "P", members)
    first = await bench.say("eins")
    bench.stub.state.replies.append({"content": "ok"})
    assert await bench.run_next() == StopReason.COMPLETED
    base = await bench.session.get(Message, uuid.UUID(first["id"]))
    assert base is not None
    yield Asked(chatting, space, base)


@contextmanager
def counted(connection: Any) -> Iterator[list[str]]:
    seen: list[str] = []

    def note(_c: Any, _u: Any, statement: str, *_: Any) -> None:
        seen.append(statement)

    event.listen(connection, "before_cursor_execute", note)
    try:
        yield seen
    finally:
        event.remove(connection, "before_cursor_execute", note)


@pytest.mark.parametrize("locked", [False, True])
@pytest.mark.parametrize("shape", ["apart", "all before", "a chain"])
async def test_the_statements_do_not_grow_with_the_questions(
    asked: Asked, shape: str, locked: bool
) -> None:
    pages = [await asked.page() for _ in range(3)]
    shut = await asked.page()
    if locked:
        await asked.session.execute(update(Page).where(Page.id == shut).values(no_ai=True))
    connection = (await asked.session.connection()).sync_connection
    costs = []
    for many in (3, 30):
        for _ in range(many):
            before = {"apart": [], "all before": asked.made, "a chain": asked.made[-1:]}[shape]
            await asked.question(*before, pages=pages)
        last = await asked.question(*asked.made, pages=[*pages, shut])
        with counted(connection) as seen:
            out = await asked.refused(*asked.made)
            found = await told.behind(asked.session, asked.base.org_id, asked.made)
        assert (last in out, found.blocked) == (locked, locked)
        costs.append(len(seen))
    assert costs[0] == costs[1] <= 10


async def test_a_long_chat_is_answered_at_the_cost_of_a_short_one(asked: Asked) -> None:
    bench, pages = asked.chatting.bench, [await asked.page() for _ in range(3)]
    connection = (await asked.session.connection()).sync_connection
    costs = []
    for many in (2, 30):
        for _ in range(many):
            await asked.question(*asked.made, pages=pages)
        await bench.say("und jetzt?")
        bench.stub.state.replies.append({"content": "ok"})
        with counted(connection) as seen:
            assert await bench.run_next() == StopReason.COMPLETED
        costs.append(len(seen))
    assert costs[1] <= costs[0] + 5


async def test_each_question_is_judged_for_itself(asked: Asked, make_space: MakeSpace) -> None:
    """Whatever was closed since stops the questions that rest on it, and no other."""
    session, org = asked.session, asked.base.org_id
    alice = asked.chatting.bench.people.alice
    open_page, locked, trashed = [await asked.page() for _ in range(3)]
    await session.execute(update(Page).where(Page.id == locked).values(no_ai=True))
    await session.execute(
        update(Page).where(Page.id == trashed).values(trashed_at=asked.base.created_at)
    )
    r = await alice.post(f"/api/spaces/{asked.space.id}/tickets", json={"title": "T"})
    assert r.status_code == 201, r.text
    ticket = await session.scalar(select(WorkItem.id))
    files = [
        Attachment(
            org_id=org,
            space_id=asked.space.id,
            page_id=uuid.UUID(open_page),
            filename=f"{no_ai}.txt",
            mime="text/plain",
            size=1,
            sha256="0" * 64,
            storage_key=f"k/{uuid.uuid4()}",
            uploaded_by_type="user",
            uploaded_by_id=asked.base.author_id,
            no_ai=no_ai,
        )
        for no_ai in (False, True)
    ]
    links = [
        DriveLink(
            org_id=org,
            space_id=asked.space.id,
            space_target=True,
            file_id=name,
            title=name,
            mime="application/vnd.google-apps.folder",
            is_folder=True,
            folder_ids=[name, f"{name}-below"],
            walked_at=asked.base.created_at,
            added_by_type="user",
            added_by_id=asked.base.author_id,
            no_ai=no_ai,
        )
        for name, no_ai in (("open", False), ("shut", True))
    ]
    session.add_all([*files, *links])
    local = await make_space(SpaceKind.OPEN, "L", [])
    local.ai_policy, local.allowed_locations = AiPolicy.RESTRICTED, ["local"]
    await session.flush()

    good = [
        await asked.question(spaces=[str(asked.space.id)], pages=[open_page]),
        await asked.question(tickets=[str(ticket)]),
        await asked.question(attachments=[str(files[0].id)]),
        await asked.question(drive_links=[str(links[0].id)]),
        await asked.question(drive_files=["open-below", "elsewhere"]),
        await asked.question(released=True),
    ]
    bad = [
        await asked.question(pages=[open_page, locked]),
        await asked.question(pages=[trashed]),
        await asked.question(pages=[str(uuid.uuid4())]),
        await asked.question(tickets=[str(uuid.uuid4())]),
        await asked.question(attachments=[str(files[1].id)]),
        await asked.question(drive_links=[str(links[1].id)]),
        await asked.question(drive_files=["shut-below"]),
        await asked.question(spaces=[str(local.id)]),
        await asked.question(own_spaces=[str(local.id)], released=True),
        await asked.question(row=False),
    ]
    resting = await asked.question(*good, bad[0])
    further = await asked.question(resting, released=True)
    fine = await asked.question(*good)
    everything = {*good, *bad, resting, further, fine}
    assert await asked.refused(*everything) == {*bad, resting, further}
    for one in everything:
        assert await asked.refused(one) == ({one} & {*bad, resting, further})
    # What a refused one rests on is not named when only the resting one was asked about.
    assert await asked.refused(further, fine) == {further}


async def test_a_lock_set_between_two_checks_counts(asked: Asked) -> None:
    page = await asked.page()
    one = await asked.question(pages=[page])
    assert await asked.refused(one) == set()
    await asked.session.execute(update(Page).where(Page.id == page).values(no_ai=True))
    assert await asked.refused(one) == {one}


async def test_only_what_no_release_stands_before_binds_the_readers(asked: Asked) -> None:
    """Behind a question she released stands nothing for the leak rule or the draft mark;
    the policy's spaces and the outside mark stay."""
    alice = asked.chatting.bench.people.alice
    draft = str((await new_page(alice, asked.space.id, "Entwurf"))["id"])
    deep = await asked.question(pages=[draft], outside=True)
    released = await asked.question(deep, released=True)
    org, space = asked.base.org_id, asked.space.id
    found = await told.behind(asked.session, org, {released})
    assert (found.policy, found.outside) == ({space}, True)
    assert (found.readers, found.drafts, found.blocked) == (set(), set(), False)
    found = await told.behind(asked.session, org, {released, deep})
    assert (found.readers, found.drafts) == ({space}, {space})
