"""Every tool of the catalog is decided for `get_agent_run` (`mcp_tools/run_answer.py`):
an answer may leave only when the journal says all its run's tools brought."""

from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.mcp_tools.run_answer import JUDGED, KEPT_IN


def test_every_tool_is_decided() -> None:
    assert not JUDGED & KEPT_IN
    assert set(CATALOG) == JUDGED | KEPT_IN


def test_a_tool_that_asks_a_provider_is_kept_in() -> None:
    assert {name for name, spec in CATALOG.items() if spec.outside is not None} <= KEPT_IN
