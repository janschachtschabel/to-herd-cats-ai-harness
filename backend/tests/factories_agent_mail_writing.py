"""Agents drafting and sending mail (plan M11 task 19): helpers over `mail_bench` (Alice's
own IMAP mailbox opened to her agents, the bench's agent alone with her): the agent at
level 4, a team mailbox in a team space, the calls, the drafts the run wrote and the
mails the SMTP stub received. Test modules import the fixtures (`__all__`)."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.modules.agents.run_models import StopReason
from app.modules.mail.draft_models import MailDraft
from app.modules.spaces.models import Space, SpaceKind
from tests.factories_agent_drive import call, tool_events
from tests.factories_agent_mail import (
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.factories_mailboxes import connect_imap
from tests.factories_spaces import MakeSpace

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]

BERTA = {"name": "Berta Beispiel", "address": "berta@example.test"}
TEXT = "Hallo Berta, anbei das Angebot."


def draft_call(mailbox: object = None, **fields: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"to": [BERTA], "subject": "Angebot", "text": TEXT, **fields}
    if mailbox is not None:
        body["mailbox_id"] = str(mailbox)
    return call("draft_mail", **body)


def send_call(draft_id: object) -> dict[str, Any]:
    return call("send_mail", draft_id=str(draft_id))


async def ask(m: MailBench, *replies: dict[str, Any], text: str = "Schreib Berta") -> Any:
    m.bench.stub.state.replies.extend([*replies, {"content": "Erledigt."}])
    await m.bench.say(text)
    return await m.bench.run_next()


async def go_on(m: MailBench, *replies: dict[str, Any]) -> StopReason | None:
    """The run taken up again (after a decision); `ask` queued its last answer already,
    `replies` come before it."""
    m.bench.stub.state.replies.extendleft(reversed(replies))
    return await m.bench.run_next()


async def level(m: MailBench, level: int) -> None:
    m.bench.agent.level = level
    await m.bench.session.flush()


async def grant(m: MailBench, tool: str, policy: str) -> None:
    admin = m.bench.people.admin
    url = f"/api/agents/{m.bench.agent.id}/tools"
    version = (await admin.get(url)).json()["version"]
    body = {"tools": [{"tool": tool, "policy": policy}], "version": version}
    r = await admin.put(url, json=body)
    assert r.status_code == 200, r.text


async def entries(m: MailBench, *names: str) -> list[dict[str, Any]]:
    wanted = set(names or ("draft_mail", "send_mail"))
    return [e for e in await tool_events(m.bench) if e["name"] in wanted]


async def drafts(m: MailBench, mailbox_id: object = None) -> list[MailDraft]:
    stmt = select(MailDraft).order_by(MailDraft.id).execution_options(populate_existing=True)
    if mailbox_id is not None:
        stmt = stmt.where(MailDraft.mailbox_id == uuid.UUID(str(mailbox_id)))
    return list(await m.bench.session.scalars(stmt))


def sent(m: MailBench) -> list[tuple[str, list[str], bytes]]:
    return list(m.stubs.smtp["tls"].state.messages)


def draft_id_in(text: str) -> str:
    return text.split("draft id=")[1].split()[0]


async def pending(client: AsyncClient) -> list[dict[str, Any]]:
    r = await client.get("/api/approvals", params={"state": "pending"})
    assert r.status_code == 200, r.text
    return list(r.json()["items"])


async def approval(client: AsyncClient, approval_id: object) -> dict[str, Any]:
    r = await client.get(f"/api/approvals/{approval_id}")
    assert r.status_code == 200, r.text
    found: dict[str, Any] = r.json()
    return found


async def decide(
    client: AsyncClient, found: dict[str, Any], decision: str, *, expect: int = 200
) -> dict[str, Any]:
    body = {"decision": decision, "version": found["version"]}
    r = await client.post(f"/api/approvals/{found['id']}/decide", json=body)
    assert r.status_code == expect, r.text
    answer: dict[str, Any] = r.json()
    return answer


async def team_box(
    m: MailBench, make_space: MakeSpace, *, alice: SpaceRole = SpaceRole.EDITOR
) -> tuple[Space, dict[str, Any]]:
    """A team space (Alice `alice`, Bob moderator), the agent an editor there, and a
    team mailbox Bob connected on the stubs."""
    users = m.bench.people.users
    members = [(users["alice"], alice), (users["bob"], SpaceRole.MODERATOR)]
    space = await make_space(SpaceKind.TEAM, members=members)
    await m.bench.join(space, SpaceRole.EDITOR)
    box = await connect_imap(m.bench.people.bob, m.stubs, space_id=space.id)
    return space, box


async def drafted(m: MailBench, mailbox: object = None, **fields: Any) -> str:
    """A draft the run writes (no release needed); its id."""
    assert await ask(m, draft_call(mailbox or m.id, **fields)) == StopReason.COMPLETED
    (entry,) = (await entries(m, "draft_mail"))[-1:]
    assert entry["text"].startswith("Draft saved"), entry["text"]
    return draft_id_in(entry["text"])
