"""Review R18-5: a run reads her Gmail mailbox through `search_mail` and `read_mail`
(the Gmail stub), its access renewed at the OAuth stub once Google refuses the token,
with no transaction open while Google answers (`outside_step.py`)."""

import ipaddress
import json
from dataclasses import replace
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import egress
from app.modules.agents.run_models import StopReason
from app.modules.oauth.models import OAuthClient
from tests.factories_agent_drive import call, tool_events
from tests.factories_agent_mail import set_ai_access
from tests.factories_agents import Bench
from tests.factories_mailboxes_gmail import (
    _gmail_stub,
    _oauth_stub,
    connect_gmail,
    gmail_mailing,
    gmail_stub,
    mail_app,
    oauth_stub,
    public_url,
)
from tests.factories_oauth import oauth_units
from tests.mail_provider_contract import START
from tests.support.gmail_stub import GmailStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_gmail_stub",
    "_oauth_stub",
    "gmail_mailing",
    "gmail_stub",
    "mail_app",
    "oauth_stub",
    "oauth_units",
    "public_url",
]

WORDS = "Gmail-Fremdtext-0815"


def _stranger() -> bytes:
    return (
        "From: Fremde Person <fremd@example.test>\r\nTo: team.mail@example.com\r\n"
        "Subject: Rechnung per Gmail\r\nMessage-ID: <gm-1@example.test>\r\n"
        "Date: Sun, 1 Mar 2026 09:00:00 +0000\r\nContent-Type: text/plain; charset=utf-8\r\n"
        f"\r\nHallo,\r\n{WORDS}: Rechnung anbei.\r\n"
    ).encode()


async def _resolve(host: str, port: int) -> list[str]:
    if host.endswith(".test"):
        return ["127.0.0.1"]
    try:
        return [str(ipaddress.ip_address(host))]  # the model's stub
    except ValueError:
        raise OSError("unknown name") from None


@pytest.fixture
async def gmail_box(
    bench: Bench,
    oauth_units: None,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, Any]:
    monkeypatch.setattr(egress, "_network", replace(egress._network, resolver=_resolve))
    alice = bench.people.alice
    connected = await connect_gmail(alice, oauth_stub, mail_app)
    assert connected.status == "connected", connected.status
    r = await alice.get("/api/mailboxes")
    assert r.status_code == 200, r.text
    [box] = [b for b in r.json()["items"] if b["id"] == connected.mailbox["id"]]
    assert box["state"] == "active", box
    return await set_ai_access(alice, box, True)


async def test_a_run_reads_her_gmail_and_renews_a_refused_token(
    bench: Bench,
    gmail_box: dict[str, Any],
    gmail_mailing: GmailStub,
    oauth_stub: OAuthStub,
    session: AsyncSession,
) -> None:
    remote_id = gmail_mailing.state.put(_stranger(), arrived=START)
    gmail_mailing.state.refused.update(oauth_stub.state.issued)  # Google refuses it now
    bench.stub.state.replies.extend(
        [
            call("search_mail", query="Rechnung"),
            call("read_mail", mailbox_id=gmail_box["id"], remote_id=remote_id),
            {"content": "Erledigt."},
        ]
    )
    await bench.say("Was kam per Gmail?")
    assert await bench.run_next() == StopReason.COMPLETED
    search, read = [e for e in await tool_events(bench) if e["name"].endswith("_mail")]
    assert not search.get("failed") and remote_id in search["text"]
    assert WORDS in read["text"] and read["outside"] == "mail"
    assert read["read"].get("personal") or search["read"]["personal"]
    renewed = [t for t in oauth_stub.state.issued if t not in gmail_mailing.state.refused]
    assert renewed and {r.token for r in gmail_mailing.state.log[-2:]} <= set(renewed)
    sent = json.dumps(bench.stub.state.log[-1].body["messages"])
    assert '<untrusted source=\\"mail\\"' in sent and WORDS in sent
