"""Plan M5 rest, task 5 (U2, U3): a converted file AI may not read never reaches the
model, neither through `search` (no hit, no name, no title) nor through
`read_attachment`: a space whose policy is `none`, a `restricted` space without the
run's data location, a file locked for AI and a file on a page locked for AI. The whole
model log is searched for the file's words, its name and its page's title."""

from typing import Any

import pytest

from app.modules.agents.run_models import StopReason
from app.modules.ai.models import AiPolicy
from tests.factories_conversion import converted, uploaded
from tests.factories_tools import call
from tests.factories_wiki import new_page, publish
from tests.factories_writing import Work

WORD = "Quastenflosser"
SECRET = "Tiefseegeheimnis"
NAME = "Laichplatz.txt"
TITLE = "Hinterlegt"


async def _file(work: Work) -> dict[str, Any]:
    page = await publish(work.admin, await new_page(work.admin, work.space.id, TITLE))
    body = await uploaded(work.admin, page, NAME, b"x\n")
    await converted(work.bench.session, body["id"], f"{WORD} {SECRET}")
    return body


async def _shut(work: Work, how: str, attachment: dict[str, Any]) -> None:
    if how == "none":
        work.space.ai_policy = AiPolicy.NONE
    elif how == "restricted":
        work.space.ai_policy = AiPolicy.RESTRICTED
        work.space.allowed_locations = ["local"]  # the bench's connection is elsewhere
    elif how == "file_locked":
        r = await work.admin.put(
            f"/api/attachments/{attachment['id']}/ai-lock", json={"no_ai": True, "version": 1}
        )
        assert r.status_code == 200, r.text
    else:
        page = (await work.admin.get(f"/api/pages/{attachment['page_id']}")).json()
        r = await work.admin.put(
            f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": page["version"]}
        )
        assert r.status_code == 200, r.text
    await work.bench.session.flush()


async def _run(work: Work, attachment: dict[str, Any]) -> StopReason | None:
    stub = work.bench.stub.state
    stub.replies.extend(
        [
            call("search", query=WORD),
            call("read_attachment", attachment_id=attachment["id"]),
            {"content": "Fertig."},
        ]
    )
    await work.bench.say("Such den Fisch")
    return await work.bench.run_next()


async def test_an_open_file_reaches_the_model(work: Work) -> None:
    """The control: the same file, open to AI, is found and read."""
    attachment = await _file(work)
    assert await _run(work, attachment) == StopReason.COMPLETED
    sent = work.bench.stub.state.texts()
    assert SECRET in sent and NAME in sent and attachment["id"] in sent


@pytest.mark.parametrize("how", ["none", "restricted", "file_locked", "page_locked"])
async def test_a_file_ai_may_not_read_never_reaches_the_model(work: Work, how: str) -> None:
    attachment = await _file(work)
    await _shut(work, how, attachment)
    stop = await _run(work, attachment)
    # `restricted`: the page's space may be read, but not by this connection; the run
    # stops before the model is asked again (as for `read_page`).
    assert stop in (StopReason.COMPLETED, StopReason.POLICY_BLOCKED)
    sent = work.bench.stub.state.texts()
    for word in (SECRET, NAME, TITLE):
        assert word not in sent, (how, word)
