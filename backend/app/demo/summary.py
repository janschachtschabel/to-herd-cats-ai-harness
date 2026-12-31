"""The demo seed's last line: what was made, never a password or token."""

from pathlib import Path
from typing import TYPE_CHECKING

from app.demo import calendar as demo_calendar
from app.demo import drive as demo_drive
from app.demo import mail as demo_mail
from app.demo import mcp as demo_mcp
from app.demo import oidc as demo_oidc
from app.demo import pages as demo_pages
from app.demo.company.team import TEXTS as TEAMS
from app.demo.parts import SPACE

if TYPE_CHECKING:
    from app.demo.build import Seeded


def line(seeded: "Seeded", *, calendar_stub: str | None, totp_file: Path | None) -> str:
    people = ", ".join(seeded.emails.values())
    tickets = len(seeded.tickets.numbers)
    sprints = len(seeded.sprints)
    space = SPACE[seeded.locale]
    return (
        f"demo ready: space {space} ({seeded.space_id}), {tickets} tickets, "
        f"{sprints} sprints, people {people}"
        + (_files(seeded) if seeded.files else "")
        + (f", agents Hilda and Otto (ticket HC-{seeded.ai.ticket_number})" if seeded.ai else "")
        + (f", {len(seeded.automations.ids)} automations" if seeded.automations else "")
        + (
            f", second team {TEAMS[seeded.locale].service} ({seeded.service_space_id})"
            if seeded.service_space_id
            else ""
        )
        + ", MCP on with Anna's read token"
        + (
            f", external agent Pipeline (ticket HC-{seeded.mcp.ticket_number} waiting for pick-up)"
            if seeded.mcp.agent_id
            else ""
        )
        + (f", MCP server {demo_mcp.SERVER}" if seeded.mcp.server_id else "")
        + (
            f", sign-in {seeded.oidc.name} (sign-up for {demo_oidc.DOMAIN})"
            if seeded.oidc.provider_id
            else ""
        )
        + demo_calendar.summary(seeded.calendar, calendar_stub)
        + demo_drive.summary(seeded.drive, space)
        + demo_mail.summary(seeded.mail)
        + (f", TOTP for Ben (key in {totp_file})" if seeded.totp.enabled_for else "")
    )


def _files(seeded: "Seeded") -> str:
    texts = demo_pages.TEXTS[seeded.locale]
    return (
        f", {len(seeded.files)} files at the page {texts.leave_title}"
        f' (search "{texts.word}", or by meaning "{texts.question}")'
    )
