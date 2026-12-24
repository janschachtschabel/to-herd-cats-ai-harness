# to-herd-cats-ai

**English** · [Deutsch](README.de.md)

A self-hosted work system for teams: knowledge in the wiki, work in tickets,
conversation in channels, and AI agents as team members with the same rights as
people. The specification is in
[`docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md`](docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md) (German).

![The board of the space "Team North" from the demo data: tickets in the columns New, In progress, Blocked and In review](docs/images/tour/en/15-board.webp)

What the app can do, on one page: [`docs/FEATURES.md`](docs/FEATURES.md); the whole
app in 49 pictures: [`docs/TOUR.md`](docs/TOUR.md).

**Version 1.1.0**, the first published release (prepared; only Jan sets the tag
`v1.1.0`): what it contains, updating from a 1.0.0 build and known limits in
[`docs/RELEASE-1.1.0.md`](docs/RELEASE-1.1.0.md) (German); the state 1.0.0, never
published, in [`docs/RELEASE-1.0.0.md`](docs/RELEASE-1.0.0.md) (German). What comes after 1.1.0
is collected in [`docs/RELEASE-NEXT.md`](docs/RELEASE-NEXT.md) (German).

## Installation

Three paths lead to a running installation. Which one suits you is explained in
[`docs/INSTALLATION.md`](docs/INSTALLATION.md).

