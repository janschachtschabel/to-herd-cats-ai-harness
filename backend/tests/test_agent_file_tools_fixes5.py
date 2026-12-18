"""Fixes of review M5 task 5 in the agents' file tools: every part `split` can make of
200,000 characters can be asked for (RA5-3, `read_attachment` and `read_drive_file`);
a part with its header stays within the loop's cut whatever the names hold (RA5-4);
`search` quotes and cuts names and stops within the cut, saying how many hits were
left out (RA5-5)."""

import uuid
from typing import Any

from sqlalchemy import update

from app.modules.agents.toolbox import drive_read_tool, file_tools, reading
from app.modules.agents.toolbox.skill_tools import most_parts, split
from app.modules.wiki.models import Attachment, Page
from app.runtime.untrusted import MAX_TOOL_CHARS
from tests.factories_conversion import converted, uploaded
from tests.factories_tools import tool_context
from tests.factories_writing import Work

ODD = "\u00ad\u200d\u2028"  # repr writes each as 6 characters


def test_every_part_split_can_make_is_in_range() -> None:
    assert file_tools.MAX_PARTS == drive_read_tool.MAX_PARTS == most_parts(200_000) == 34
    for width in (*range(1, 60), 899, 900, 999, 1000, 1001, 5999, 6000, 6001, 6999, 7000):
        text = ("w" * (width - 1) + "\n") * (200_000 // width + 1)
        assert len(split(text[:200_000])) <= file_tools.MAX_PARTS, width
    assert most_parts(1) == 1 and most_parts(7_000) == 2


async def _file(work: Work, text: str) -> dict[str, Any]:
    pid = await work.page("Inventar")
    body = await uploaded(work.admin, {"id": pid}, "liste.txt", b"x\n")
    await converted(work.bench.session, body["id"], text)
    return body


async def test_the_last_part_of_a_long_file_can_be_read(work: Work) -> None:
    text = ("w" * 899 + "\n") * 223  # 200,700 characters, 32 parts of 200,000
    attachment = await _file(work, text)
    ctx = await tool_context(work.bench)
    args = file_tools.ReadAttachmentArgs(attachment_id=attachment["id"], part=32)
    last = await file_tools.read_attachment(ctx, args)
    assert "part 32 of 32" in last.text and "longer than what can be read" in last.text


async def test_a_part_with_its_header_fits_the_cut_whatever_the_names(work: Work) -> None:
    attachment = await _file(work, "z" * 20_000)  # parts of exactly 7,000
    session = work.bench.session
    aid = uuid.UUID(attachment["id"])
    await session.execute(update(Attachment).where(Attachment.id == aid).values(filename=ODD * 85))
    pid = uuid.UUID(attachment["page_id"])
    await session.execute(update(Page).where(Page.id == pid).values(title=ODD * 66))
    ctx = await tool_context(work.bench)
    for part in (1, 2, 3):
        args = file_tools.ReadAttachmentArgs(attachment_id=aid, part=part)
        found = await file_tools.read_attachment(ctx, args)
        assert f"part {part} of 3" in found.text
        assert len(found.text) <= MAX_TOOL_CHARS, part


async def test_search_cuts_names_and_says_how_many_hits_it_left_out(work: Work) -> None:
    word = "Gürteltierkiste"
    session = work.bench.session
    for n in range(8):
        filler = " ".join(f"{'x' * 40}{i}" for i in range(60))
        attachment = await _file(work, f"In der {word} {filler}")
        aid = uuid.UUID(attachment["id"])
        await session.execute(
            update(Attachment).where(Attachment.id == aid).values(filename=ODD * 85)
        )
    ctx = await tool_context(work.bench)
    found = await reading.search(ctx, reading.SearchArgs(query=word))
    assert len(found.text) <= MAX_TOOL_CHARS
    lines = [line for line in found.text.split("\n") if line.startswith("- file id=")]
    assert 0 < len(lines) < 8
    assert f"[{8 - len(lines)} more hits not shown" in found.text
    assert len(ctx.reads.attachments) == len(lines)  # only what was shown is noted
