"""`search_past_runs` (spec 8.5, plan M6 task 4): text in this agent's earlier runs
for the person who asks now, never another person's, never the run itself.

It shows only what the current run may read now, by the redaction rule of the run
view (`runs.may_read_all`), applied in the statement and again for each hit (which
also notes an admin's read by admin right):
- a tool result while every space it came from is readable now and its policy lets
  the run's connection receive it (a result that noted no space: never);
- the model's own words (its text, a final result) while every space its run read is,
  as they may repeat any of it;
- what a hit read counts for the run's checks like a fresh read: its spaces and its
  pages and tickets where they are now (a page locked or trashed since: no hit), the
  drafts it read (only for a run that sees drafts in their spaces now), and the
  spaces of the person's own rows it read, for the policy (`Reads.own_spaces`);
  every hit, the model's words and a tool result alike, is judged by its whole run
  for the policy (its `spaces` and `own_spaces`, take-up included, `take_up.py`) and
  for the pages and tickets asked where they are now (an event notes only what was
  new to its run, re-checks RC3-18-1 and RC3-18-2); a hit whose policy refuses the
  run's connection is left out, counted in the result's `left_out` (RC2-18-3), and a
  hit found joins its run's spaces to `Reads.own_spaces`;
- a list of pages or boards (`listed.py`) only while none it named is locked for AI or
  gone since: its event notes spaces alone, and the hit would name it still.
The result is the asker's alone in the run view (`runs.ASKER_ONLY`) once a hit holds
the model's words, comes from a run that carried the personal mark (module review M8
3, H1), or from a run that noted no space (or from such a result):
the model's words are the conversation's content, which the run view shows nobody
else, whatever spaces the other hits came from (review M6 finding 10).
Outside a DM of the person alone with the agent, only runs of the same conversation:
another conversation's audience is not this one's (plan M6 decision 5). A run whose
conversation the person no longer sees is left out too. Anything of a run that
carried the personal mark (its journal notes `read.personal`, from a connector's
result, a tool or its history: `personal_mark.py`), its words and its results alike,
is found only alone with the agent, and marks the run that finds it, journaled with
this call's result (module review M8 1 and 2: a later run in the same channel found
it before and could post it there; a run that found it kept the mark only in memory).
Anything of a run under the outside mark marks the run that finds it
(`outside_mark.py`, plan M11 decision 20), shown "(from outside)". In a DM started
afresh ("Neu beginnen", `fresh_start.py`), nothing of a run created before the cut,
whatever its conversation (module review M8 4, K3).
"""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.core.access import visible_space_ids
from app.core.errors import NotFound
from app.modules.agents import told
from app.modules.agents.actor import Reads
from app.modules.agents.listed import LISTS, listed
from app.modules.agents.outside_mark import OUTSIDE_LINE
from app.modules.agents.past_runs_repository import (
    PastHit,
    PastRunRepository,
    RunReads,
    event_reads,
)
from app.modules.agents.personal_mark import PERSONAL_LINE
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.run_models import EventKind
from app.modules.agents.runs import ASKER_ONLY, may_read_all, may_read_drafts
from app.modules.agents.scope import PlaceKind, place_of
from app.modules.agents.toolbox.base import NOT_FOUND, ToolContext
from app.modules.ai.policy import ANY, connection_allowed, strictest
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.messaging.conversation_service import ConversationService
from app.modules.spaces.models import Space
from app.runtime.loop import ToolResult

HITS = 5
CANDIDATES = 50
AROUND = 200  # characters of a hit's text on each side of the match

SHOW_LISTS = (*LISTS, "search_past_runs")  # what they show is judged by its lines


class SearchPastRunsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


