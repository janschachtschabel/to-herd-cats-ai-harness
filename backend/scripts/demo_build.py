"""The demo's content (`demo_seed.py` is the command; split from it, review M11c
RM11C-5): the people, the team space „Team Nord“ and each area's builder in order
(`seed`), through the public API only. `Seeded` holds what was made."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from scripts import (
    demo_ai,
    demo_automations,
    demo_calendar,
    demo_drive,
    demo_mail,
    demo_mcp,
    demo_messaging,
    demo_oidc,
    demo_pages,
    demo_sprints,
    demo_tickets,
    demo_totp,
)
from scripts.demo_api import DemoFailed, call
from scripts.demo_tickets import SeededTickets

Connect = Callable[[], Awaitable[httpx.AsyncClient]]

PEOPLE = {
    "anna": ("Anna Nord", "anna.nord@demo.example", "moderator"),
    "ben": ("Ben Berg", "ben.berg@demo.example", "editor"),
    "clara": ("Clara Klein", "clara.klein@demo.example", "viewer"),
}


class DemoExists(Exception):
    """The demo people exist already: the demo ran on this installation before."""


@dataclass
class Seeded:
    space_id: str = ""
    page_id: str = ""
    handbook_id: str = ""
    ids: dict[str, str] = field(default_factory=dict)
    emails: dict[str, str] = field(default_factory=dict)
    channels: dict[str, str] = field(default_factory=dict)
    dm_id: str = ""
    tickets: SeededTickets = field(default_factory=SeededTickets)
    sprints: dict[str, str] = field(default_factory=dict)  # ids by name
    ai: demo_ai.SeededAi | None = None
    automations: demo_automations.SeededAutomations | None = None
    mcp: demo_mcp.SeededMcp = field(default_factory=demo_mcp.SeededMcp)
    oidc: demo_oidc.SeededOidc = field(default_factory=demo_oidc.SeededOidc)
    totp: demo_totp.SeededTotp = field(default_factory=demo_totp.SeededTotp)
    calendar: demo_calendar.SeededCalendar = field(default_factory=demo_calendar.SeededCalendar)
    drive: demo_drive.SeededDrive = field(default_factory=demo_drive.SeededDrive)
    mail: demo_mail.SeededMail = field(default_factory=demo_mail.SeededMail)


async def _login(connect: Connect, email: str, password: str) -> httpx.AsyncClient:
    client = await connect()
    await call(client, "POST", "/api/auth/login", {"email": email, "password": password})
    return client


async def _people(admin: httpx.AsyncClient, password: str, seeded: Seeded) -> None:
    for key, (name, email, _role) in PEOPLE.items():
        body = {"name": name, "email": email, "password": password, "system_role": "member"}
        response = await admin.post("/api/admin/users", json=body)
        if response.status_code == 409:
            raise DemoExists(email)
        if response.status_code != 201:
            raise DemoFailed(f"POST /api/admin/users: {response.status_code}")
        seeded.ids[key], seeded.emails[key] = str(response.json()["id"]), email


async def _space(admin: httpx.AsyncClient, seeded: Seeded) -> None:
    space = await call(admin, "POST", "/api/spaces", {"name": "Team Nord", "kind": "team"})
    seeded.space_id = str(space["id"])
    for key, (_name, _email, role) in PEOPLE.items():
        member = {"member_type": "user", "member_id": seeded.ids[key], "role": role}
        await call(admin, "PUT", f"/api/spaces/{seeded.space_id}/members", member)


async def seed(
    connect: Connect,
    *,
    admin_email: str,
    admin_password: str,
    people_password: str,
    settle: Callable[[], Awaitable[None]],
    wait_seconds: float = 60,
    ai: demo_ai.Ai | None = None,
    mcp_stub: str | None = None,
    oidc_stub: str | None = None,
    totp_file: Path | None = None,
    calendar_stub: str | None = None,
    drive_stub: str | None = None,
    drive_authorize: demo_drive.Authorize | None = None,
    mail_stub: demo_mail.MailStub | None = None,
) -> Seeded:
    """Creates the demo. `connect()` gives a new client (own cookies, CSRF header) of
    the installation; `settle()` is awaited before the page discussion is used (a no-op
    against a running installation, whose worker writes the system entries); `ai`: the
    model for the agents (none: no agents); `mcp_stub`: an MCP server's address for the
    demo's server (none: no server); `oidc_stub`: an OIDC stub's issuer for the demo's
    sign-in provider (none: no provider); `totp_file`: TOTP for Ben, his key and recovery
    codes into this new file (none: no TOTP); `calendar_stub`: a CalDAV stub's address
    for Anna's connected calendar (none: no connection); `drive_stub`: the OAuth stub's
    address for Team Nord's Drive consent (none: no Drive; `drive_authorize` gives the
    consent, the stub asked over the network unless named); `mail_stub`: the mail stub
    for the team mailbox (none: no mail)."""
    seeded = Seeded()
    admin = await _login(connect, admin_email, admin_password)
    await _people(admin, people_password, seeded)
    await _space(admin, seeded)
    people = {
        key: await _login(connect, email, people_password) for key, email in seeded.emails.items()
    }
    seeded.handbook_id, seeded.page_id = await demo_pages.build(people["anna"], seeded.space_id)
    await demo_messaging.channels(people, seeded)
    await demo_messaging.direct_message(people, seeded)
    await settle()
    await demo_messaging.discussion(people, seeded, wait_seconds)
    seeded.tickets = await demo_tickets.build(
        admin,
        people,
        space_id=seeded.space_id,
        page_id=seeded.page_id,
        ids=seeded.ids,
        channel_id=seeded.channels["projekt-kranich"],
    )
    seeded.sprints = await demo_sprints.build(
        people, space_id=seeded.space_id, seeded=seeded.tickets
    )
    await demo_tickets.comment(
        people, seeded.tickets, seeded.ids, settle=settle, wait_seconds=wait_seconds
    )
    if ai is not None:
        seeded.ai = await demo_ai.build(
            admin,
            people,
            ai=ai,
            ids=seeded.ids,
            space_id=seeded.space_id,
            handbook_id=seeded.handbook_id,
            leave_id=seeded.page_id,
            wait_seconds=wait_seconds,
        )
        seeded.automations = await demo_automations.build(
            admin,
            people,
            ai=ai,
            agents=seeded.ai.agents,
            space_id=seeded.space_id,
            channels=seeded.channels,
            wait_seconds=wait_seconds,
        )
    seeded.mcp = await demo_mcp.build(
        admin,
        people,
        ids=seeded.ids,
        space_id=seeded.space_id,
        with_agents=ai is not None,
        mcp_stub=mcp_stub,
    )
    seeded.oidc = await demo_oidc.build(admin, oidc_stub=oidc_stub)
    seeded.calendar = await demo_calendar.build(
        admin, people, space_id=seeded.space_id, ids=seeded.ids, calendar_stub=calendar_stub
    )
    seeded.drive = await demo_drive.build(
        admin,
        people["anna"],
        space_id=seeded.space_id,
        epic_number=seeded.tickets.numbers[demo_tickets.EPIC],
        drive_stub=drive_stub,
        authorize=drive_authorize,
    )
    seeded.mail = await demo_mail.build(
        admin, people["anna"], space_id=seeded.space_id, stub=mail_stub
    )
    seeded.totp = await demo_totp.build(  # last: it ends Ben's other sessions
        people["ben"],
        key="ben",
        email=seeded.emails["ben"],
        password=people_password,
        totp_file=totp_file,
    )
    return seeded
