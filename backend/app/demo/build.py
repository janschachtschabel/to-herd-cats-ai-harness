"""The demo's content (`scripts/demo_seed.py` is the command; in the image since the
final package's Task 2, so the administration can load it too): the people, the team
space „Team Nord“ („Team North“ in English) and each area's builder in order (`seed`),
through the public API only, in one language (`Locale`: every builder's texts come from
its module's table; the people's names are the same in both). `Seeded` holds what was
made; `PARTS` names what a caller may leave out (`parts.py`)."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from app.demo import ai as demo_ai
from app.demo import automations as demo_automations
from app.demo import boards as demo_boards
from app.demo import calendar as demo_calendar
from app.demo import drive as demo_drive
from app.demo import mail as demo_mail
from app.demo import mcp as demo_mcp
from app.demo import messaging as demo_messaging
from app.demo import oidc as demo_oidc
from app.demo import pages as demo_pages
from app.demo import people as demo_people
from app.demo import sprints as demo_sprints
from app.demo import ticket_texts
from app.demo import tickets as demo_tickets
from app.demo import totp as demo_totp
from app.demo.api import DemoFailed, Locale, call, sign_in, sign_out
from app.demo.parts import ALL_PARTS, NEEDS, PARTS, SPACE, built_parts
from app.demo.tickets import SeededTickets

__all__ = ["ALL_PARTS", "NEEDS", "PARTS", "PEOPLE", "DemoExists", "Seeded", "built_parts", "seed"]

Connect = Callable[[], Awaitable[httpx.AsyncClient]]
Step = Callable[[str], Awaitable[None]]


async def _no_step(_part: str) -> None:
    return None


PEOPLE = {
    "anna": ("Anna Nord", "anna.nord@demo.example", "moderator"),
    "ben": ("Ben Berg", "ben.berg@demo.example", "editor"),
    "clara": ("Clara Klein", "clara.klein@demo.example", "viewer"),
}


class DemoExists(Exception):
    """The demo people exist already: the demo ran on this installation before."""


@dataclass
class Seeded:
    locale: Locale = "de"
    space_id: str = ""
    page_id: str = ""
    handbook_id: str = ""
    files: tuple[str, ...] = ()  # the files at "Urlaub" (pages.attach_files)
    ids: dict[str, str] = field(default_factory=dict)
    emails: dict[str, str] = field(default_factory=dict)
    channels: dict[str, str] = field(default_factory=dict)
    dm_id: str = ""
    board_id: str = ""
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


async def _people(admin: httpx.AsyncClient, password: str, seeded: Seeded) -> None:
    for key, (name, email, _role) in PEOPLE.items():
        body = {
            "name": name,
            "email": email,
            "password": password,
            "system_role": "member",
            "locale": seeded.locale,
        }
        response = await admin.post("/api/admin/users", json=body)
        if response.status_code == 409:
            raise DemoExists(email)
        if response.status_code != 201:
            raise DemoFailed(f"POST /api/admin/users: {response.status_code}")
        seeded.ids[key], seeded.emails[key] = str(response.json()["id"]), email


async def _space(admin: httpx.AsyncClient, seeded: Seeded) -> None:
    body = {"name": SPACE[seeded.locale], "kind": "team"}
    space = await call(admin, "POST", "/api/spaces", body)
    seeded.space_id = str(space["id"])
    for key, (_name, _email, role) in PEOPLE.items():
        member = {"member_type": "user", "member_id": seeded.ids[key], "role": role}
        await call(admin, "PUT", f"/api/spaces/{seeded.space_id}/members", member)


async def seed(
    connect: Connect,
    *,
    admin: httpx.AsyncClient | None = None,
    admin_email: str = "",
    admin_password: str = "",
    people_password: str,
    settle: Callable[[], Awaitable[None]],
    wait_seconds: float = 60,
    parts: frozenset[str] = ALL_PARTS,
    ai: demo_ai.Ai | None = None,
    mcp_stub: str | None = None,
    oidc_stub: str | None = None,
    totp_file: Path | None = None,
    calendar_stub: str | None = None,
    drive_stub: str | None = None,
    drive_authorize: demo_drive.Authorize | None = None,
    mail_stub: demo_mail.MailStub | None = None,
    on_part: Step | None = None,
    locale: Locale = "de",
) -> Seeded:
    """Creates the demo. `connect()` gives a new client (own cookies, CSRF header) of
    the installation; `admin`: a client signed in as an admin already (none: one signed
    in with `admin_email` and `admin_password`); `settle()` is awaited before the page
    discussion is used (a no-op against a running installation, whose worker writes the
    system entries); `parts`: what to build of `PARTS` (`built_parts`: the people and
    „Team Nord“ always); `ai`: the model for the agents (none: no agents); `mcp_stub`: an
    MCP server's address for the demo's server (none: no server); `oidc_stub`: an OIDC
    stub's issuer for the demo's sign-in provider (none: no provider); `totp_file`: TOTP
    for Ben, his key and recovery codes into this new file (none: no TOTP);
    `calendar_stub`: a CalDAV stub's address for Anna's connected calendar (none: no
    connection); `drive_stub`: the OAuth stub's address for Team Nord's Drive consent
    (none: no Drive; `drive_authorize` gives the consent, the stub asked over the network
    unless named); `mail_stub`: the mail stub for the team mailbox (none: no mail);
    `on_part`: awaited with `"people"` first, then with each part's name before it is
    built (the administration's load notes how far it came); `locale`: the language of
    everything it writes, and the people's."""
    built = built_parts(parts)
    step = on_part or _no_step
    seeded = Seeded(locale=locale)
    if admin is None:
        admin = await sign_in(await connect(), admin_email, admin_password)
    await step("people")
    await _people(admin, people_password, seeded)
    await _space(admin, seeded)
    people = {
        key: await sign_in(await connect(), email, people_password)
        for key, email in seeded.emails.items()
    }
    try:
        await demo_people.introduce(people, locale=locale)
        await _content(admin, people, seeded, built, step, settle=settle, wait_seconds=wait_seconds)
        if "boards" in built:
            await step("boards")
            seeded.board_id = await demo_boards.build(
                people, space_id=seeded.space_id, locale=locale
            )
        if "ai" in built and ai is not None:
            await step("ai")
            await _agents(admin, people, seeded, built, ai=ai, wait_seconds=wait_seconds)
        if "mcp" in built:
            await step("mcp")
            seeded.mcp = await demo_mcp.build(
                admin,
                people,
                ids=seeded.ids,
                space_id=seeded.space_id,
                with_agents=seeded.ai is not None,
                mcp_stub=mcp_stub,
                locale=locale,
            )
        if "oidc" in built:
            await step("oidc")
            seeded.oidc = await demo_oidc.build(admin, oidc_stub=oidc_stub, locale=locale)
        if "calendar" in built:
            await step("calendar")
            seeded.calendar = await demo_calendar.build(
                admin,
                people,
                space_id=seeded.space_id,
                ids=seeded.ids,
                calendar_stub=calendar_stub,
                locale=locale,
            )
        if "drive" in built:
            await step("drive")
            seeded.drive = await demo_drive.build(
                admin,
                people["anna"],
                space_id=seeded.space_id,
                epic_number=seeded.tickets.numbers[ticket_texts.TEXTS[locale].epic],
                drive_stub=drive_stub,
                authorize=drive_authorize,
                locale=locale,
            )
        if "mail" in built:
            await step("mail")
            seeded.mail = await demo_mail.build(
                admin, people["anna"], space_id=seeded.space_id, stub=mail_stub, locale=locale
            )
        if "totp" in built:
            await step("totp")
            seeded.totp = await demo_totp.build(  # last: it ends Ben's other sessions
                people["ben"],
                key="ben",
                email=seeded.emails["ben"],
                password=people_password,
                totp_file=totp_file,
            )
    finally:
        await sign_out(people.values())
    return seeded


async def _content(
    admin: httpx.AsyncClient,
    people: dict[str, httpx.AsyncClient],
    seeded: Seeded,
    built: frozenset[str],
    step: Step,
    *,
    settle: Callable[[], Awaitable[None]],
    wait_seconds: float,
) -> None:
    """Pages, messages, tickets and sprints, each as `built` says."""
    locale = seeded.locale
    if "pages" in built:
        await step("pages")
        seeded.handbook_id, seeded.page_id = await demo_pages.build(
            people["anna"], seeded.space_id, locale=locale
        )
        seeded.files = await demo_pages.attach_files(people["anna"], seeded.page_id, locale=locale)
    if "messaging" in built:
        await step("messaging")
        await demo_messaging.channels(people, seeded, locale=locale)
        await demo_messaging.direct_message(people, seeded, locale=locale)
        await settle()
        await demo_messaging.discussion(people, seeded, wait_seconds, locale=locale)
    if "tickets" not in built:
        return
    await step("tickets")
    seeded.tickets = await demo_tickets.build(
        admin,
        people,
        space_id=seeded.space_id,
        page_id=seeded.page_id,
        ids=seeded.ids,
        channel_id=seeded.channels[demo_messaging.TEXTS[locale].project],
        locale=locale,
    )
    if "sprints" in built:
        await step("sprints")
        seeded.sprints = await demo_sprints.build(
            people, space_id=seeded.space_id, seeded=seeded.tickets, locale=locale
        )
    await demo_tickets.comment(
        people,
        seeded.tickets,
        seeded.ids,
        settle=settle,
        wait_seconds=wait_seconds,
        locale=locale,
    )


async def _agents(
    admin: httpx.AsyncClient,
    people: dict[str, httpx.AsyncClient],
    seeded: Seeded,
    built: frozenset[str],
    *,
    ai: demo_ai.Ai,
    wait_seconds: float,
) -> None:
    """The agents at work and, with the channels, the automations."""
    seeded.ai = await demo_ai.build(
        admin,
        people,
        ai=ai,
        ids=seeded.ids,
        space_id=seeded.space_id,
        handbook_id=seeded.handbook_id,
        leave_id=seeded.page_id,
        wait_seconds=wait_seconds,
        locale=seeded.locale,
    )
    if "automations" in built:
        seeded.automations = await demo_automations.build(
            admin,
            people,
            ai=ai,
            agents=seeded.ai.agents,
            space_id=seeded.space_id,
            channels=seeded.channels,
            wait_seconds=wait_seconds,
            locale=seeded.locale,
        )
