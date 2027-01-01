# Tickets: use and operation

**English** · [Deutsch](de/TICKETS.md)

Tickets have existed since milestone 4, sprints, the backlog, "My board" and the daily
view since M4b. This page describes kinds and hierarchy, the status workflow per space,
who may do what, assignment, a ticket's discussion with its system messages, cards in
channels, page links, tags, the board, sprints and the new boards, search, limits and
operation (worker, events, capacity). The rules themselves are in the specification
(sections 5.3, 6.2, 10, 11) and in the plans M4
(`docs/superpowers/plans/2026-11-13-m4-tickets.md` (German)) and M4b
(`docs/superpowers/plans/2026-11-13-m4b-boards-sprints.md` (German)), each under
"Entscheidungen".

![The board of the space "Team North": tickets in the columns New, In progress, Blocked and In review](images/tour/en/15-board.webp)

![The board's daily view, grouped by person, with what changed status since the last working day highlighted](images/tour/en/16-daily-view.webp)

![The sprints of a space: the active one, a planned one and a closed one with its tally](images/tour/en/17-sprints.webp)

## Use

### Where tickets are

- **Sidebar, "Work" → "Tickets"** with a counter: how many unfinished tickets are
  assigned to you (statuses of the categories open, in progress, in review; above 99
  it shows "99+"). Below it **"My board"** (`/my-board`, see below).
- **List `/tickets`:** first "My tickets" (assigned to me, not done), beside it "All
  tickets" of all spaces you may see. Filters: status (not done or all), space, kind,
  priority, tag (once a space is chosen), text (title and description); sorting by last
  change, due date, priority or number. The filters are in the address, so a link shows
  the same selection.
- **A ticket `/tickets/<number>`:** title and description (Markdown), below them
  the child tickets with progress and the discussion, on the right the fields
  (status, assigned to, priority, kind, due date, sprint, parent ticket, tags, linked
  pages). On a phone the discussion comes after the fields.
- **Per space**, beside "Wiki", the tab **"Tickets"** with **"Board"** (the space's statuses as columns;
  with "Group by person" the daily view), **"Epics"** (each epic with a progress bar,
  expandable with its children), **"Sprints"** and **"Backlog"**. They appear only for
  those who may read the space's tickets.
- **"New ticket"** in the list (then opens the ticket), on the board (the board stays
  open) and in the epic overview ("New epic"). A new ticket is in the first status of
  the category `open`. A title is enough; the assigned person, sprint, parent
  ticket and everything else can be set right away or later (in the API also `sprint_id`).
  In the list the dialog starts in the filtered space, else in the one where you last
  created a ticket (only the browser remembers that).
- **"Copy link"** beside the title copies the ticket's address.

Every ticket has a key made of the fixed prefix `HC` and its number (`HC-42`). Numbers
run per organisation, not per space; addresses use only the number (`/tickets/42`).

### Kinds and hierarchy

| Kind | Interface | may be a child of |
|---|---|---|
| `epic` | Epic | nothing (always at the top) |
| `story` | Story | an epic |
| `task` | Task | an epic or a story |
| `bug` | Bug | an epic or a story |

So the depth is at most three (epic → story → task) and a cycle is impossible. Parent
and child ticket are always in the same space. A kind can only be changed if it fits
the parent and child tickets (otherwise "This kind does not fit …", 422
`ticket.kind_invalid`). The database holds these rules too (trigger
`work_item_hierarchy`, review M4 P7), whoever writes: no ticket below itself, the parent
in the same space and of a kind that may stand above, and no change of kind or space
after which the children no longer fit. An epic shows how many of its direct children
are in each category.

### Statuses per space

Every space has its own workflow: an ordered list of statuses with a name and a
**category**. New spaces get five default statuses:

| Status | Category | counts as |
|---|---|---|
| Neu | `open` | open |
| In Arbeit | `active` | in progress |
| Zur Prüfung | `review` | in review |
| Erledigt | `done` | done |
| Verworfen | `cancelled` | cancelled |

- What the system does with a status ("My tickets", counters, progress, the filter
  "not done") depends **only on the category**, never on the name. Renaming has no
  consequences.
- Managed in the space under **Settings → Ticket statuses** (space managers,
  `space.manage`): create, rename, change the category, move up and down, delete. The
  order is that of the board columns.
- At most 20 statuses per space; name 1 to 40 characters, unique per space regardless
  of upper and lower case.
- There is always at least one status of the category `open` and one of the category
  `done`; the API refuses what would violate this (`ticket_status.category_required`).
  Only the service holds this rule, not the database (it applies to the set of a
  space's statuses, not to one row; review M4 P7): whoever writes into the database
  past the API can delete the last `done` status as long as no ticket uses it. Until a
  manager creates one again, no ticket can then be set to done.
- A status with tickets is only deleted with a replacement: its tickets move to the
  chosen status, each with a system message in its discussion.
- The default names are German (organisations have no language yet) and are ordinary
  data after that. Every status change is free: there are no allowed or forbidden
  transitions.

### Who may do what

Rights in the space (roles from specification 5.3; the interface offers only what your
own role in the space allows):

| What | Right | from role |
|---|---|---|
| see tickets, their discussion, statuses, board and epics | `ticket.read` | Reader |
| write, reply and react in the discussion | `channel.post` | Reader |
| create tickets | `ticket.create` | Author |
| change title, description, status, priority, kind, due date, parent ticket, tags, page links | `ticket.edit` | Author |
| take an unassigned ticket, let go of your own assignment | `ticket.edit` | Author |
| assign to someone else, remove or change someone else's assignment | `ticket.assign` | Moderator |
| see sprints, the backlog and the daily view | `ticket.read` | Reader |
| put a ticket into a sprint or the backlog | `ticket.edit` | Author |
| create, change, start, close sprints | `ticket.assign` | Moderator |
| manage the space's statuses | `space.manage` | Manager |

For someone who may not see a ticket, it does not exist: the API answers the number,
the discussion, the linked pages and every change with 404 `ticket.not_found`, exactly
as for a number that was never given out (the same answer, the same response time
class; measured in `docs/demo/m4.md` (German)). Lists, board, epics, counters, search,
the activity view and live events do not name it. Whoever is removed from a space loses
its tickets at once, along with notifications and live events about them; an existing
assignment to that person stays as a name but gives them no access. A ticket cannot be
deleted: you set it to a status of the category `cancelled` ("Verworfen"). It cannot
be moved between spaces.

### Assignment

- Tickets are assigned to people who may read the space's tickets and (since M6) to
  agents (`assignee: {"type": "agent", "id": …}`): only by someone who has `ai.use`
  themselves, only active agents (no draft) that are members of the space with at
  least the role `editor`, personal agents only by their owner. The API answers
  everything else the same with 422 `ticket.assignee_invalid`, whether the person or
  agent exists or not. An agent can also be the reporter (`reporter.type = "agent"`,
  through its tool `create_ticket`); timeline and events then name it with the run
  (`run_id`).
- Assigning to an agent starts its run on the ticket (place: the ticket thread, asker:
  whoever assigned it; its answer is a comment there; one run per ticket). If it cannot
  start, the ticket stays assigned and the thread names the reason (`run.refused`); the
  agent's responsible person learns of it in their activity view. Details and hand-overs
  between agents:
  [`AI-AGENTS.md`](AI-AGENTS.md#triggers-mention-ticket-assignment-handover). Such a
  run writes nothing into channels and direct messages either.
- An **external agent** (since M8) gets no run: the ticket **waits for pick-up**
  (`awaiting_pickup: true` in list and view, as long as its status is open), without a
  notice in the thread. The agent takes it over through `/mcp` (`claim_ticket`:
  assigned and moved into the first "in progress" status, with `version`; a tool error
  `ticket.taken` if it already belongs to someone else) and brings it at most to "In
  review" ([`MCP.md`](MCP.md#ticket-pick-up)).
- **"Take"** assigns an unassigned ticket to yourself, **"Let go"** removes your own
  assignment (both with `ticket.edit`). **"Assign to someone"** (with
  `ticket.assign`) opens a person picker with exactly the people who may read the
  space (`GET /api/directory?space_id=…`).
- Whoever is assigned a ticket by someone else finds it in the **activity view**
  ("anna assigned HC-42 to you", reason `assignment`); whoever takes it themselves does
  not. Assigning and removing are recorded in the audit (`ticket.assigned`).

### Discussion and system messages

Every ticket has exactly one discussion, created with the ticket. Whoever sees the
ticket sees it; whoever may write in the space may write in it. Comments are ordinary
messages (Markdown, threads, mentions, reactions, editing, deleting; see
[`docs/MESSAGING.md`](MESSAGING.md)).

In grey it shows what happened to the ticket; the worker writes these system messages,
**one per changed property**: created, status, assigned or unassigned, priority, kind,
parent ticket, due date, sprint ("moved the ticket from Sprint 46 to Sprint 47", also
when a sprint is closed), title, description, page linked or unlinked. The API resolves
status, person, ticket, sprint and page names when reading (a deleted status is called
"a deleted status"; a page the reading person may not see appears without title and
without id). Title and description are only named ("changed the title"), never
reproduced. Tags change no system message. Nobody replies to a system message (422
`message.bad_parent`).

**"Hide system messages"** above the discussion hides the grey lines; the comments
stay (`GET /api/conversations/{id}/messages?include_system=false`).

**From mails (M11):** the system itself can report a ticket (the mail intake; reporter
"E-mail intake", in outputs `reporter.type` `system`), and a mail can stand in the
discussion as a message of the kind `mail`: marked in grey "Mail", the text as a quote
in a code block, without mentions or ticket cards. It notifies assignees and reporters
like a comment; whoever moderates can delete it, nobody can edit it. More in
[`docs/MAIL.md`](MAIL.md).

Notifications from the discussion: mentions and replies as everywhere; in addition the
assigned and the reporting person get every new comment by others in their activity
view (reason `ticket_comment`), not in addition to a mention or reply and never for
their own comments. System messages notify nobody, except the assignment.

### Channels stay free of ticket messages

No ticket writes anything into a channel or a direct message, neither when created nor
when changed (acceptance M4, carried out in `docs/demo/m4.md` (German) and in the
browser test `e2e/tests/tickets-quiet.spec.mjs`). Whoever wants to show a ticket in a
channel names it:

- If a message holds a key (`HC-42`) or a link to a ticket (`/tickets/42`, also with an
  address in front), the browser shows a **card** below it with key, title, status,
  assigned person and, when it is not "Normal", the priority. At most three cards per message; text in code
  (`` `HC-42` `` or a code block) does not count.
- Every browser loads the card itself through the ticket API and keeps it up to date
  through the live events. Whoever may not see the ticket gets 404 and sees only the
  text. The server writes nothing into the channel for this; there is no message kind of
  its own.

### Linking pages

- On the ticket, under "Linked pages" (+), you search for a page by title or content and
  link it; at the bottom of a wiki page there is "Linked tickets" with "Link a ticket"
  (search by key or title). Both directions use the same link, and both can remove it
  again.
- Linking and unlinking need `ticket.edit` on the ticket and sight of the page. Pages
  of other spaces are allowed.
- Only those who may see **both ends** see a link; filtering happens in the database
  query. A page in the trash keeps its links but does not show them; once restored they
  are back, once deleted for good they are gone.
- At most 50 pages per ticket (422 `ticket.too_many_pages`); the limit also counts
  links to pages you yourself do not see.
- Linking and unlinking write a system message, no audit.

### Tags

Tickets carry system-wide tags and tags of their space (the same as pages, managed as
in [`docs/WIKI.md`](WIKI.md)), at most 20 per ticket, changed on the ticket under "Tags"
(`ticket.edit`). The list and the board filter by them (in the list all chosen tags
must match). A deleted tag disappears from all tickets. Tags change the ticket's version
and are recorded in the audit (`ticket.tags_set`).

### Board

- The columns are the space's statuses in their order, each with a count. Each column
  first loads 50 cards, "Load more" the rest.
- Within a column the cards at first stand **by urgency**: priority (urgent first), due date
  (earliest first, without a date last), number.
- **Ordering by hand**: whoever may edit tickets drags a card to its place, also between two
  cards of another column. The order holds for everyone who sees the board. What comes into
  the column afterwards stands at the top. "Order by urgency" in the column's menu brings the
  first order back, after a question. Ordering does not change the ticket: no new version, no
  entry in its history, no notification.
- **A click on a card opens the ticket beside the board.** Everything the ticket's own page
  does works there; "Full page" leads to it. The open ticket is in the address, and "Back" in
  the browser closes it. On narrow screens (below 1,280 pixels) and with Ctrl-click the full
  page opens. Text one has begun is not lost: closing asks first.
- Filters: a **text** (title, description or key; every word must occur, the last one may
  still be incomplete; in the API `q`), **"Assigned to"** (me, nobody, a person), sprint,
  kind, tag, epic (the epic with its children and grandchildren). They are in the address,
  so a link shows the same board; "Reset filters" lifts them all.
- Each column's **"+"** creates a ticket with that status. The dialog starts with the
  person, sprint and epic the board is filtered to. If a filter may hide the new ticket, a
  short note names it with a way to open it.
- A card shows key and title, the ticket it belongs to, kind, priority (unless normal), due
  date, tags and the assigned person.
- A card changes column in three equivalent ways: dragging with the mouse; by keyboard
  on the handle "Move HC-42" (Space picks it up, arrow left/right chooses the column,
  arrow up/down the place in it, Space drops it, Escape cancels; a screen reader hears every
  step); or through the menu "More actions for HC-42", which also holds "Move up" and "Move
  down". The focus stays on the card afterwards.
- The card jumps at once; if the server refuses, it jumps back, and the board says why.
  If someone has changed the ticket meanwhile (409), the board reloads: "The ticket was
  changed in the meantime and is back in its place …".
- Other people's changes appear live on the board, in lists, on the ticket and on cards
  in channels. A ticket event reloads only the views of its space, the ticket itself and
  lists across all spaces, collected over 250 ms.
- At the top, **"Sprint"** chooses which tickets the board shows: all, the backlog
  (without a sprint) or one sprint.

![A ticket opened beside the board, with its fields and its thread; the board stays in view](images/tour/en/59-ticket-beside-board.webp)

### Sprints (M4b)

A space is a team; a sprint belongs to exactly one space and bundles its tickets for a
period. **"Tickets" → "Sprints"**: the running sprint first, then the planned ones (earliest
start first), then the closed ones (most recently ended first). Each sprint shows name,
state, period and goal; expanded, its tickets.

- **Creating** ("New sprint"): name (1 to 80 characters), goal (one sentence, at most
  500 characters), start and end as dates (the end not before the start, both between
  2000-01-01 and 2100-12-31, otherwise 422 `sprint.dates_invalid`; the database holds
  the period with a CHECK). A new sprint is **planned**. `PATCH /api/sprints/{id}`
  changes name, goal and period; the interface does not offer that yet.
- **Starting:** per space **at most one sprint** runs. If one is already running, the
  planned one shows "Can start once … is closed"; the API answers 409
  `sprint.active_exists`. A unique partial index of the database holds this, even if
  two people start at the same moment.
- **Closing** (only a running sprint): the dialog asks where the **unfinished** tickets
  go (category not `done` or `cancelled`): into the next planned sprint (the one with
  the earliest start; without a planned sprint this is not possible, 422
  `sprint.next_missing`) or back into the backlog. Done and cancelled ones stay in the
  closed sprint. Closing is one transaction.
- **Tally:** on closing, the sprint records three numbers and shows them afterwards:
  *planned* (all tickets it held at closing), *done* (category `done`) and *carried
  over* (those moved). Cancelled ones count only under "planned". The tally does not
  change later.
- A closed sprint no longer changes (409 `sprint.state_invalid`) and takes no more
  tickets. Its tickets can still be taken out, though.
- **Reopened:** if a ticket of a closed sprint later gets into an unfinished category
  (through the field "Status", "My board", the deletion of its status with an
  unfinished replacement, or because its status changes category), **it goes back into
  the backlog in the same change**: one event `ticket.updated` with the fields `status`
  and `sprint` (when the status changes category, only `sprint`), one entry each in the
  discussion. This way backlog and daily view show it again; a closed sprint holds only
  what is done and cancelled. The tally stays as it was at closing.
- On the ticket the field **"Sprint"** chooses a running or planned sprint of the
  ticket's own space or "No sprint (backlog)". A sprint of another space, a closed one
  or an unknown one give the same answer, 422 `ticket.sprint_invalid`; the database
  holds by foreign key that a ticket's sprint belongs to its space. The ticket itself
  names its sprint (`sprint`: id, name, state), even if the space has more than 100
  sprints; list rows carry only `sprint_id`.
- A sprint cannot be deleted. Whoever may not see a space's sprints gets 404
  `space.not_found` for the space and 404 `sprint.not_found` for a sprint, as for one
  that does not exist.

### Backlog (M4b)

Tab **"Backlog"**: the space's unfinished tickets without a sprint, sorted by priority,
due date, number (only the board can be ordered by hand). Tick them (one by one or
"Select all", with the keyboard as with the mouse), choose the **target sprint** at the
top (the running one first, then the planned ones) and **"Put into sprint (n)"**. Each
ticket is put in with the version the backlog read; if someone changed it meanwhile,
that ticket stays in the backlog, and the backlog says so and reloads. If there is
neither a running nor a planned sprint, the backlog offers to create one.

### My board (M4b)

`/my-board`: all tickets assigned to me from all spaces I may see. Because every space
has its own statuses, the columns here are the **categories**: Open, In progress, In
review, Done. "Done" shows only what came into a `done` status in the last 14 days;
cancelled tickets do not appear. Every card names space and status; every column loads
50 cards, "Load more" the rest.

- A card changes column as on the board in three ways (dragging, keyboard on the
  handle, menu "Change the column of HC-42"). What is set is the **first status of this
  category in the ticket's space** (in the space's order), never a status of another
  space. If the space has no status of the category, the ticket stays where it is, and
  the board says so ("Team Birne has no status of the category In review …", 422
  `ticket.category_empty`). The change needs `ticket.edit` in the ticket's space and
  names its version (409 as everywhere).
- There is no board of **another person** across their spaces: it would reveal which
  spaces they work in. Whoever oversees several teams uses the list with the filter
  "Assigned to" or the daily view per space.
- If you lose access to a space, its tickets disappear from "My board" at once
  (filtered in the database query, like all counters).

### Daily view (M4b)

On the space's board, **"Group by person"** switches to the view for the daily: **one
row per assigned person** (by name), at the end "Unassigned"; the columns stay the
space's statuses. The default is the **running sprint**, if there is one; the sprint
choice, kind, tags, text, epic and "Assigned to" still apply. Grouping and filters are in the
address (`?group=assignee&sprint=…&assignee=…`): reloading and a shared link show the
same view.

- Each row says how many tickets the person has here and how many of them changed since
  the last working day; each cell its count, the number changed and the first 20 cards
  ("Load more" for the rest of the cell).
- **Highlighted** ("Changed", coloured edge) is every ticket whose status changed since
  **0:00 UTC of the last working day** or that is new since then. Working days are
  **Monday to Friday**, without public holidays: Tuesday to Friday it is "since
  yesterday 0:00", Saturday, Sunday and Monday "since Friday 0:00". The time comes from
  the column `status_changed_at`, which a trigger sets on every status change (whoever
  writes); it matches the system messages "changed the status …". Organisations have
  no time zone yet; the view therefore says above it from when it counts ("since
  Friday, 13.11. (midnight UTC)").
- **Clicking a person** filters to them ("Filtered to Ben.", "Show everyone" lifts it);
  likewise "Unassigned".
- Here the menu on the card changes a card's status (dragging exists only on the
  ungrouped board).
- **At most 100 person rows** per request. If more people have tickets in the
  selection, the view shows the first 100 by name and says that sprint, kind or tag
  narrow the selection. People and tickets you may not see count nowhere.

### Changing at the same time

Every change names the version you read; if someone else has saved meanwhile, the API
answers 409 `ticket.version_conflict`. On the ticket this reads "Someone changed this
entry in the meantime …" with "Load current version"; your own text in the title or
description field stays and can be saved afterwards. Page links carry no version (they
are a set: linking twice is linking once).

### Search

Ctrl+K finds pages, messages and tickets together (`GET /api/search`, type `ticket`:
hits with key, title, status, space and an excerpt from the description). An input
such as `HC-42`, `hc-42` or `42` puts the visible ticket with that number first. Title
and description are searched (German and without language rules), only in spaces whose
tickets you may read, in the same SQL expression. The ticket list has its own text
field for this as well.

### Over `/mcp` (since M8)

External AI clients (Claude Code, Codex) read tickets with an access token over `/mcp`
(`read_ticket`, `search_tickets`, `search`) and, with a `write` token, create, comment,
link pages and set the status at most up to the category "In review"; "done" and
"cancelled" are always set by a person. The person's rights, the token's scope and the
AI policy apply; an invisible ticket answers like an unknown one. What a token writes
carries its name (`via_token`) on the ticket and on the thread's system entries. Setup,
tools and limits: [`MCP.md`](MCP.md#the-endpoint-mcp).

### Limits

| What | Limit |
|---|---|
| Title | 1 to 200 characters |
| Description | at most 100,000 characters of Markdown (the same safe renderer as for messages) |
| Statuses per space | at most 20, name 1 to 40 characters |
| Tags per ticket | at most 20 |
| Linked pages per ticket | at most 50 |
| Lists | `limit` at most 100, onward with `cursor`; the board per column likewise |
| Hierarchy | at most three levels (epic, story, task or bug) |
| Cards per message | at most three |
| Sprint | name 1 to 80 characters, goal at most 500; at most one running per space |
| Daily view | at most 100 person rows, per cell first 20 cards (`limit` at most 20, otherwise 422) |
| My board | per column first 50 cards; "Done" only the last 14 days |

### Known limits

- **Linked pages also count invisible ones** (review M4 P6): the limit of 50 pages per
  ticket applies to all links. Whoever may see only some of the pages gets 422
  `ticket.too_many_pages` when linking, although the list shows fewer, and so learns
  how many links they do not see. This reveals no page (titles and ids of invisible
  pages appear nowhere, not even in the system messages), only their number; the
  discussion shows the unnamed entries "linked a page" anyway.
- **List and board read all visible tickets of the space** (review M4 P8): the list's
  default sorting (`updated`), `due` and `priority` as well as the counters and the
  board's columns go over all tickets of the visible spaces on every request and then
  sort (measured with 12,006 tickets in one space: list 23–46 ms, board 51–64 ms
  median, 3 to 7 queries per request). Only `sort=number`, `parent`, the search by key
  and full-text search use an index for order or hits. The effort grows linearly; with
  about ten times as many tickets per space the list needs an index per sorting and the
  board a cheaper first page.

- **A reopened ticket goes into the backlog, not into the running sprint**: whoever
  wants it in the running sprint puts it there.
- **The daily view is large:** it delivers the first 20 cards per cell for all people
  at once. With 21 people and 3,000 tickets in the sprint that is 1.4 MB and about
  0.2 s per request, a good 2 s under ten simultaneous requests
  ([fact sheet](STECKBRIEF.md#sprints-und-boards-m4b) (German)). Every ticket event of
  the space reloads it for everyone who has it open. The cards carry no description
  (the database does not deliver it for this); the API sends JSON uncompressed, a proxy
  with gzip makes the response much smaller.
- **"Since the last working day" in UTC, Monday to Friday:** without an organisation
  time zone the day begins at 0:00 UTC (1 or 2 a.m. in Germany), and the rule knows no
  public holidays.

### What does not exist yet

- Agents as assignees, acceptance criteria as a required section, the lock on
  `done`/`cancelled` for agents and usage per ticket (M6); tags as triggers (M7); the
  pick-up of tickets by external agents (M8).
- For sprints (M4b): estimates or story points, a burndown chart, a calendar, sprints
  across several spaces, deleting a sprint, changing name and period in the interface
  (the API can do it), a cross-space board of another person.
- A configurable prefix (fixed `HC`), numbers per space, moving between spaces,
  deleting for good, sorting by hand, allowed status transitions, watcher lists,
  attachments on tickets, templates, bulk editing, notification by e-mail.
- There is no ticket view of its own per space in the sidebar; board and epics are tabs
  of the space, and the list filters by space.

## Operation

### Events and worker

Every change to a ticket writes exactly one event into the outbox in its transaction:
`ticket.created` or `ticket.updated`. It carries only ids: the ticket, its discussion,
the names of the changed fields and, for status, assignment, priority, kind, parent
ticket, due date and page, the old and new value as an id, enum value or date; never
title or description. The worker distributes it to three handlers:

| Handler | does |
|---|---|
| `ticket_timeline` | writes the system messages into the discussion (one per field, idempotent through a `client_id` derived from event and field) |
| `notify_on_ticket` | writes the notification `assignment` |
| `publish_live` | sends `ticket.created`/`ticket.updated` (ids only) to all connections whose person may see the space's tickets |

Each system message is in turn a `message.created` event (live delivery,
`notify_on_message`). A ticket created with an assignment therefore produces three
events.

**Sprints (M4b):** creating, changing, starting and closing each write one event
`sprint.created`, `sprint.updated`, `sprint.started` or `sprint.closed` (only ids and
field names); from it `publish_live` sends `sprint.changed` with `space_id` and
`sprint_id` to all connections whose person may see the space's tickets. Changing a
ticket's sprint is an ordinary `ticket.updated` with the field `sprint` (old and new
sprint id). **Closing** moves all unfinished tickets in one transaction and writes **one
`ticket.updated` per moved ticket** (and from it one system message each, that is one
`message.created`). The handlers work in lanes of their own: the system messages of a
large closing do not hold up mentions, notifications and live events of other handlers.
Measured (see [`docs/STECKBRIEF.md`](STECKBRIEF.md#sprints-und-boards-m4b) (German)): a
closing with 1,782 moved tickets took 2.9 s (since the fix it writes the events in one
INSERT: 2,000 moved tickets in 0.2 s instead of 3.1 s, measured in the test); one worker
had distributed the roughly 3,570 events 8.5 s later. A mention arrived after 0.2 s
during this time, the first system message of a ticket created at the same time only
after almost 8 s (the same lane). Without a running worker nothing is lost, but system
messages, assignment notifications and live updates do not appear until it runs. The
metric `herd_outbox_dispatch_total{handler="ticket_timeline",result="ok"}` shows that
it processes tickets; `smoke.sh` checks exactly that (create a ticket, change the
status, both system messages in the discussion).

**Capacity** (measured, see [`docs/STECKBRIEF.md`](STECKBRIEF.md#tickets-m4) (German)):
since every handler has a lane of its own (review M4 P3), a worker process of its own
manages a good 400 events per second here (before, about 90), two about 700. That is
more than the API produces in creations (60 tickets per second give a good 130 events).
If one handler hangs (for instance on a lock), the others carry on. In `HERD_ROLE=all`
API and worker share one process and its CPU; there the worker catches up more slowly
under sustained load (`herd_outbox_pending`, alert `HerdOutboxBacklog`).

### Data and migrations

- Tables: `work_item` (the tickets, with `search_tsv`), `ticket_status`,
  `ticket_counter` (one row per organisation; two simultaneous creations wait briefly
  for each other, numbers are never given out twice), `ticket_page_link`; the
  discussion is a conversation of the kind `thread_ticket`, tags are in `tagging`.
- The migrations of M4 only expand (the code of M3 runs against the schema of M4). A
  trigger creates the five default statuses when a space is created, even if an older
  version creates the space; the migration added them for existing spaces.
- One trigger keeps the parent ticket and status within the ticket's space, a second
  (`work_item_hierarchy`, review M4 P7) the hierarchy: no ticket below itself, only
  allowed kinds above each other, no change of kind or space that the children do not
  fit (SQLSTATE `23514`, messages `work_item_parent_self`,
  `work_item_parent_other_space`, `work_item_parent_kind`,
  `work_item_children_do_not_fit`). It reads the parent ticket `FOR SHARE`, as the
  service does.
- Audit: `ticket.created`, `ticket.assigned`, `ticket.cancelled`, `ticket.tags_set`,
  `ticket_status.created`, `ticket_status.updated`, `ticket_status.deleted`. Other field
  changes are in the discussion, not in the audit.
- M4 brings no new settings (`HERD_*`).
- **M4b** adds two migrations, both only expanding (the code of M4 runs against the new
  schema): table `sprint` with the unique partial index `uq_sprint_space_id_active` (at
  most one active sprint per space) and the condition that only and always a closed
  sprint has a tally; `work_item.sprint_id` with the foreign key `(sprint_id, space_id)`
  to the sprint of the same space; `work_item.status_changed_at`, set by the trigger
  `work_item_status_changed_at` on every change of `status_id` (also by older versions
  and when a status is deleted with a replacement), filled in for existing tickets from
  the last system message about the status. Locks: first sprints, then tickets; closing
  a sprint takes the space's status lock in between (sprint → the space's statuses →
  tickets), which deleting a status also holds, so that both never lock tickets at the
  same time. A database deadlock (40P01) would be answered as 500; there is no mapping
  to a retryable answer. Audit: `sprint.created`, `sprint.started`, `sprint.closed`
  (with the destination of the unfinished tickets and the tally). No new settings.

### How to recognise problems

- A ticket without system messages in the discussion: the worker is not running or is
  falling behind (`herd_outbox_pending`, `herd_outbox_oldest_pending_seconds`, the
  worker's `/ready`).
- 409 `ticket.version_conflict` piles up: several people or scripts change the same
  tickets; scripts should read again before every change.
- 422 `ticket.assignee_invalid` when assigning: the person may not read the space (or
  does not exist; the API deliberately does not distinguish this).
