# Whiteboards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Boards with notes, text, frames and connections in every space, edited together, readable for AI members, on by default.

**Architecture:** Module `backend/app/modules/boards` keeps boards and their items as rows; one atomic change route and one delta list, ordered by a revision raised under the board's row lock; the outbox tells members' browsers to fetch what is new. Agents get three catalog tools. The frontend `features/boards` draws with React Flow and keeps a small store of its own.

**Tech Stack:** FastAPI, SQLAlchemy 2, PostgreSQL; React 19, TanStack Query, `@xyflow/react` 13 (MIT).

**Spec:** docs/superpowers/specs/2026-12-30-whiteboard-design.md

**Execution:** by one session (Jan's standing order: no approval per milestone), a fresh reviewer after tasks 1–3, after 4–5 and at the end.

## Global Constraints

- CLAUDE.md's hard rules: org scope, router → service → repository, files ≤ 300 lines, lists paged (≤ 100), `version` and 409, i18n de and en, no content in logs, outbox, NOTIFY or audit.
- Limits: 100 boards a space; 1,000 elements and 2,000 connections a board; 200 operations a change; text ≤ 2,000, a frame's and a connection's ≤ 200, title ≤ 200; coordinates within ±1,000,000, sizes 20–20,000.
- Colours `yellow`, `green`, `blue`, `pink`, `orange`, `grey`.
- The switch is on where no row says otherwise.
- Migration `e8c4a2f6d1b3`, `down_revision` main's head; re-chained behind PR 36's and the wiki care's before the merge.

## Review Focus

- Two people drag the same note at once: both see one position in the end, no error message. (Task 5)
- Somebody deletes a note while another types in it: what was typed is offered, not lost. (Task 5)
- A connection dropped on a note deleted a moment ago: 422/409 with a message, the board stays usable. (Tasks 2, 5)
- A lost answer: the same `create` sent again must not double the note or strand the client. (Tasks 2, 5)
- A board of 1,000 notes opens and stays usable; the first load is ten pages. (Task 6)

---

### Task 1: Boards, rights, switch

**Files:** Create `app/modules/boards/{__init__,models,repository,service,schemas,router,switch,switch_repository,switch_router,live,handlers}.py`, the migration; modify `core/permissions.py`, `core/access.py`, `core/retention.py`, `web/api_routes.py`, `worker/handlers.py`, `messaging/{live_events,live_decode,live_repository}.py`, `tests/route_table.py`; tests `tests/factories_boards.py`, `tests/test_boards.py`, `tests/test_board_switch.py`.

**Interfaces — Produces:** `Action.BOARD_READ|BOARD_EDIT|BOARD_MODERATE|BOARD_MANAGE|BOARD_USE`; `BoardService(session)` with `list_for(actor, space_id, params)`, `create(actor, space_id, NewBoard)`, `get(actor, id)`, `reach(actor, id, action, *, lock=False) -> Board`, `update(actor, id, BoardChange)`, `delete`, `restore`; `switch.is_on(session, org_id) -> bool`; `live.CHANGED = "board.changed"`, `live.announce(session, actor, board)`.

- [ ] Tests first: a viewer lists and reads, may not create (403); an editor creates, renames at `version` (409 on a stale one); an outsider, an unknown id and a deleted board answer the same 404; the 101st board is 409 `board.limit`; the lock needs `board.moderate`; deleting one's own board needs `board.edit`, another's `board.moderate`; restore; an admin outside the space is audited; the switch is on without a row, off answers 404 `board.not_found` everywhere and takes `board.use` from `/auth/me`; live event only to members. Then the code; ruff, mypy, commit.

### Task 2: Items

**Files:** Create `app/modules/boards/{item_models,item_repository,items,changes,item_schemas,item_router}.py`; tests `tests/test_board_items.py`, `tests/test_board_races.py` (`real_db`).

**Interfaces — Produces:** `ItemService(session)`: `since(actor, board_id, since, params) -> ItemPage`, `change(actor, board_id, Changes, *, by=None, suggested=False) -> Changed(items, revision)`; `Changes(create, update, delete, restore)`.

- [ ] Tests first: every kind created and read back; delta after a revision holds changed and deleted ones and no other; two concurrent changes give two revisions and a reader between them misses nothing; a stale version is 409 with the ids and changes nothing of the batch; the same create again is 409 `board.item_exists` with the id; a connection to a missing, deleted or foreign item or to itself is 422; deleting a note takes its connections, restoring brings back what went with it; limits; a hostile cursor is 422; accepting a suggestion (`suggested: false`) needs `board.edit`. Then the code, commit.

### Task 3: AI

**Files:** Create `app/modules/boards/{ai_reading,arrange,suggesting}.py`, `app/modules/agents/toolbox/board_tools.py`; modify the catalog files, `assistant/areas.py`, `mcp_tools/{exposed,run_answer}.py`, `agents/{actor,whereabouts,step_records,journal,past_runs_repository}.py`, `toolbox/past_runs.py`; tests `tests/test_board_arrange.py`, `tests/test_agent_board_tools.py`, `tests/test_private_path_boards.py`.

**Interfaces — Produces:** `arrange.as_text(title, items) -> str` (pure); `suggesting.place(items, count, frame) -> list[Box]` (pure); tools `list_boards(space_id?, after?)`, `read_board(board_id, part)`, `suggest_board_notes(board_id, notes, frame_id?)`; `Reads.boards`.

- [ ] Tests first: order by frames; a note in no frame; connections in words; suggestions named; a locked board, a space closed to AI and a deleted board answer `NOT_FOUND`; a board locked after it was read ends the run `policy_blocked`; suggestions carry agent and run, never touch what is there, do not overlap; a run that read a private space may not suggest in an open one; `/mcp` offers the two reading tools; no text in logs, outbox, audit. Then the code, commit. **Review of tasks 1–3 by a fresh reviewer, fixes.**

### Task 4: List, switch and frame of the interface

**Files:** `frontend/src/features/boards/{keys,queries,BoardList,BoardDialog,BoardMenu,abilities}.ts(x)`, `features/admin/boards/`, routes, `SpaceTabs`, locales `boards.json`, `lib/live.ts`; tests beside them.

- [ ] Tests first: tab only with `board.use`; a reader sees no „Neues Whiteboard“; a 409 keeps what was typed; the switch asks before switching off. Then the code, commit.

### Task 5: The board

**Files:** `features/boards/canvas/{store,sync,BoardCanvas,nodes/*,edges,Toolbar,ItemMenu,ConflictDialog,ConnectDialog,useKeyboard}.ts(x)`.

**Interfaces:** `store.ts` pure: `merge(state, page)`, `apply(state, change)`, `pending`; `sync.ts`: `BoardSync(api)` sends one batch at a time, re-applies geometry and colour after 409, hands text conflicts to the person, treats `item_exists` for its own id as done.

- [ ] Tests first for `store` and `sync` (the first four lines of Review Focus), then components: double click, keyboard, reader, suggestion accepted and dismissed, undo. Then the code, commit. **Review of tasks 4–5, fixes.**

### Task 6: Proof, documents, pull request

- [ ] e2e `e2e/tests/boards.spec.mjs`: two people, one board; a reader; an agent's suggestion accepted; 1,000 notes open within the test's time; added to `narrow` and `wide`.
- [ ] Demo board, `docs/WHITEBOARDS.md` and `docs/de/WHITEBOARDS.md` with every place a new document needs, USAGE, FEATURES, RELEASE-NEXT, STECKBRIEF, CLAUDE.md, NOTICE if needed; licence check; all commands of CLAUDE.md; final review, fixes; draft PR.
