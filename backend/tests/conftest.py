"""Test fixtures: real Postgres (herd_test), one rolled-back transaction per test."""

import json
import os
import warnings
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

os.environ["HERD_ENVIRONMENT"] = "test"  # before any app import: enables /api/_test/*

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import MetaData, text  # noqa: E402
from sqlalchemy.engine import Connection, make_url  # noqa: E402
from sqlalchemy.exc import SAWarning  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession  # noqa: E402

from app import launch  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.db import get_reading_session, get_session, make_engine  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.core.migrations import upgrade_head  # noqa: E402
from app.modules.setup import state as setup_state  # noqa: E402
from app.web.internal import create_internal_app, get_engine  # noqa: E402
from app.web.public import create_public_app  # noqa: E402
from tests.app_session import reading_session_override, session_override  # noqa: E402
from tests.factories import (  # noqa: E402, F401
    guest,
    guest_client,
    make_user,
    member,
    member_client,
    org,
    owner,
    owner_user,
)
from tests.factories_agents import bench  # noqa: E402, F401
from tests.factories_ai import (  # noqa: E402, F401
    _plain_stub,
    _tls_stub,
    openai_stub,
    openai_tls_stub,
    stub_egress,
    stub_network,
)
from tests.factories_caldav import _caldav_stub, caldav_egress, caldav_stub  # noqa: E402, F401
from tests.factories_calendar import private_event  # noqa: E402, F401
from tests.factories_catalog import catalog_dir  # noqa: E402, F401
from tests.factories_collab import collab, internal, internal_token  # noqa: E402, F401
from tests.factories_commissioning import commissioning  # noqa: E402, F401
from tests.factories_connectors import ai_people, secret_key  # noqa: E402, F401
from tests.factories_dms import people  # noqa: E402, F401
from tests.factories_external import ext  # noqa: E402, F401
from tests.factories_groups import group, group_with_member, make_group  # noqa: E402, F401
from tests.factories_index import indexing, model_dir  # noqa: E402, F401
from tests.factories_mail import _mail_stubs, mail_egress, mail_stubs  # noqa: E402, F401
from tests.factories_mcp import _mcp_stub, mcp_egress, mcp_stub  # noqa: E402, F401
from tests.factories_mcp_endpoint import connect, mcp_app, mcp_http  # noqa: E402, F401
from tests.factories_messaging import chat  # noqa: E402, F401
from tests.factories_oauth import (  # noqa: E402, F401
    _oauth_stub,
    oauth_egress,
    oauth_ready,
    oauth_stub,
    oauth_units,
    public_url,
)
from tests.factories_oidc import _oidc_stub, oidc_egress, oidc_stub  # noqa: E402, F401
from tests.factories_restore import target  # noqa: E402, F401
from tests.factories_s3 import _s3_stub, s3_storage, s3_stub  # noqa: E402, F401
from tests.factories_sessions import session_time  # noqa: E402, F401
from tests.factories_setup import fresh  # noqa: E402, F401
from tests.factories_skills import lab  # noqa: E402, F401
from tests.factories_spaces import make_space, open_space, team_space  # noqa: E402, F401
from tests.factories_subscriptions import _ics_stub, ics_egress, ics_stub  # noqa: E402, F401
from tests.factories_subscriptions_api import moderated, subscription_key  # noqa: E402, F401
from tests.factories_tickets import desk  # noqa: E402, F401
from tests.factories_totp import totp_time  # noqa: E402, F401
from tests.factories_wiki import wiki  # noqa: E402, F401
from tests.factories_writing import work  # noqa: E402, F401
from tests.live_people import live, pair  # noqa: E402, F401
from tests.real_db import make_real_client, real_app, real_db  # noqa: E402, F401
from tests.support.vector_ext import ensure as ensure_vector  # noqa: E402

configure_logging(get_settings())


def json_lines(text: str) -> list[dict[str, Any]]:
    """The JSON log lines in captured output; anything else (pytest noise) is skipped."""
    lines = []
    for raw in text.splitlines():
        try:
            parsed = json.loads(raw)
        except ValueError:
            continue
        if isinstance(parsed, dict):
            lines.append(parsed)
    return lines


