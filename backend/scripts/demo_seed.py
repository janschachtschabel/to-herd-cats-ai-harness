"""Demo data for a fresh test installation (M1 to M4b), through the public API as the
browser uses it: three people, the team space "Team Nord" with two pages, two channels
with messages, thread replies, mentions and reactions, a direct message, a page
discussion that starts with the worker's system entries, and tickets (an epic with
stories, tasks and a bug in several statuses, assignments, tags, a linked page,
comments, a ticket key in a channel; see app/demo/tickets.py) and sprints (one
closed with its tally, one running, one planned, a backlog; app/demo/sprints.py);
with a model configured (`HERD_DEMO_AI_KIND`, see app/demo/ai_model.py) also agents at
work (M6) and automations and budgets (M7, app/demo/automations.py); MCP (M8,
app/demo/mcp.py): the switch on and Anna's read token, with a model an external
agent with a ticket waiting for pick-up, and with `--mcp-stub URL` a server on that
stub (never the outside network by default); sign-in (M9, app/demo/oidc.py): with
`--oidc-stub URL` only, an OIDC provider on that stub with self-registration for
demo.example (sign-ups wait for an admin's approval); the second factor (M9b,
app/demo/totp.py): with `--totp-file PATH` only, Ben signs in with TOTP, his key and
recovery codes in PATH (0600); calendars (M10, app/demo/calendar.py): the team
calendar „Team Nord“ with a weekly series and its answers, a kick-off with reminders, a
day out and a private appointment, and with `--calendar-stub URL` only Anna's CalDAV
account on that stub with its calendar linked; Google Drive (M11, app/demo/drive.py):
with `--drive-stub URL` only, Drive switched on, a Drive app on the OAuth stub at URL and
„Team Nord“ connected, a folder at the space and a document at the epic; mail (M11,
app/demo/mail.py): with `--mail-stub URL` only, the team mailbox „Team Nord Post“ on
the mail stub whose control routes answer at URL, its intake on, a customer's mail
arriving and a draft; and the rest of a small company (app/demo/company/): three more
people, the second team „Kundenservice“, more pages, tickets, conversations and events. `--locale en` builds it in English („Team North“, „Handbook“,
„Leave“, #team-north; the people's names stay), German by default. The content is
built by app/demo/build.py (`seed`), in the image since the final package's Task 2;
this file is only the command.

    cd backend && HERD_DEMO_ADMIN_PASSWORD=… HERD_DEMO_PASSWORD=… \\
        uv run python -m scripts.demo_seed --base http://127.0.0.1:8080 --admin admin@example.com \\
        [--mcp-stub https://localhost:8098/mcp] [--oidc-stub https://localhost:8100] \
        [--totp-file ben-totp.txt] [--calendar-stub https://localhost:8109] \
        [--drive-stub https://localhost:8106] [--mail-stub http://127.0.0.1:8114] \
        [--locale en]

`HERD_DEMO_ADMIN_PASSWORD` is the admin's password, `HERD_DEMO_PASSWORD` (at least 10
characters) becomes the demo people's password. Passwords are read from the
environment only, never from arguments, and never printed. The worker must run (role
`all`, or a worker beside the API): the script waits up to 60 s for the page's system
entries (and then for the tickets'). A second run stops before changing anything (the
demo people exist).
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

import httpx

from app.demo import ai as demo_ai
from app.demo import mail as demo_mail
from app.demo import summary as demo_summary
from app.demo.api import LOCALES, DemoFailed, Locale
from app.demo.build import DemoExists, seed


async def _main(
    base: str,
    admin_email: str,
    mcp_stub: str | None,
    oidc_stub: str | None,
    totp_file: Path | None,
    calendar_stub: str | None = None,
    drive_stub: str | None = None,
    mail_stub: str | None = None,
    locale: Locale = "de",
) -> int:
    admin_password = os.environ.get("HERD_DEMO_ADMIN_PASSWORD", "")
    people_password = os.environ.get("HERD_DEMO_PASSWORD", "")
    if not admin_password or len(people_password) < 10:
        print("set HERD_DEMO_ADMIN_PASSWORD and HERD_DEMO_PASSWORD (≥ 10 characters)")
        return 2
    clients: list[httpx.AsyncClient] = []

    async def connect() -> httpx.AsyncClient:
        client = httpx.AsyncClient(base_url=base, headers={"X-Requested-With": "herd"})
        clients.append(client)
        return client

    async def nothing() -> None:
        return None

    try:
        ai = demo_ai.from_env()
        seeded = await seed(
            connect,
            admin_email=admin_email,
            admin_password=admin_password,
            people_password=people_password,
            settle=nothing,
            ai=ai,
            mcp_stub=mcp_stub,
            oidc_stub=oidc_stub,
            totp_file=totp_file,
            calendar_stub=calendar_stub,
            drive_stub=drive_stub,
            mail_stub=await demo_mail.stub_at(mail_stub) if mail_stub else None,
            locale=locale,
        )
    except DemoExists as exists:
        print(f"demo data present already ({exists}); nothing changed")
        return 1
    except DemoFailed as failed:
        print(f"demo failed: {failed}")
        return 1
    finally:
        for client in clients:
            await client.aclose()
    print(demo_summary.line(seeded, calendar_stub=calendar_stub, totp_file=totp_file))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--base", default="http://127.0.0.1:8080")
    parser.add_argument("--admin", required=True, help="the admin's email")
    parser.add_argument(
        "--mcp-stub", help="an MCP server's address (a stub) for the demo's server; none: none"
    )
    parser.add_argument(
        "--oidc-stub", help="an OIDC stub's issuer for the demo's sign-in provider; none: none"
    )
    parser.add_argument(
        "--calendar-stub",
        help="a CalDAV stub's address for Anna's connected calendar; none: none",
    )
    parser.add_argument(
        "--drive-stub",
        help="the OAuth stub's address for Team Nord's Drive consent; none: no Drive",
    )
    parser.add_argument(
        "--mail-stub",
        help="the mail stub's control address for the team mailbox; none: no mail",
    )
    parser.add_argument(
        "--locale",
        choices=LOCALES,
        default="de",
        help="the language of the demo's content and its people; default de",
    )
    parser.add_argument(
        "--totp-file",
        type=Path,
        help="a new file for Ben's TOTP key and recovery codes; none: none",
    )
    args = parser.parse_args(argv)
    if args.totp_file is not None and args.totp_file.exists():
        print(f"{args.totp_file} exists already; choose a new file for the TOTP key")
        return 2
    stubs = (args.mcp_stub, args.oidc_stub)
    return asyncio.run(
        _main(
            args.base.rstrip("/"),
            args.admin,
            *stubs,
            args.totp_file,
            args.calendar_stub,
            args.drive_stub,
            args.mail_stub,
            args.locale,
        )
    )


if __name__ == "__main__":
    sys.exit(main())
