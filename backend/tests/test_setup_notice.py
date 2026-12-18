"""The setup code in the start's output (plan Einrichtungsassistent, decision 5;
invariant E1; review focus 5): while the wizard is open, each start of an API process
prints two lines on stdout, the address and the code, the same on every start; never
through the logging, and nothing once someone exists or the wizard cannot open."""

import io
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app import launch
from app.core.config import Settings
from app.modules.setup import notice
from app.modules.setup.state import Standing
from tests.factories import MakeUser
from tests.factories_setup import Fresh, settings_with

URL = "https://herd.example.org"


def _factory(session: AsyncSession) -> Callable[[], object]:
    @asynccontextmanager
    async def opened() -> AsyncIterator[AsyncSession]:
        yield session

    return opened


async def _announced(fresh: Fresh, standing: Standing, settings: Settings) -> list[str]:
    out = io.StringIO()
    await notice.announce(standing, settings, _factory(fresh.session), out=out)
    return out.getvalue().splitlines()


async def test_every_start_prints_the_same_code_while_open(fresh: Fresh) -> None:
    settings = settings_with(public_url=URL)
    first = await _announced(fresh, Standing.OPEN, settings)
    second = await _announced(fresh, Standing.OPEN, settings)
    assert first == second and len(first) == 2
    assert first[0] == f"setup: Einrichtung offen / setup is open: {URL}/setup"
    assert first[1] == f"setup: Einrichtungscode / setup code: {fresh.code}"


async def test_without_a_public_url_the_path_is_named_in_words(fresh: Fresh) -> None:
    """Review SB-6: a bare `/setup` says little; the code's line stays as it is."""
    lines = await _announced(fresh, Standing.OPEN, settings_with())
    assert lines == [
        "setup: Einrichtung offen unter /setup der Adresse dieser Installation"
        " / setup is open at /setup of this installation's address",
        f"setup: Einrichtungscode / setup code: {fresh.code}",
    ]


async def test_a_start_with_people_prints_nothing(fresh: Fresh, make_user: MakeUser) -> None:
    await make_user(email="eine@example.com")
    assert await _announced(fresh, Standing.CLOSED, settings_with()) == []
    # a node that bootstrapped open while another finished meanwhile says nothing either
    assert await _announced(fresh, Standing.OPEN, settings_with()) == []


async def test_unavailable_prints_nothing(fresh: Fresh) -> None:
    assert await _announced(fresh, Standing.UNAVAILABLE, settings_with()) == []


async def test_the_code_never_reaches_the_logging(
    fresh: Fresh, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.DEBUG)
    await notice.announce(Standing.OPEN, settings_with(), _factory(fresh.session))
    printed = capsys.readouterr().out
    assert fresh.code in printed  # the default is stdout
    assert fresh.code not in caplog.text
    assert not [r for r in caplog.records if fresh.code in r.getMessage()]


async def test_serving_announces_after_the_bootstrap(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[object] = []

    async def fake_bootstrap(settings: Settings) -> Standing:
        seen.append("bootstrap")
        return Standing.OPEN

    async def fake_announce(standing: Standing, settings: Settings, factory: object) -> None:
        seen.append(("announce", standing))

    async def fake_run_servers(servers: object) -> int:
        seen.append("serve")
        return 0

    monkeypatch.setattr(launch, "bootstrap", fake_bootstrap)
    monkeypatch.setattr(launch, "announce", fake_announce)
    monkeypatch.setattr(launch, "run_servers", fake_run_servers)
    await launch.serve(Settings(role="api"))
    assert seen == ["bootstrap", ("announce", Standing.OPEN), "serve"]
