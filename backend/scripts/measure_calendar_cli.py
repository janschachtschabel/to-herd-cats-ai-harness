"""The command line of the calendar's measurements (scripts/measure_calendar.py): its
subcommands and their options. The database is not one of them: it comes from
`HERD_MEASURE_DATABASE_URL` (`measure_calendar_app.database_url`)."""

import argparse

from scripts.measure_calendar_app import MARK, URL_VARIABLE

HELP = {
    "window": "measure the window, the route and availability (Task 3c, with „Meine Termine“)",
    "freebusy": "free/busy over the real route for 3 and for 20 people over 14 days",
    "reminders": "1,000 reminders due at once, fired by worker processes",
    "sync": "sync rounds of linked CalDAV accounts against the stub, by a worker process",
    "import": "importing a .ics of 5,000 events over the real route",
}


def parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in HELP.items():
        run = sub.add_parser(name, help=text)
        run.add_argument(
            "--own-database",
            action="store_true",
            help=f"take {URL_VARIABLE} although its name holds no {MARK!r} (yours alone)",
        )
        run.add_argument("--out", required=True)
        run.add_argument("--calls", type=int, default=200)
        if name == "window":
            run.add_argument("--extra-calls", type=int, default=50)
            run.add_argument("--only", nargs="*", help="measure only these cases")
        if name == "reminders":
            run.add_argument("--workers", type=int, default=3)
            run.add_argument("--reminders", type=int, default=1000)
        if name in ("reminders", "sync"):
            run.add_argument("--port", type=int, default=22300, help="first port of the processes")
        if name == "sync":
            run.add_argument("--accounts", type=int, default=200)
            run.add_argument("--events", type=int, default=50, help="in the stub's calendar")
        if name == "import":
            run.add_argument("--events", type=int, default=5000)
    return parser