async def search_past_runs(ctx: ToolContext, args: SearchPastRunsArgs) -> ToolResult:
    run = ctx.run
    place = await place_of(ctx.session, run.org_id, run.conversation_id, run.user_id)
    if place is None:
        return ToolResult("past_runs", NOT_FOUND)
    readable = visible_space_ids(ctx.actor).where(
        Space.id.in_(ai_space_ids(run.org_id, ctx.location))
    )
    repo = PastRunRepository(ctx.session, run.org_id)
    hits = await repo.search(
        agent_id=run.agent_id,
        user_id=run.user_id,
        exclude=run.id,
        text=args.query,
        readable=readable,
        conversation_id=None if place.kind == PlaceKind.ALONE else run.conversation_id,
        after=await ReadRepository(ctx.session, run.org_id).fresh_start(run.conversation_id),
        limit=CANDIDATES,
    )
    of_runs = await repo.reads(h.run_id for h in hits)
    checker = _Checker(ctx, await repo.lists((h.run_id for h in hits if _words(h)), SHOW_LISTS))
    lines: list[str] = []
    spaces: set[uuid.UUID] = set()
    private = False
    for hit in hits:
        whole = of_runs[hit.run_id]  # its run's journal, take-up included
        noted = whole if _words(hit) else event_reads(hit.content)
        personal = whole.personal  # anything of a marked run
        if personal and place.kind != PlaceKind.ALONE:
            continue  # what the person read with her own connector: hers alone
        now = await checker.readable(hit, noted, whole)
        if now is None:
            continue
        ctx.reads.personal |= personal  # the host journals it with this result
        ctx.reads.outside |= whole.outside  # a stranger's words carry on (outside_mark.py)
        spaces |= now
        private |= (
            personal
            or _words(hit)
            or not now
            or bool((hit.content.get("attrs") or {}).get(ASKER_ONLY))
        )
        ctx.reads.spaces |= now
        ctx.reads.pages |= noted.pages
        ctx.reads.tickets |= noted.tickets
        ctx.reads.drafts |= noted.drafts
        ctx.reads.drive_links |= whole.drive_links  # a lock since blocks it here too (G2-1)
        ctx.reads.drive_files |= whole.drive_files
        ctx.reads.attachments |= whole.attachments  # a lock since blocks it here too
        ctx.reads.boards |= whole.boards
        ctx.reads.own_spaces |= whole.spaces | whole.own_spaces  # its run's, the policy
        ctx.reads.told |= whole.told  # the chats' questions behind it (told.py)
        mark = (PERSONAL_LINE if personal else "") + (OUTSIDE_LINE if whole.outside else "")
        lines.append(mark + _line(hit, args.query))
        if len(lines) == HITS:
            break
    attrs = {ASKER_ONLY: "true"} if private else {}
    if checker.left_out:
        attrs["left_out"] = str(checker.left_out)
    return ToolResult("past_runs", "\n".join(lines) or NOT_FOUND, attrs, frozenset(spaces))


class _Checker:
    def __init__(self, ctx: ToolContext, lists: dict[uuid.UUID, str]) -> None:
        self.ctx = ctx
        self.lists = lists  # what the lists of a run showed it: its words may repeat it
        self.conversations: dict[uuid.UUID, bool] = {}
        self.left_out = 0  # hits the policy refused: a count only, journaled

    async def readable(
        self, hit: PastHit, noted: RunReads, whole: RunReads
    ) -> set[uuid.UUID] | None:
        """The spaces the hit counts as read from now, if the run may read it: sight by
        what the hit noted; the pages, tickets and policy by its whole run (an event
        notes only what was new to its run, re-check RC3-18-1 and RC3-18-2)."""
        ctx = self.ctx
        if not await self._sees(hit.conversation_id):
            return None
        repo = ReadRepository(ctx.session, ctx.run.org_id)
        if _words(hit):
            named = listed(self.lists.get(hit.run_id, ""))
        elif hit.content.get("name") in SHOW_LISTS:
            named = listed(str(hit.content.get("text") or ""))
        else:
            named = RunReads()
        now = await repo.now(
            Reads(
                pages=whole.pages | named.pages,
                tickets=set(whole.tickets),
                drive_links=set(whole.drive_links),
                drive_files=set(whole.drive_files),
                attachments=set(whole.attachments),
                boards=whole.boards | named.boards,
            )
        )
        if now.blocked or not await may_read_drafts(ctx.session, ctx.actor, noted.drafts):
            return None
        if await told.refused(ctx.session, ctx.run.org_id, whole.told, ctx.location):
            self.left_out += 1
            return None
        spaces = noted.spaces | now.spaces
        if not _words(hit) and not noted.spaces:  # a result that noted no space: never
            return None
        governed = spaces | whole.spaces | whole.own_spaces  # the policy: its whole run
        if governed and not connection_allowed(
            ctx.location, strictest([ANY, *await repo.policies(governed)])
        ):
            self.left_out += 1  # its policy refuses this connection (RC2-18-3)
            return None
        if not spaces:
            return spaces
        return spaces if await may_read_all(ctx.session, ctx.actor, spaces) else None

    async def _sees(self, conversation_id: uuid.UUID) -> bool:
        if conversation_id not in self.conversations:
            try:
                await ConversationService(self.ctx.session).get(self.ctx.actor, conversation_id)
                self.conversations[conversation_id] = True
            except NotFound:
                self.conversations[conversation_id] = False
        return self.conversations[conversation_id]


def _words(hit: PastHit) -> bool:
    """The model's own words: its text, or a final result."""
    return hit.kind == EventKind.MODEL_CALL or hit.content.get("final") is True


def _line(hit: PastHit, query: str) -> str:
    text = str(hit.content.get("text") or "")
    at = text.lower().find(query.lower())
    start, end = max(0, at - AROUND), at + len(query) + AROUND
    snippet = ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")
    what = "the agent's words" if _words(hit) else f"tool {hit.content.get('name')}"
    return f"- run {hit.run_id} at {hit.at:%Y-%m-%d %H:%M} ({what}):\n  {snippet}"
