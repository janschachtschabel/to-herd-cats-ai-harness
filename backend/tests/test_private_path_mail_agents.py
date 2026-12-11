"""The private path of the agents' mail tools (plan M11 task 18, I1, I9, I10, J6): a
mail's words reach the run that may read them (its journal and its model) and nothing
else: no outbox payload, audit entry, log line or metric; the run view shows anyone but
the asker none of it (the run is marked); `mail` never imports `agents`."""

import ast
import json
import logging
from pathlib import Path

import pytest
from prometheus_client import generate_latest
from sqlalchemy import select

from app.core.metrics import REGISTRY
from app.core.outbox import EventOutbox
from app.modules.agents.run_models import Run, RunEvent, StopReason
from app.modules.audit.models import AuditLog
from tests.factories_agent_drive import call
from tests.factories_agent_mail import (
    STRANGER,
    SUBJECT,
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]

MAIL = Path(__file__).parents[1] / "app" / "modules" / "mail"
SECRETS = (STRANGER, SUBJECT, "fremd@example.test", "Fremde Person", "Rechnung")


async def test_mail_reaches_the_run_and_nothing_else(
    mail_bench: MailBench, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    m = mail_bench
    m.bench.stub.state.replies.extend(
        [
            call("search_mail", query="Rechnung"),
            call("read_mail", mailbox_id=m.id, remote_id=m.remote_id),
            {"content": "Erledigt."},
        ]
    )
    await m.bench.say("Was steht in meiner Post?")
    assert await m.bench.run_next() == StopReason.COMPLETED
    session = m.bench.session
    journal = json.dumps([e.content for e in await session.scalars(select(RunEvent))])
    assert STRANGER in journal and SUBJECT in journal  # the run's own
    assert "secret" not in journal.lower()  # never the access
    texts = [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    texts += [json.dumps(a.details) for a in await session.scalars(select(AuditLog))]
    texts += [str(r.__dict__) for r in caplog.records if r.name.startswith("app")]
    texts.append(generate_latest(REGISTRY).decode())
    assert not any(s in t for s in SECRETS for t in texts)
    run_id = (await session.scalars(select(Run.id))).one()
    for who in ("bob", "admin"):  # the run is hers alone
        r = await getattr(m.bench.people, who).get(
            f"/api/runs/{run_id}/events", params={"limit": 100}
        )
        assert r.status_code in (200, 404), r.text
        assert not any(s in r.text for s in SECRETS), who
    mine = await m.bench.people.alice.get(f"/api/runs/{run_id}/events", params={"limit": 100})
    assert mine.status_code == 200 and STRANGER in mine.text


def test_mail_never_imports_agents() -> None:
    for path in MAIL.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            assert not any(n.startswith("app.modules.agents") for n in names), path