| Path | Suits | Guide |
|---|---|---|
| **Hostinger VPS** | the simplest start: enter a domain, then set up in the browser, no command line | [`docs/HOSTINGER.md`](docs/HOSTINGER.md) |
| **Docker Compose** | a server of your own with Docker | [`docs/INSTALLATION.md`](docs/INSTALLATION.md#docker-compose-auf-einem-eigenen-server) |
| **Helm** | a Kubernetes cluster | [Chart README](deploy/helm/to-herd-cats-ai/README.md) |

Every setting with its default is in
[`docs/CONFIGURATION.md`](docs/CONFIGURATION.md), notes for operations in
[`docs/OPERATIONS.md`](docs/OPERATIONS.md).

## First steps after the installation

1. **Set up or sign in.** Open the installation's address. If there is nobody yet, it
   shows the **setup**: enter the setup code from the output of the container `app`
   (Hostinger) or of the API process, create the organisation and your own account,
   and you are signed in; its last page "First steps" leads to the demo data and the
   guides ([`docs/SIGN-IN.md`](docs/SIGN-IN.md#the-first-person)). If the first owner
   was created through the environment (Hostinger: `ADMIN_EMAIL` and `ADMIN_PASSWORD`;
   Compose and Helm: `HERD_BOOTSTRAP_ADMIN_EMAIL` and `HERD_BOOTSTRAP_ADMIN_PASSWORD`),
   sign in with that account and change the password afterwards in the menu at the top
   right under "Profile and settings".
2. **Load demo data (only for trying things out).** Under **Administration → Backup**,
   "Demo data" creates three example people and the space "Team Nord" with pages,
   messages, tickets and a calendar
   ([`docs/BACKUP.md`](docs/BACKUP.md#demo-data)). On an installation with real data,
   leave this out.

   ![The section "Demo data" under Administration → Backup after loading: the backup before it and the three demo people](docs/images/tour/en/05-demo-loaded.webp)
3. **Add the first person.** Under **Administration → People** you add colleagues with
   name, e-mail address, password and role ("Add person"), groups under
   **Administration → Groups**. You create a space for a team in the sidebar under
   "Spaces" ("Create space"). Signing in through Google or another provider is
   described in [`docs/SIGN-IN.md`](docs/SIGN-IN.md).
4. **Connect AI.** Under **Administration → AI** you set up a connection to an AI
   provider, fetch the models and choose one as "Organisation standard"
   ([`docs/AI.md`](docs/AI.md)). After that, agents can be created as colleagues
   ([`docs/AI-AGENTS.md`](docs/AI-AGENTS.md)).
5. **Go through the administration once.** The whole setup for a team, step by step
   with pictures (people, sign-in, spaces, AI, calendars, Drive and mail, backups), is in
   [`docs/ADMINISTRATION.md`](docs/ADMINISTRATION.md); the steps at Google for sign-in,
   calendar, Drive and Gmail are in [`docs/GOOGLE.md`](docs/GOOGLE.md).

A tour of everything the app can do, for everyone who uses it, is in
[`docs/USAGE.md`](docs/USAGE.md).

## What the app can do

**State: M11 (Google Drive and e-mail) is built, on top of M10 (calendar), M9 (production,
M9a and M9b), milestone 8 (opening: MCP), M7, M6 and M5 (AI foundation, search by
meaning): Drive files on pages, tickets and spaces, mailboxes over IMAP/SMTP and Gmail,
mail as a ticket, agents read Drive and the asker's own mailbox and send only after
release ([`docs/DRIVE.md`](docs/DRIVE.md), [`docs/MAIL.md`](docs/MAIL.md), [Demo
M11](docs/demo/m11.md) (German)). Before that M10: calendars per space, series,
invitations, reminders, availability, import and export, feeds, subscriptions, connected
calendars at Google and over CalDAV, agents read calendars, propose events and write them,
`/mcp` reads calendars, plus metrics, alerts, measurement and a demonstration
([`docs/CALENDAR.md`](docs/CALENDAR.md), [Demo M10](docs/demo/m10.md) (German)). The sync
with Google has so far been proven only against a stub, not against real Google; the same
holds for Drive and Gmail. Search by meaning as well as by words is there with a local
model, off until it is fetched ([`docs/AI.md`](docs/AI.md#the-semantic-index)).** From M1:
sign-in, people, groups, spaces (open, team, personal), roles, the one rights check,
audit, the interface with navigation and administration, image, Compose, Helm chart and
CI. From M2 a wiki in every space:

- **Pages** in a tree (move and sort through a dialog, usable by keyboard), draft or
  published, wiki links `[[Title]]`, table of contents. Markdown is the stored format;
  raw HTML is never run.
- **Two editors:** Markdown with preview (with a conflict dialog when someone saved in
  between) and "Edit together" (live, with presence and the cursors of the others).
  Saving in Markdown mode, restoring, moving and the trash end a running live session
  cleanly (generations).
- **Versions** of every save with their source, a diff of two versions, naming,
  restoring as a new version. **Trash** instead of deleting; only admins delete for
  good.
- **Tags** system-wide (Administration → Tags, right `tag.manage`) and per space
  (moderators, in the space's settings); the page tree filters by them.
- **Attachments** (images inline, everything else as a download; HTML only as a
  download, SVG refused, recognised by their content), **search** (full text, with a local model also by meaning; Ctrl+K, finds only what you may
  read), **import and export** as a Markdown ZIP, every page singly as `.md`.

From M3 messaging:

- **Channels** per space (whoever may read the space reads and writes; created from
  moderator up), **direct messages** with 2 to 9 people, **threads**, **mentions**
  with a person picker, **reactions**, unread counters and read state.
- **Page discussion** on every wiki page, with grey system entries (created,
  published, moved, trash, version restored), which can be hidden.
- **Activity "For me"** (mentions and replies) with a counter in the sidebar and the
  window title; the **search** also finds messages, only from conversations you can see.
- **Live delivery** over server-sent events (`/api/stream`), also across several API
  nodes; a **worker** (`HERD_ROLE=worker`, included in `all`) distributes the events
  of the outbox.
- **Inspection of direct messages** for administrators: read only, with a reason,
  60 minutes, in the audit, and the participants see that it was inspected.

From M4 tickets:

- **Tickets** per space with a key (`HC-42`): epic, story, task, bug in a hierarchy of
  at most three levels, priority, due date, assigned person ("Take", "Let go",
  assigning from moderator up), Markdown description.
- **Status workflow per space** (default: Neu, In Arbeit, Zur Prüfung, Erledigt,
  Verworfen; create, rename, order, delete with a replacement); what counts is the
  status's category, never its name.
- **Views:** a list across all visible spaces with filters in the address and
  "My tickets" (with a counter in the sidebar), a **board** per space (drag, by
  keyboard or through the menu, live for everyone), an **epic overview** with progress.
- **Ticket discussion** with grey system entries for each change, which can be hidden;
  assignments and comments on your own tickets in the activity. **Channels stay free
  of ticket messages:** a key or link in a message only shows a card that updates
  itself, and only to whoever may see the ticket.
- **Linked pages** (from both sides, also across spaces; visible only to whoever sees
  both ends), **tags** and **search** (Ctrl+K finds tickets, also by `HC-42`).

From M4b boards and sprints:

- **Sprints per space** (tab "Sprints"): create, start (at most one runs), close with
  the choice whether unfinished tickets go into the next sprint or back into the
  backlog; the tally (planned, done, carried over) stays with the sprint. The change of
  sprint appears as a system entry in the ticket discussion, never in a channel.
- **Backlog** (tab "Backlog"): tickets without a sprint, several at once "Put into
  sprint". On the ticket, the field "Sprint".
- **My board** (sidebar): all tickets assigned to me in all spaces, columns by
  category; dragging sets the first status of that category in the ticket's space.
- **Daily view:** a space's board "Group by person", preset to the running sprint,
  highlighting what changed status since the last working day; a click on a person
  filters to her.

From M5 the AI foundation:

- **AI connections** to providers with the OpenAI protocol (also compatible and local
  ones), keys encrypted or as a reference to an environment variable, connection test,
  model list; outgoing calls only through an SSRF guard or a proxy.
- **Who uses which model**: assignment per person, group or as the default; from it
  the right `ai.use`. **Usage** per call (tokens, cost) by day, person, agent, space
  or connection.
- **AI policy per space** (all, only certain data locations, no AI) and an **AI lock**
  for single pages and files.
- **Search by meaning** with a local model (off until it is fetched): a question in other
  words finds pages, tickets and files, each only for whoever may read it; nothing leaves
  the server for it ([`docs/AI.md`](docs/AI.md#the-semantic-index)).
- **Text from attachments**: text, Markdown, CSV and HTML files become searchable by
  themselves; PDF, Word, Excel and PowerPoint, scans included, with the optional role
  `convert` ([`docs/WIKI.md`](docs/WIKI.md#pdf-and-office-files-the-role-convert)).

From M6 agents as colleagues:

- **Agents** with a level (1 read, 2 propose, 3 write internally) and grants per tool
  ("As the level", "Only after approval", "Blocked"); they are members of spaces like
  people and never read more than the asking person, their own membership and the
  audience of the place allow.
- **Addressing them**: direct message, `@` mention in a channel, page or ticket
  discussion (answer in the thread), **ticket assignment** with handover to other
  agents; a person always sets done.
- **Releases and questions** as cards in the conversation, list "Releases";
  **run view** with every step, **cancel**; after a crash of the worker another one
  continues the run from its journal without carrying out an effect twice.
- **Proposals** of pages and skills with accepting, rejecting and merging;
  **skills** (SKILL.md, organisation-wide or per space, with versions, import and
  export); **memory** per agent and space as an ordinary wiki page; **personal
  agents** per person; everything an agent writes carries the AI mark.

From M7 automation:

- **Automations**: an agent works without being asked, once at a point in time,
  recurring on a schedule (in the automation's time zone), as a **heartbeat** (speaks
  up only when there is something to say) or as an **event rule** (such as "ticket
  created", with a quiet time and chain depth). Every automation belongs to a person
  and a place, writes a log of every term and pauses after repeated failures; "Run
  now", pausing and taking over in the interface.
- **Budgets** per organisation, person or agent (tokens or euros per UTC day); a run
  over the budget ends with the reason `budget`.
- **Review interval** per space: pages not reviewed for too long carry "Review due";
  those responsible get a reminder.

From M8 the opening over MCP:

- **`/mcp` for external AI clients** (Claude Code, Codex): personal access tokens
  (shown once, stored only hashed, with scope and expiry), reading tools and, with
  `write`, writing tools, never more than the person may, never drafts or AI-locked
  content; what a token writes carries the AI mark.
- **External agents** as team members with agent tokens: they pick up assigned tickets
  and bring them to "Zur Prüfung".
- **External MCP servers** as a tool source for your own agents: each tool approved on
  its own (blocked when the server changes it), writing ones only with the release of
  the asking person; **connectors** (token or OAuth, shared or personal) and a
  **catalogue** with GitHub and GitLab, extendable without a code change.

From M9a operation in production:

- **Backup** of the whole data (database and attachments from one snapshot) as a
  verified archive, from the command line (`python -m app.ops backup …`) and on a
  schedule (Compose service `backup`, CronJob in the chart) with retention
  (grandfather-father-son), an encrypted offsite copy with restic and alerts;
  **restore** into an empty installation (`python -m app.ops restore …`), played
  through as a rehearsal; since M9b also **while running** (`restore apply …
  --replace --confirm "<organisation>"`): first a safety archive, then **maintenance
  mode** (the API answers 503, the worker pauses), the swap in one transaction (if it
  fails, the old state stays whole), afterwards every person is signed out. Owners do
  all of this in **Administration → Backup** too: back up at the press of a button,
  download and upload archives, check them against the installation and restore them
  (confirmation with the organisation's name, then the maintenance page).
- **Sign-in over OpenID Connect**: Google as a template (enter only client ID and
  secret), any other provider with discovery (Keycloak, Entra ID …); linking accounts
  in the profile. **Self-registration** for allowed domains: the new account waits
  until an admin approves it ("without approval nobody gets into the system"), and has
  no AI until an admin assigns it.
- **Hardening**: the collab process gets short-lived permissions bound to one page
  instead of the session cookie; common and leaked passwords are refused; cookies under
  https with `__Host-`; admins sign a person out everywhere; every table has a
  retention rule. Checked against OWASP ASVS 5.0 level 2
  ([`docs/SECURITY.md`](docs/SECURITY.md)).
- **Chart** with autoscaling (HPA) for API and worker, PodDisruptionBudgets, the backup
  CronJob and measured requests; **load test** with 200 people
  ([fact sheet](docs/STECKBRIEF.md#gemessen-lasttest-mit-200-personen-m9) (German)).

From M9b the rest of operations:

- **Attachments in S3** (`HERD_STORAGE=s3`, an S3 client of our own, moving with
  `python -m app.ops storage copy --to s3`) and **several collab instances** (each page
  bound to one in PostgreSQL, without Redis; a rollout sends the browsers to another
  instance without loss).
- **Second factor with TOTP**, optional for every account with a password (QR code,
  recovery codes, reset by admins); **"Signed-in devices"** in the profile (sign out
  single ones or all others); sessions end after 24 hours without use; signing in
  again before linking a provider.
- **Hardening after ASVS J7 to J14:** a write limit per person and minute, optional
  virus scan (clamd), TLS to the database, a changeable internal token, a callback of
  its own per OAuth app with a check of `iss`, optionally separate database roles.

From M10 the calendar (since version 1.1.0, see
[`docs/RELEASE-1.1.0.md`](docs/RELEASE-1.1.0.md) (German)):

- **Calendars in every space** (personal, team, open; up to 20 per space) with the
  same roles as wiki and tickets: reading from reader up, writing events from author
  up, creating, importing and subscribing to calendars from moderator up. One default
  calendar each in your own space and in "Allgemein". The page **Calendar** shows month,
  week, day and agenda, usable by keyboard, in the person's time zone; as an overlay
  also tickets' due dates, sprints and the next terms of automations.
- **Events and series** (daily to yearly, after RFC 5545), changed for "This event
  only", "This and all following" or "All events of the series"; **private events**
  show others only "Busy". **Invitations** to people, agents and addresses with
  accepting, "maybe" and declining, answerable in the activity; invitees see their
  event even without access to the space, otherwise an event of a team space does not
  exist for outsiders. **Reminders** in the activity; **availability** and **finding a
  time** for up to 50 people, without ever showing what someone is busy with.
- **iCalendar:** import and export of `.ics`, **feeds** of a calendar or of
  "My events" for other calendar programs (fetched with HTTP Basic and a token that is
  shown once) and **subscriptions** to `.ics` addresses as read-only calendars
  (public holidays, club calendars).
- **Connected calendars:** each person connects her own calendars at **Google** (OAuth)
  or over **CalDAV** (such as Nextcloud, with an app password), per calendar in both
  directions, read only or only as availability. By default the sync runs every five
  minutes and right after your own changes; when both sides change, the provider's
  state wins, and your own version stays readable for 30 days under "Conflicts". On
  request, copies of your own invitations go into a connected calendar; invitations to
  outside addresses are sent only by a connected Google calendar, otherwise you pass on
  the event's `.ics`. The administration switches sync and feeds on (both off by
  default).
- **Agents and calendars:** agents read calendars within their rights and find free
  times (`find_free_time`), the asking person's own events only in the direct message
  alone with her; they **propose events** (the person accepts or declines), write
  directly from level 3 where the space allows it, and invite outside addresses only
  with a release (level 4). Events an agent created carry the AI mark. Over `/mcp`
  external clients read calendars, without writing and without finding a time.
- **Admins** do not have other people's team and personal calendars in their lists;
  they reach them only through the space, and that is recorded in the audit. Whoever
  archives a calendar deletes its events for everyone, invitees included.
- **Operation:** no required setting, three loops in the worker (reminders,
  subscriptions, sync), metrics and four alerts, measured in the
  [fact sheet](docs/STECKBRIEF.md#kalender-m10), demonstrated in
  [Demo M10](docs/demo/m10.md).

From M11 Google Drive and e-mail (also since version 1.1.0). Both connect third-party
services only as a client: what is stored are connections, links, drafts and whatever
someone takes over; reading and searching ask the provider on every request. The
administration switches Drive and mail on one by one (both off by default) and sets up
an app for Google; an IMAP connection needs none.

- **Google Drive** (read only, shared drives too): one connection per person (up to 3)
  or per team or open space (one, by moderators). Files and folders hang as a **link**
  on pages, tickets and spaces; whoever reads the target sees title and link, the
  details only when her own connection or the space's opens the file at Google.
  **Search** in the linked folders, **take over as a page** (Google Docs, Sheets,
  Slides, Markdown, text, HTML; PDF and Office as attachments), an **AI lock** per
  link.
- **Mailboxes** over **IMAP and SMTP** (with an app password; Microsoft mailboxes do
  not work) or **Gmail**: up to 3 per person and up to 3 per team or open space. A
  plain **view** of the inbox for reading, searching and replying (HTML only as text,
  attachments only as a download after the virus scan), **drafts** in the system,
  sending only from the mailbox's address, without attachments and Bcc, with limits per
  mailbox. The system changes nothing in the mailbox apart from sending and the copy in
  "Sent".
- **Mail in tickets:** take a mail over by hand **as a ticket** or **into a thread**;
  the **intake** of a team mailbox (switched by moderators, off by default) turns every
  new mail into a ticket, reported by "E-mail intake", and hangs replies into its
  thread. All readers of the space read these tickets.
- **Agents with Drive and mail:** they read Drive links, search and read files within
  their rights and the AI policy; they read only the asking person's **own mailbox**,
  when she has opened it to them, and only for her alone (never a team mailbox); they
  write drafts from level 2, **sending happens only after release** (level 4). A run
  that reads mail from outside carries the mark "from outside": direct writes then wait
  for a release. `/mcp` offers nothing from Drive and mail.
- **Admins** see of personal connections and mailboxes only that they exist, and can
  disconnect them; they never read the content.
- **Operation:** no required setting, one loop in the worker (intake of the team
  mailboxes), metrics and five alerts, measured in the
  [fact sheet](docs/STECKBRIEF.md#e-mail-m11), demonstrated in
  [Demo M11](docs/demo/m11.md). It has not been checked against real Google yet.

## Architecture

A picture of the parts and where they connect:

![Overview: browser and reverse proxy in front of the API; API, worker and collab with PostgreSQL, files and backups; model providers, MCP, Google, IMAP/SMTP and OIDC only through the egress guard](docs/architecture/overview.svg)

In the code: router → service → repository; events go through the outbox to the
worker's handlers and through NOTIFY and SSE into the browser; only `app/runtime/`
talks to Pydantic AI.

![Layers: router, service, repository and PostgreSQL; outbox, worker handlers, NOTIFY and SSE back to the browser; the run loop calls models only through app/runtime/](docs/architecture/layers.svg)

Drive, mail, calendar and MCP: what lies with us and what stays with the provider.

![Integrations: Drive files and mails stay with the provider and are asked on every request, only links and what was taken over are stored; calendars are mirrored; MCP results are in the journal](docs/architecture/integrations.svg)

All seven diagrams and how they are made: [`docs/architecture/README.md`](docs/architecture/README.md).

## Documentation

Every document below is also a website with search, in English and German:
[janschachtschabel.github.io/to-herd-cats-ai-harness](https://janschachtschabel.github.io/to-herd-cats-ai-harness/) (built from these files by
[`docs/site/build.py`](docs/site/build.py) on every change on `main`).

To get started: [`docs/USAGE.md`](docs/USAGE.md) (a tour for everyone who uses the
app), [`docs/FEATURES.md`](docs/FEATURES.md) (what the app can do, on one page), [`docs/TOUR.md`](docs/TOUR.md) (the app in 49 pictures), [`docs/INSTALLATION.md`](docs/INSTALLATION.md) (which installation path),
[`docs/ADMINISTRATION.md`](docs/ADMINISTRATION.md) (setting the app up for a team, step by step),
[`docs/GOOGLE.md`](docs/GOOGLE.md) (one Google project for sign-in, calendar, Drive and Gmail),
[`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) (every setting with its default) and
[`docs/OPERATIONS.md`](docs/OPERATIONS.md) (notes for operations, releases and updates).

Use and operation of the wiki: [`docs/WIKI.md`](docs/WIKI.md), of messaging:
[`docs/MESSAGING.md`](docs/MESSAGING.md), of tickets:
[`docs/TICKETS.md`](docs/TICKETS.md), of the calendar (three parts: for people, for
the administration and for operations, then the rules for reference):
[`docs/CALENDAR.md`](docs/CALENDAR.md), of Google Drive (connections, links, search,
taking over as a page): [`docs/DRIVE.md`](docs/DRIVE.md), of the mailboxes
(IMAP and Gmail, inbox, drafts, sending, taking over, intake):
[`docs/MAIL.md`](docs/MAIL.md),
of the AI connection (connections, keys,
assignment, usage, policy): [`docs/AI.md`](docs/AI.md), of the agents (use,
administration, worker, metrics) and the automations: [`docs/AI-AGENTS.md`](docs/AI-AGENTS.md), of
MCP (tokens, `/mcp` with Claude Code and Codex, external agents, servers, connectors,
catalogue, operation): [`docs/MCP.md`](docs/MCP.md), of backup and restore:
[`docs/BACKUP.md`](docs/BACKUP.md), of sign-in (password, OIDC, approval):
[`docs/SIGN-IN.md`](docs/SIGN-IN.md), the installation on a Hostinger VPS:
[`docs/HOSTINGER.md`](docs/HOSTINGER.md), the security check:
[`docs/SECURITY.md`](docs/SECURITY.md).

More documents: [fact sheet](docs/STECKBRIEF.md) (German) (operating data, measured
resources), [Demo M1](docs/demo/m1.md), [Demo M2](docs/demo/m2.md),
[Demo M3](docs/demo/m3.md), [Demo M4](docs/demo/m4.md), [Demo M6](docs/demo/m6.md),
[Demo M7](docs/demo/m7.md), [Demo M8](docs/demo/m8.md), [Demo M9](docs/demo/m9.md), [Demo M10](docs/demo/m10.md),
[Demo M11](docs/demo/m11.md) (the demos in German),
[Compose reference](deploy/compose/README.md),
[Helm chart](deploy/helm/to-herd-cats-ai/values.yaml).

## Development

Requirements: Python 3.13 with [`uv`](https://docs.astral.sh/uv/), Node 22 with npm,
PostgreSQL 16 or newer with [pgvector](https://github.com/pgvector/pgvector). The default
URLs expect the role `herd` (password `herd`) on `localhost:5433` with the databases
`herd` and `herd_test`. In both, a superuser creates the extension once, or the first
start stops with `migrate.vector_missing`:

```sql
CREATE SCHEMA IF NOT EXISTS herd_vector;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA herd_vector;
GRANT USAGE ON SCHEMA herd_vector TO PUBLIC;
```

```bash
cd backend && uv sync
cd backend && HERD_BOOTSTRAP_ADMIN_EMAIL=admin@example.com \
  HERD_BOOTSTRAP_ADMIN_PASSWORD=lantern-orbit-73-q HERD_LOG_FORMAT=text \
  uv run python -m app.launch          # migrates, then API on :8080, probes on :9090

cd frontend && npm ci && npm run dev   # Vite; forwards /api and /collab to http://localhost:8080
```

`HERD_ROLE` chooses what the process does: `all` (default: migrate, then serve),
`api`, `migrate`, `worker` (the outbox's dispatcher, the agents' runs, the due
automations and the internal port 9090; several workers side by side are safe) or
`collab` (only the live-editing process, `node collab/server.mjs`). `all` includes the
worker. In `all` the API starts the collab process as a child process on
`127.0.0.1:${HERD_COLLAB_PORT}` when `HERD_INTERNAL_TOKEN` is set (for that,
`cd collab && npm ci`); without a token live editing stays off. All settings are
`HERD_*` variables (`backend/app/core/config.py`); each is listed with its default in
[`docs/CONFIGURATION.md`](docs/CONFIGURATION.md), how they fit together in the
documents of their area. Basic settings of the processes that rarely need changing:

| Variable | Default | Effect |
|---|---|---|
| `HERD_PUBLIC_PORT` | `8080` | Port of the API and the web interface (`/api`, `/mcp`, `/collab`) |
| `HERD_INTERNAL_PORT` | `9090` | Port for probes (`/health`, `/ready`), metrics (`/metrics`) and the collab process's callbacks (`/internal/*`); never expose it |
| `HERD_BOOTSTRAP_ORG_NAME` | `Meine Organisation` | Name of the organisation that the very first start creates from the environment (the setup in the browser asks for it itself; the interface does not change it afterwards; `restore apply --replace` demands it as confirmation); no word of it may appear in the first owner's password |
| `HERD_SESSION_COOKIE_NAME` | `herd_session` | Name of the session cookie; over https with the prefix `__Host-` ([`docs/SIGN-IN.md`](docs/SIGN-IN.md)) |
| `HERD_COLLAB_API_URL` | `http://127.0.0.1:<HERD_INTERNAL_PORT>` | Where the collab process reaches the API (its internal port); needed only for the role `collab` in a container or pod of its own (Compose and the chart set it) |
| `HERD_COLLAB_SCRIPT` | `collab/server.mjs` of the source tree (in the image `/app/collab/server.mjs`) | The script `node` starts as the collab process; only for paths of your own |
| `HERD_COLLAB_ADVERTISE_URL` | in role `all` `ws://127.0.0.1:<HERD_COLLAB_PORT>` | Where the API reaches a collab instance (`ws://host:port`); required for the role `collab` (without it, it does not start; chart: the pod IP, Compose: the container name); in role `all` the app sets it itself ([`docs/WIKI.md`](docs/WIKI.md), "Several collab instances") |

After changes to the API, run `npm run generate:api` in the frontend.

Demo data for a fresh test installation (three people, the space "Team Nord" with two
pages, channels with threads, mentions and reactions, a direct message, a page
discussion with system entries, plus eleven tickets: an epic with stories, tasks and a
bug in several statuses including a status of its own "Blockiert", assignments, tags,
a linked page, comments and a ticket key in the channel; three sprints: "Sprint 45"
closed with its tally, "Sprint 46" running, "Sprint 47" planned, and a backlog; the
worker must run). The command is `backend/scripts/demo_seed.py`; the building blocks of
the demo are in `backend/app/demo/` (in the image, so that the administration can load
them later too):

```bash
cd backend && HERD_DEMO_ADMIN_PASSWORD=lantern-orbit-73-q HERD_DEMO_PASSWORD=seed-people-pw-123 \
  uv run python -m scripts.demo_seed --base http://127.0.0.1:8080 --admin admin@example.com
```

With a model the same script also creates agents at work (Hilda and Otto in
"Team Nord", a conversation, a ticket up to "Zur Prüfung", an open proposal, a memory
page and a waiting release): `HERD_DEMO_AI_KIND` switches it on (`local`, `openai` or
`openai_compatible`, plus `HERD_DEMO_AI_URL`; with the stub also `HERD_DEMO_AI_STUB`,
so that the demo scripts its answers). Details in `backend/app/demo/ai.py` (the model:
`ai_model.py`). With `--mcp-stub <URL>` an MCP server on the MCP stub is added, with
`--oidc-stub <issuer>` a sign-in provider "Demo-Anmeldung" on the OIDC stub
(`backend/tests/support/oidc_stub.py`; self-registration for `demo.example`, accounts
wait for approval). For that the app needs `HERD_PUBLIC_URL`, the stub's host in
`HERD_OIDC_ALLOWED_HOSTS`, the stub's secret as `HERD_OIDC_STUB_SECRET` and its
certificate in `SSL_CERT_FILE` ([Demo M9](docs/demo/m9.md) (German)). Without these
switches the demo reaches no outside network. With `--totp-file <file>` Ben signs in
with a second factor: the script sets up TOTP for him through the API and writes the key
(for an authenticator app) and his ten recovery codes into the new file (readable only
by its owner, mode 0600; it never overwrites an existing file). None of it is printed.
The script always creates calendars (the calendar "Team Nord" with a weekly meeting, a
kick-off, an all-day outing and Ben's private events); with `--calendar-stub <URL>`
Anna also connects the tests' CalDAV stub
(`python -m tests.support.caldav_stub_process`; the app needs its host in
`HERD_CALENDAR_ALLOWED_HOSTS`, its certificate in `SSL_CERT_FILE` and
`HERD_SECRET_KEY`), details in [Demo M10](docs/demo/m10.md).
With `--drive-stub <URL>` (the tests' OAuth stub) Anna connects "Team Nord" to the
Drive stub and attaches a folder and a document; with `--mail-stub <URL>` (the mail
stub's control, `python -m tests.support.mail_stub_process`) she connects the team
mailbox "Team Nord Post" with its intake, a customer's mail arrives, an offer stays a
draft. Both only against stubs (real Google: question J1), details and the settings
needed in [Demo M11](docs/demo/m11.md).

### Trying AI

Without a real provider it works with the stub from the tests
(`backend/tests/support/openai_stub.py`; test code, not in the image):

```bash
cd backend && uv run python -m tests.support.openai_stub --port 8099
```

Then in the app (Administration → AI): set up a connection of the kind `local` with
`http://127.0.0.1:8099/v1` (without a key), "Fetch models" or enter the model
`gpt-6-luna`, test it and choose it under the assignments as "Organisation standard".
After that, under Administration → Agents create an agent (active, with a responsible
person) and write it a direct message; the worker must run (`HERD_ROLE=all` or a
`worker` of its own). The stub answers "stub reply"; what it should say or which tools
it should call is set by `POST /_stub/script` ([`docs/AI.md`](docs/AI.md#testing-without-a-provider)).
In Compose the stub does not run along; the connection there needs an address at which
the app container reaches the stub (stub with `--host 0.0.0.0`). Nobody here has
checked this path.

Rules for contributions: [`CLAUDE.md`](CLAUDE.md) (layers, `org_id`, pagination,
error shape, i18n, licences, commit format). New features begin with a failing test.

## Check commands

The tests need PostgreSQL (`HERD_TEST_DATABASE_URL`, default
`postgresql+asyncpg://herd:herd@localhost:5433/herd_test`). The two-node test of live
delivery (`backend/tests/test_live_two_nodes.py`) creates a throwaway database and
needs CREATEDB for the role `herd` for it (once as a superuser:
`ALTER ROLE herd CREATEDB`; in CI `herd` is a superuser).

```bash
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check . \
  && uv run mypy app scripts && uv run python -m scripts.check_migrations
cd frontend && npm run lint && npm run typecheck && npm test && npm run build \
  && node scripts/check-i18n.mjs && npm run check:api
cd collab && npm run lint && npm test && npm run test:integration   # integration: real API,
                                       # throwaway database (psql, uv needed), two Yjs clients
cd e2e && npm ci && npx playwright install chromium && npx playwright test
                                       # browser: live editing, messaging, tickets and agents with two
                                       # people in the real app (role all with worker,
                                       # throwaway database); first
                                       # `npm run build` in frontend/. An existing Chromium
                                       # is taken from PLAYWRIGHT_CHROMIUM_EXECUTABLE.
docker build -t to-herd-cats-ai:local . && bash deploy/compose/smoke.sh   # ends with SMOKE OK
SMOKE_NODES=1 bash deploy/compose/smoke.sh   # two API nodes and a worker: message to A,
                                       # live over /api/stream to B; both runs create
                                       # a ticket and wait for the system entries;
                                       # finally demo data on A, progress on B
bash deploy/compose/load.sh            # resources and timings for the fact sheet
```

Helm chart, licence check and release are in `CLAUDE.md`. CI
(`.github/workflows/ci.yml`) runs all of it for every pull request, every push to
`main` and (through `release.yml`) every release tag, plus `pip-audit`,
`npm audit`, `kubeconform`, `promtool` and Trivy.

## Licence

Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

The bundled skill library (`backend/app/skill_library/`) is derived from
[knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) by
Anthropic, pinned to one commit, also under Apache-2.0. Every file is changed and names
its source at its end; the list with source paths is in
[`backend/app/skill_library/NOTICE`](backend/app/skill_library/NOTICE).
`backend/scripts/check_skill_library.py` checks licence, origin and checksums (CI job
`licenses`).
