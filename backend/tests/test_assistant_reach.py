"""What the AI chat's start page may promise a person (`AssistantOut.areas`): only what
this installation and she can use now, never what an administrator merely left on."""

from typing import Any

from app.modules.agents.models import AgentStatus
from tests.factories_agent_drive import DriveBench, drive_bench
from tests.factories_agent_mail import (
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    set_ai_access,
)
from tests.factories_agents import Bench, bench
from tests.factories_assistant import set_up
from tests.factories_boards import SETTINGS as BOARD_SETTINGS
from tests.factories_drive import linked_file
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
from tests.factories_integrations import switch_on

__all__ = [
    "_drive_stub",
    "_mail_stubs",
    "_oauth_stub",
    "bench",
    "drive_app",
    "drive_bench",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "mail_bench",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "oauth_stub",
    "public_url",
    "secret_key",
]

ALWAYS = ["wiki", "tickets", "calendar", "channels", "memory"]


async def areas(client: Any) -> list[str]:
    r = await client.get("/api/assistant")
    assert r.status_code == 200, r.text
    found: list[str] = r.json()["areas"]
    return found


async def test_mail_and_drive_are_not_promised_where_there_are_none(bench: Bench) -> None:
    alice = bench.people.alice
    assert await areas(alice) == [
        "wiki",
        "tickets",
        "calendar",
        "channels",
        "boards",
        "agents",
        "memory",
    ]


async def test_what_is_switched_off_or_missing_is_left_out(bench: Bench) -> None:
    admin, alice = bench.people.admin, bench.people.alice
    version = (await admin.get(BOARD_SETTINGS)).json()["version"]
    r = await admin.put(BOARD_SETTINGS, json={"enabled": False, "version": version})
    assert r.status_code == 200, r.text
    bench.agent.status = AgentStatus.PAUSED
    await bench.session.flush()
    assert await areas(alice) == ALWAYS
    await set_up(bench, areas={"tickets": "off"})
    assert await areas(alice) == ["wiki", "calendar", "channels", "memory"]


async def test_mail_is_promised_with_a_mailbox_opened_to_ai(mail_bench: MailBench) -> None:
    alice, bob = mail_bench.bench.people.alice, mail_bench.bench.people.clients["bob"]
    assert "mail" in await areas(alice)
    assert "mail" not in await areas(bob)
    await set_ai_access(alice, mail_bench.box, False)
    assert "mail" not in await areas(alice)


async def test_drive_is_promised_with_a_link_ai_may_know_of(drive_bench: DriveBench) -> None:
    people = drive_bench.bench.people
    assert "drive" in await areas(people.alice)
    await switch_on(people.admin, drive=False, mail=None)
    assert "drive" not in await areas(people.alice)


async def test_a_model_without_tools_can_use_none(bench: Bench) -> None:
    bench.connection.supports_tools = False
    await bench.session.flush()
    assert await areas(bench.people.alice) == []
