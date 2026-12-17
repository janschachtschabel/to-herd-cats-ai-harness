"""Plan M11 decision 24, task 20: nothing of Drive or mail goes out over `/mcp`. No token
of any kind or mode is offered or may call a Drive or mail tool (the catalog's own,
found by their runners, so a later one is caught too); `read_ticket` and `read_page`
name no Drive link and no `mail_ref`, for an agent's run and over `/mcp` alike, while a
ticket made from a mail stays an ordinary, readable ticket. And every route M11 added
is in the route table and counted against the write limit or exempt with a reason."""

import uuid
from typing import Any

import pytest
from fastapi.routing import APIRoute, iter_route_contexts
from mcp.shared.exceptions import MCPError

from app.modules.agents.toolbox import drive_tools, mail_writing
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.auth.write_limits import count_write
from app.modules.mail.ref_models import MailRef, identity_hash
from app.web.public import create_public_app
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import DriveBench, attach, drive_bench, use
from tests.factories_drive import REPORT, REPORT_NAME, linked_file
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
from tests.factories_external_agents import agent_token, make_external
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_tokens import mcp_on, new_token
from tests.factories_wiki import new_page, publish
from tests.factories_writing import Work
from tests.route_table import ROUTES, UNSAFE
from tests.test_write_limit_routes import EXEMPT

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_bench",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]

# The catalog's Drive and mail tools: whatever asks a provider (`ToolSpec.outside`) and
# whatever the Drive and mail tool modules hold (`list_drive_links`, `draft_mail`).
PROVIDER_TOOLS = frozenset(
    name
    for name, spec in CATALOG.items()
    if spec.outside is not None
    or spec.run.__module__ in (drive_tools.__name__, mail_writing.__name__)
)

TOKENS = ("personal-read", "personal-write", "agent-read", "agent-write")


def test_the_provider_tools_are_all_found() -> None:
    assert {
        "list_drive_links",
        "search_drive",
        "read_drive_file",
        "search_mail",
        "read_mail",
        "draft_mail",
        "send_mail",
    } <= PROVIDER_TOOLS


async def _token(work: Work, kind: str) -> str:
    owner, mode = kind.split("-")
    if owner == "personal":
        made = await new_token(work.bench.people.alice, mode=mode)
    else:  # an external agent's token, at the highest level it can have
        agent = await make_external(work, name=f"Codi-{mode}", level=2)
        made = await agent_token(work.admin, agent, mode=mode)
    return str(made["secret"])


@pytest.mark.parametrize("kind", TOKENS)
async def test_mcp_offers_no_drive_or_mail_tool(work: Work, connect: Connect, kind: str) -> None:
    await mcp_on(work.admin)
    secret = await _token(work, kind)
    async with connect(secret) as client:
        offered = {tool.name for tool in (await client.list_tools()).tools}
        assert offered, kind  # the token works: it is offered the reading tools at least
        assert not offered & PROVIDER_TOOLS, kind
        for name in sorted(PROVIDER_TOOLS):  # nor can a client call one by its name
            with pytest.raises(MCPError, match="Unknown tool"):
                await client.call_tool(name, {})


# What a run or a client must never learn from a ticket or a page: the files' names and
# ids, the links' ids, and the mail a ticket came from (where it lies, its Message-ID).
REF_REMOTE = "77-4242"
REF_MESSAGE_ID = "<herkunft-quarzfalke@example.test>"
DRIVE_WORDS = (REPORT_NAME, "Gehalt.txt", "d-team name", "f-in name", "Gehalt", "Quartalsbericht")


