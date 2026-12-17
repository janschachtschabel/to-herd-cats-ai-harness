"""The mail measurements for the Steckbrief (plan M11 Task 23, decision 2: „jede Ansicht
kostet einen Anbieteraufruf“), each against the tests' IMAP stub run as processes with
a set delay, the API or a worker as processes of their own, on a database of the
measurement's own. The targets are fixed beforehand in scripts/measure_mail_report.py,
which judges the files.

    export HERD_MEASURE_DATABASE_URL=postgresql+asyncpg://herd:…@localhost:5433/herd_measure_x
    uv run python -m scripts.measure_mail view|memory|hanging --out run.json [--port 22400]
    uv run python -m scripts.measure_mail child --out run.json
    uv run python -m scripts.measure_mail intake|intake_slow --out run.json \
        [--interval 5] [--port 22400]
    uv run python -m scripts.measure_mail_report run.json [run2.json …]

- `view` (`measure_mail_view`): 20 people at once list their inbox and read a mail;
- `memory`: 8 calls at once with downloads of 25 MiB mails' attachments, the API's RSS;
- `hanging`: 8 calls to servers that never answer next to 50 ordinary ones;
- `child` (`measure_mail_child`): reading 2 MiB in the reader's child, time and memory;
- `intake`, `intake_slow` (`measure_mail_intake`): 100 team mailboxes with 5 new mails
  each, the lag of the worker's poll loop; `intake_slow` with 8 slow servers (MB-7).

The database comes from `HERD_MEASURE_DATABASE_URL` (never the command line) and must be
the measurement's own (its name holds `measure`, or `--own-database`): a run writes
people, spaces and mailboxes into it, deletes its rate-limit hits and switches earlier
runs' intakes off. Only Gmail is not measured (its stub is no process; one call is one
or a few HTTPS requests, as IMAP's one connection)."""

import argparse
import asyncio
import importlib
import json
import os
import subprocess
from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Any

from scripts.measure_calendar_app import MARK, URL_VARIABLE, database_url

HELP = {
    "view": "20 people list their inbox (50) and read a mail, against a stub of 200 ms",
    "memory": "8 calls at once with 25 MiB mails' attachments: the API's resident set",
    "hanging": "8 calls to servers that never answer next to 50 ordinary ones",
    "child": "reading a 2 MiB mail in the reader's child process: time and memory",
    "intake": "100 team mailboxes with 5 new mails each: the poll loop's lag",
    "intake_slow": "as intake, 8 of the mailboxes on a server answering after 10 s",
}
MODULES = {
    "view": "view",
    "memory": "view",
    "hanging": "view",
    "child": "child",
    "intake": "intake",
    "intake_slow": "intake",
}

type Command = Callable[[argparse.Namespace], Coroutine[Any, Any, dict[str, Any]]]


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
        if name != "child":
            run.add_argument("--port", type=int, default=22400, help="the process's internal port")
        if name.startswith("intake"):
            run.add_argument("--interval", type=int, default=5, help="HERD_MAIL_POLL_MINUTES")
    return parser


def _command(name: str) -> Command:
    module = importlib.import_module(f"scripts.measure_mail_{MODULES[name]}")
    found: Command = module.measure
    return found


def main() -> None:
    args = parser(__doc__ or "").parse_args()
    if args.command != "child":
        args.database_url = database_url(os.environ, own_database=args.own_database)
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607 - git from PATH, as a developer runs it
        capture_output=True,
        text=True,
        check=False,
    )
    args.head = head.stdout.strip()
    measured = asyncio.run(_command(args.command)(args))
    Path(args.out).write_text(json.dumps({"command": args.command, **measured}, indent=1))


if __name__ == "__main__":
    main()