def last_line(capsys: pytest.CaptureFixture[str], message: str) -> str:
    """The last captured JSON log line whose message is `message`, as raw text."""
    matches = [
        line for line in json_lines(capsys.readouterr().out) if line.get("message") == message
    ]
    assert matches, f"no log line with message {message!r}"
    return json.dumps(matches[-1])


def _drop_everything(connection: Connection) -> None:
    """Whatever an earlier run left behind, including alembic_version and the
    migrations' trigger functions (which dropping the tables leaves in place)."""
    existing = MetaData()
    with warnings.catch_warnings():  # herd_vector.vector, a type it does not know
        warnings.simplefilter("ignore", SAWarning)
        existing.reflect(connection)
    existing.drop_all(connection)
    functions = connection.execute(
        text(
            "SELECT p.oid::regprocedure::text FROM pg_proc p"
            " JOIN pg_namespace n ON n.oid = p.pronamespace"
            " WHERE n.nspname = current_schema() AND p.proname LIKE 'herd\\_%'"
        )
    ).scalars()
    for signature in list(functions):
        connection.execute(text(f"DROP FUNCTION {signature}"))


@pytest.fixture(autouse=True)
def no_heap_freeze(monkeypatch: pytest.MonkeyPatch) -> None:
    """`launch.serve` freezes the heap of the process it runs in; in a test that would
    be the whole pytest process (review M10 task 4, R4-5). `test_launch.py` sees that
    serving calls it; `test_heap.py` calls the function itself and unfreezes."""
    monkeypatch.setattr(launch, "freeze_startup_heap", lambda: None)


@pytest.fixture(autouse=True)
def setup_forgotten() -> None:
    """A process remembers a closed setup wizard for good (`setup/state.py`); every test
    starts on a database it judges anew."""
    setup_state.forget()


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    """Files (attachments) of each test go to a directory of its own."""
    path = tmp_path / "data"
    monkeypatch.setattr(get_settings(), "data_dir", path)
    return path


@pytest.fixture(scope="session")
async def engine() -> AsyncIterator[AsyncEngine]:
    """The schema is built by the migrations, so the tests run against what production
    runs; test_migrations checks that the migrated schema matches the models."""
    await ensure_vector(make_url(get_settings().test_database_url))
    engine = make_engine(get_settings().test_database_url)
    async with engine.begin() as conn:
        await conn.run_sync(_drop_everything)
        await conn.run_sync(upgrade_head)
    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    async with engine.connect() as conn:
        trans = await conn.begin()
        session = AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            yield session
        finally:
            await session.close()
            await trans.rollback()


MakeClient = Callable[..., Awaitable[AsyncClient]]


@pytest.fixture
async def make_client(session: AsyncSession) -> AsyncIterator[MakeClient]:
    """New clients of one public app, all on the test session; each has its own cookies.

    `csrf=True` sends the `X-Requested-With: herd` header the browser app sends;
    `base_url="https://test"` is a browser that reached the app over https."""
    app = create_public_app()
    _session_override = session_override(session)

    app.dependency_overrides[get_session] = _session_override
    # a streamed answer reads on the test session too (it holds the test's rows)
    app.dependency_overrides[get_reading_session] = reading_session_override(session)
    # raise_app_exceptions=False: let the 500 handler's response reach the test.
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    clients: list[AsyncClient] = []

    async def _make(*, csrf: bool = False, base_url: str = "http://test") -> AsyncClient:
        headers = {"X-Requested-With": "herd"} if csrf else {}
        client = AsyncClient(transport=transport, base_url=base_url, headers=headers)
        clients.append(client)
        return client

    yield _make
    for client in clients:
        await client.aclose()


@pytest.fixture
async def client(make_client: MakeClient) -> AsyncClient:
    """An anonymous client without the CSRF header."""
    return await make_client()


@pytest.fixture
async def internal_client(engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    """The internal app (probes, metrics), reading the test database."""
    app = create_internal_app()
    app.dependency_overrides[get_engine] = lambda: engine
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://internal") as client:
        yield client