async def _marked(d: DriveBench) -> tuple[str, list[str]]:
    """A published page of space „Nord“ with a Drive link, and a `mail_ref` on the
    ticket (as a mail taken over leaves one): the page's id and every word to hide."""
    bob = d.bench.people.bob
    page = await publish(bob, await new_page(bob, d.files.space.id, "Ablage", content_md="Text"))
    on_page = await attach(bob, d.files, d.files.space_account, "f-in", page=page["id"])
    ref = MailRef(
        org_id=d.files.space.org_id,
        mailbox_id=None,
        remote_id=REF_REMOTE,
        message_id=REF_MESSAGE_ID,
        message_id_hash=identity_hash(REF_MESSAGE_ID, REF_REMOTE),
        space_id=d.files.space.id,
        ticket_id=uuid.UUID(d.files.ticket["id"]),
    )
    d.bench.session.add(ref)
    await d.bench.session.flush()
    links = [d.files.link["id"], d.folder["id"], d.mine["id"], on_page["id"]]
    hidden = [*DRIVE_WORDS, REPORT, "d-team", "f-mine", *links, str(ref.id), REF_REMOTE]
    return str(page["id"]), [*hidden, REF_MESSAGE_ID, "herkunft", "mail_ref", "drive"]


def _clean(text: str, hidden: list[str]) -> None:
    found = [word for word in hidden if word.lower() in text.lower()]
    assert not found, (found, text)


async def test_read_ticket_and_read_page_name_no_drive_link_and_no_mail_ref(
    drive_bench: DriveBench, connect: Connect
) -> None:
    d = drive_bench
    page_id, hidden = await _marked(d)
    key = d.ticket

    ctx = await ctx_in(d.bench)  # Alice's DM alone with the agent: her own links too
    ticket = await use(ctx, "read_ticket", key=key)
    page = await use(ctx, "read_page", page_id=page_id)
    assert not ticket.failed and "Bericht prüfen" in ticket.text, ticket.text
    assert not page.failed and "Ablage" in page.text, page.text
    for said in (ticket.text, page.text):
        _clean(said, hidden)

    await mcp_on(d.bench.people.admin)
    token = await new_token(d.bench.people.alice)
    async with connect(token["secret"]) as client:
        over_mcp = [
            await client.call_tool("read_ticket", {"key": key}),
            await client.call_tool("read_page", {"page_id": page_id}),
        ]
    assert not any(result.is_error for result in over_mcp)
    ticket_text, page_text = (text_of(result) for result in over_mcp)
    assert "Bericht prüfen" in ticket_text and "Ablage" in page_text
    for said in (ticket_text, page_text):
        _clean(said, hidden)


# The modules whose routes M11 added (plan M11 tasks 1–19).
M11_MODULES = ("app.modules.drive.", "app.modules.mail.", "app.modules.integrations.")


def _m11_routes() -> dict[tuple[str, str], int]:
    """(method, path) of every `/api` route M11 added: how often it is counted."""
    found: dict[tuple[str, str], int] = {}
    for context in iter_route_contexts(create_public_app().routes):
        route, path = context.original_route, str(context.path)
        if not isinstance(route, APIRoute) or not path.startswith("/api"):
            continue
        if not str(route.endpoint.__module__).startswith(M11_MODULES):
            continue
        counted = sum(1 for d in context.dependencies if d.dependency is count_write)
        for method in route.methods or ():
            found[(method, path)] = counted
    return found


def test_every_new_route_is_in_the_route_table_and_counted_or_exempt() -> None:
    routes = _m11_routes()
    assert len(routes) >= 60, len(routes)  # Drive, mail and the switches all found
    table: dict[tuple[str, str], Any] = {(m, t): guard for m, t, guard in ROUTES}
    unlisted = sorted(routes.keys() - table.keys())
    assert not unlisted, f"guard these in tests/route_table.py: {unlisted}"
    assert not [key for key in routes if table[key] == "public"]  # no M11 route is open
    unsafe = {key: counted for key, counted in routes.items() if key[0] in UNSAFE}
    undecided = sorted(key for key, counted in unsafe.items() if not counted and key not in EXEMPT)
    assert not undecided, f"count these writes or exempt them: {undecided}"
    assert all(counted <= 1 for counted in unsafe.values())
    # Only the organisation's switches are exempt (a setting, like every admin setting).
    assert {key for key in unsafe if key in EXEMPT} == {("PUT", "/api/admin/integration-settings")}
