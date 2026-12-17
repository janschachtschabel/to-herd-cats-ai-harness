"""The demo seed's last line: what was made, never a password or token."""

from pathlib import Path
from typing import TYPE_CHECKING

from scripts import demo_calendar, demo_drive, demo_mail, demo_mcp, demo_oidc

if TYPE_CHECKING:
    from scripts.demo_build import Seeded


def line(seeded: "Seeded", *, calendar_stub: str | None, totp_file: Path | None) -> str:
    people = ", ".join(seeded.emails.values())
    tickets = len(seeded.tickets.numbers)
    sprints = len(seeded.sprints)
    return (
        f"demo ready: space Team Nord ({seeded.space_id}), {tickets} tickets, "
        f"{sprints} sprints, people {people}"
        + (f", agents Hilda and Otto (ticket HC-{seeded.ai.ticket_number})" if seeded.ai else "")
        + (f", {len(seeded.automations.ids)} automations" if seeded.automations else "")
        + ", MCP on with Anna's read token"
        + (
            f", external agent Pipeline (ticket HC-{seeded.mcp.ticket_number} waiting for pick-up)"
            if seeded.mcp.agent_id
            else ""
        )
        + (f", MCP server {demo_mcp.SERVER}" if seeded.mcp.server_id else "")
        + (
            f", sign-in {demo_oidc.NAME} (sign-up for {demo_oidc.DOMAIN})"
            if seeded.oidc.provider_id
            else ""
        )
        + demo_calendar.summary(seeded.calendar, calendar_stub)
        + demo_drive.summary(seeded.drive)
        + demo_mail.summary(seeded.mail)
        + (f", TOTP for Ben (key in {totp_file})" if seeded.totp.enabled_for else "")
    )
