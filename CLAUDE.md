# CLAUDE.md — to-herd-cats-ai (project constitution)

Arbeite nach den Superpowers-Skills (https://github.com/obra/superpowers): brainstorming → writing-plans → subagent-driven-development/executing-plans, TDD, verification-before-completion.

Knowledge & agent cockpit for companies. The name people see is „To Herd Cats“
(`app.name` in both `common.json`, `index.html`, the documents; `locales/appName.test.tsx`);
technical names stay (`to-herd-cats-ai`, `HERD_`, cookies, volumes, roles). The authority is the design spec
`docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md` (German). M1 to M4, M4b,
M5, M6, M7 and M8 (plans `docs/superpowers/plans/2026-11-12-m1-fundament.md`,
`…-m2-wiki.md`, `2026-11-13-m3-nachrichten.md`, `2026-11-13-m4-tickets.md`,
`2026-11-13-m4b-boards-sprints.md`, `2026-11-13-m5-ki-grundlage.md` (its Tasks 1–7; the
rest came after 1.1.0, below),
`2026-11-14-m6-agenten-als-mitarbeiter.md`, `2026-11-14-m7-automatisierung.md`,
`2026-11-15-m8-oeffnung.md`) and M9a (`2026-11-15-m9-produktion.md`, Tasks 1–11 and 5b)
are built and made the never-tagged 1.0.0 (head `9e4b6d2f8a17`, release note
`docs/RELEASE-1.0.0.md`; Jan tags only when the whole app is finished, and the first tag is
`v1.1.0`, final package decision 18); M9b (Tasks 12 to 19, closed by Task 17: docs, Steckbrief, spec,
demo `docs/demo/m9.md`), M10, the calendar (Tasks 1–24, `2026-11-18-m10-kalender.md`,
demo `docs/demo/m10.md`; the M10a, M10b and M10c module reviews and the whole-M10 review,
their fix waves and re-checks done; closed by Task 24: spec, README, Steckbrief) and M11,
Google Drive and mail (Tasks 1–24, `2026-12-03-m11-drive-und-mail.md`, demo
`docs/demo/m11.md`; the M11a, M11b and M11c module reviews and their fix waves done;
closed by Task 24: spec, README, Steckbrief, both release notes) and the final package
(Schlusspaket, `2026-12-17-schlusspaket.md`, Tasks 1–14: demo data loaded from the
administration, the skill library, help texts and the system page, the settings
reference, the documents, the architecture diagrams, deployment proven, the walk
`docs/demo/final.md`, the module review and the whole-app review with their fix waves
and re-checks; closed by Task 14) and the setup wizard (`2026-12-18-einrichtungsassistent.md`,
Tasks 1–7: a fresh installation set up in the browser with a code from the start's
output, closed for good; the backend and UI reviews and their fix waves done; closed by
Task 7: docs, spec 12.8, Steckbrief, both release notes) are built after it and make
**1.1.0**, released on 24 December 2026 (tag `v1.1.0` on `f1d3b02`, note
`docs/RELEASE-1.1.0.md`, head `f9d5b3a7c1e4`, `tests/support/releases.V1_1_0`). The rest of
M5, the audit of the whole app and people's profiles make **1.2.0**, released on
25 December 2026 (tag `v1.2.0` on `4495eff`, note `docs/RELEASE-1.2.0.md`, head
`a4c6e8b0d2f7`, `tests/support/releases.V1_2_0`). The visual wiki editor with formulas, the
wide layout, the search model installed by a button and the review of it all make
**1.3.0**, released on 25 December 2026 (tag `v1.3.0` on `6fc2d11`, no migration, `V1_3_0`). Obsidian, AI members over MCP, the
agent page with new triggers, teams, backup copies in Google Drive, the sidebar, the AI chat
with its locks and the review of it all (`docs/superpowers/reviews/2026-12-26-seit-1.3.0.md`)
make **1.4.0**, released on 26 December 2026 (tag `v1.4.0` on `ee5948a`, head `a7c1e5d9f3b8`,
`V1_4_0`). Whiteboards, the AI chat on from the start with PDF and Office files, agents that
work on their own, wikis AI keeps, the Open Knowledge Format, the demo company with German
skills, the calmer interface and the review of it all
(`docs/superpowers/reviews/2026-12-31-seit-1.4.0.md`) make **1.5.0**, released on
31 December 2026 (tag `v1.5.0` on `3a7cb11`, head `d4b8f2a6c1e3`, `V1_5_0`). Votes, stickers,
pictures and playing frames on whiteboards, and Word and Excel files made by AI, make
**1.6.0**, released on 1 January 2027 (tag `v1.6.0` on `86e92ce`, head `b7d2f4a8c6e1`,
`V1_6_0`). Quick access in the header, the ticket beside the board, cards ordered by hand, the
page tree with moving, templates and watching, and the review of it all
(`docs/superpowers/reviews/2027-01-01-bedienbarkeit-tickets-und-wiki.md`) make
**1.7.0**, released on 2 January 2027 (tag `v1.7.0` on `8816ef0`, head `f6c1b8d3e9a2`,
`V1_7_0`). Nobody but Jan tags. `docs/RELEASE-NEXT.md`
collects what comes after 1.7.0. Tests that judge a migration of M9b to M11 against
the release it was written after name `tests/support/releases.V1_0_0`, never `RELEASED`.
Acceptance (a) of M10 stands against the Google stub until Jan's real-Google check (J6),
M11's against the Drive, Gmail, OAuth, IMAP and SMTP stubs until J1 (both named in the
note as „gegen Stubs belegt, gegen Google offen“, decision 19). After 1.1.0 the rest of
M5 is built (file conversion, embeddings, hybrid search, Docling; plan
`2026-12-18-m5-rest.md`, Tasks 1–13, closed by Task 13: delivery, demo
`docs/demo/m5.md` with both acceptance sentences, spec, Steckbrief, documents; the module
reviews and the audit of the whole app in two rounds with their fixes and re-check:
`docs/superpowers/reviews/2026-12-24-audit-der-app.md`; the `convert` image proven and
measured in the workflow Models). Rules of its first two tasks (Task 1, one converter register under bounds in
`modules/conversion`, built; Docling runs in a role of its own and never registers in
the register, decision 12; Task 2, HTML files as download-only wiki attachments, built:
`wiki/filetypes.HTML` only for UTF-8 text without NUL whose first 1,024 bytes after one
BOM and ASCII white space begin with `<!doctype html`, `<html`, `<head` or `<body`
(any case, the name ended by white space, `>` or `/`) and named `.html`/`.htm`, else
415 `attachment.type_mismatch`; text that does not begin so but holds one of the eight
`_MARKUP` markers (`<html`, `<svg`, `<script`, `<!doctype`, `<?xml`, `<body`, `<head`,
`<iframe`) anywhere in those bytes, and any file that is not UTF-8 without NUL, is 415
`attachment.type_not_allowed` (so XHTML with `<?xml`, a document behind a comment and
UTF-16 or windows-1252 HTML are refused, review RA2-3); the detection is no content
filter: every download's type comes from `filetypes.served_mime` (text with
`charset=utf-8`, the known binary types as they are, HTML and anything else
`application/octet-stream`), never inline but raster images, always `nosniff` and CSP
`sandbox`; `tests/test_attachment_html.py`; F-A confirmed by Jan, 18.12.2026).
Present: identity, groups, spaces, roles, `can()`, audit (M1); the wiki: pages and tree, Markdown and live editor (`collab/`
process, generations), versions, trash, tags, attachments (`HERD_DATA_DIR`), full-text
search, import/export (M2); messaging: event outbox and worker role, channels, direct
messages (2–9 people), threads, mentions, reactions, read state, page threads with a
system timeline, notifications and the activity view, message search, live delivery over
SSE (LISTEN/NOTIFY, several API nodes), audited admin inspection of DMs (M3); tickets:
key `HC-<n>` numbered per org, kinds epic/story/task/bug with a three-level hierarchy,
statuses per space whose category alone drives logic, assignment, list and "my tickets",
board, epic overview, a ticket thread with a system timeline, ticket cards in messages
(client-side, nothing written to channels), page links, tags, search (M4); sprints per
space (at most one active; closing moves the unfinished to the next sprint or the backlog
and keeps a tally), backlog, "my board" across spaces by status category, the board's
daily view grouped by person with what changed status since the last working day (UTC,
Monday to Friday) (M4b); AI connections (OpenAI protocol, `env:`/`enc:` secrets, SSRF
guard, optional egress proxy), model assignment and the derived `ai.use`, usage per
call, AI policy per space and the `no_ai` lock, agents as principals with a run loop in
the worker (M5 Tasks 1–7); agents as colleagues: levels 1–3 and a 22-tool catalog (26 since M10
Task 18, 30 since Task 19, 33 since M11 Task 17, 35 since M11 Task 18, 37 since M11
Task 19) with
per-agent grants, the read and write scope per place, mention/ticket/handover triggers,
one open run per thread, approvals and questions, the run journal with replay after a
lost worker, run view and cancel, page and skill proposals, skills (SKILL.md only),
memory pages per agent and space, personal agents (M6); automations: one-off,
recurring (cron in the automation's time zone), heartbeat and event-rule kinds fired
exactly once by the worker's due loop (no DBOS, spec E10), a log of every term, pausing
and take-over, budgets per org/person/agent and UTC day, the wiki's review interval and
its daily pass (M7); opening over MCP: access tokens (personal and agent, hashed,
shown once) and the right `mcp.use`, the stateless endpoint `/mcp` serving the
catalog's tools within the person's rights, the token's spaces and the AI policy,
external agents with ticket pick-up, external MCP servers with per-tool approval and
fingerprints (write tools level 4, always released), connectors (bearer/header, OAuth
with PKCE; shared or personal), the catalogue (GitHub, GitLab, operator files), a cap
on external calls per run (M8); production (M9a): backup archives (database and files
from one snapshot) with verify, schedule, grandfather-father-son retention, restic
offsite and alerts, restore into an empty installation with a rehearsal; OIDC sign-in
(Google preset, generic providers, linking) with self-registration only through a
provider that vouches for the address and only into an account that waits for an
admin's approval; collab grants instead of the session
cookie; a retention rule for every table; the full chart (HPA, PDB, backup CronJob);
the ASVS 5.0 L2 check; the 200-person load test. Built after v1.0.0 (M9b): maintenance
mode and restore into a running installation from the command line (Task 12); backups
in the administration with the maintenance page (Task 13); attachments in
S3-compatible storage (Task 14: own SigV4 client, copy between storages, backups
through the store); several collab instances, each page bound to one in Postgres, no
Redis (Task 15); optional TOTP for every password account (Task 16: profile setup,
two-step sign-in, recovery codes, admin reset, second factor for new access tokens);
the ASVS gaps J7–J14 (Task 18: idle timeout, own sessions, re-authentication before
linking, write limits, optional virus scan, database TLS, internal token rotation, OAuth
callback per app with `iss`, optional separate database roles). Calendar (M10): calendars per space with their rights and defaults (Task 1); time zones and
RFC 5545 recurrence as pure functions on `python-dateutil` (Task 2); events with
recurrence and private visibility, the window, sight and expansion (Task 3a); changing
and deleting events and series by occurrence, split and rule (Task 3b); the measured
expansion with its two remedies (Task 3c); invitations of people, agents and addresses
with their answers, notifications in the activity view and „Meine Termine“
(`mine=true`) (Task 4); free/busy and the free-slot search, the person's own time
zone in the profile (Task 5); reminders fired by the due loop (Task 6); reading and
writing iCalendar as pure
functions on `icalendar` (Task 7a); importing and exporting `.ics` files (a calendar's
import by UID, read in a child process under limits; one event's and a whole
calendar's export, streamed; private events as busy under a UID made for the reader)
(Task 7b); feeds of a calendar or „Meine Termine“ for other calendar clients, fetched
with HTTP Basic (Task 8a); subscriptions of a space to `.ics` addresses, read-only
calendars the worker's own fetch loop fills as the system (Task 8b); overlays of ticket due dates, sprints and
automation terms, stored nowhere (Task 9); the calendar page with month, week, day and
agenda views, the calendar list and live refresh (Task 10); the event dialog with the
series editor, attendees and answers, also in the activity view (Task 11); a purpose on connectors and OAuth apps, so
calendar accesses reuse M8's without AI rights (Task 13a); the sync core of linked
calendars, mirrored into `external` calendars by a worker loop, against a provider in
memory (Task 13b); a person's accounts, links and conflicts and their administration
through the API, without a UI (Task 13c); Google Calendar (Task 14) and CalDAV (Task 15) as providers; mirror copies of one's events into a linked calendar and invitations sent by Google (Task 16); the calendar UI for accounts, links, conflicts and their administration (Task 17). Agents read calendars (Task 18): `list_calendars`, `list_events`, `read_event`,
`find_free_time` (level 1); over `/mcp` the first three, read only (Task 20). Agents
propose and write events (Task 19): `propose_event` (level 2), `create_event`,
`update_event` (level 3), `invite_external` (level 4, always released). Agents read
Drive (M11 Task 17): `list_drive_links`, `search_drive`, `read_drive_file` (level 1);
agents read the asker's own mailbox (M11 Task 18): `search_mail`, `read_mail`
(level 1); agents draft mail and send it after release (M11 Task 19): `draft_mail`
(level 2), `send_mail` (level 4, always released); agents read converted files (M5
rest Task 5): `read_attachment` (level 1, also over `/mcp`); whiteboards
(`list_boards`, `read_board`, `suggest_board_notes`) and the two that make files (`create_document`,
`create_spreadsheet`) make the catalog 49 tools.
The semantic index (M5 rest Task 11): pages, tickets and converted files embedded with
a local model into pgvector chunks, kept current by the worker. The search (M5 rest Task
12) combines full text and that index, for people, agents and `/mcp`; without a model or
a ready index it is full text as before. PDF, DOCX, XLSX and PPTX attachments become
Markdown in the worker, more thoroughly (scans, tables of PDFs) in the optional role
`convert` (M5 rest Task 8: Docling and Tesseract, an image
of its own, off by default).
Documents in two languages (plan `2026-12-18-zweisprachige-doku.md`): English is the
default (`README.md`, `docs/*.md` with English names, the chart's `README.md`), each with
a German copy (`README.de.md`, `docs/de/*.md`, the chart's `README.de.md`) linked by a
switch line under the title; `tests/test_doc_languages.PAIRS` names every pair (a new
document adds its pair, both switch lines and both into `test_doc_links`). Below, a
document is named by its German file name where its German headings are meant: the
English copy is `PAIRS`' key (`docs/KALENDER.md` → `docs/CALENDAR.md` and
`docs/de/KALENDER.md`). A change of behaviour changes both copies. The documents are
also a website (GitHub Pages, English at the root, German under `/de/`): `docs/site/build.py`
(`SECTIONS`, one slug per pair, held to `PAIRS` by `tests/test_doc_site.py`; links between
pages become slugs, links into the other language the other site, anything else a GitHub
address) builds it with MkDocs Material from `docs/site/requirements.txt` (hashes;
`requirements.in` names the one top package), run by `.github/workflows/pages.yml` (a pull
request builds only, `main` publishes). A new document adds its `Page` there.
Operations: `README.md` (what the app does first, by area, then a trial on one's own
computer, the installation paths, first steps, releases, the documents, the architecture;
Jan, 24 Dec 2026), `docs/DEVELOPMENT.md`/`docs/de/ENTWICKLUNG.md` (running from a checkout,
demo data, trying AI with the stub, the check commands; moved out of the README),
`docs/INSTALLATION.md` (a trial on one's own computer with the Compose reference,
a Docker manager, Compose and Helm compared, the Docker manager and Compose guides; Helm in
`deploy/helm/to-herd-cats-ai/README.md`), `docs/BETRIEB.md` (Betriebshinweise and
Freigaben und Updates, moved out of the README), `docs/KONFIGURATION.md` (one row per
setting, `| \`HERD_NAME\` | Standard | gelesen von | Wirkung | Compose | Chart |
Docker-Server |`, under one heading per area whose anchor Task 8's help links and
`/admin/system` name; `tests/test_settings_doc.py` holds it to `Settings`,
`FILE_SECRETS`, the names collab, the stack, launch, demo, Compose and the chart read,
their defaults and bounds and the three columns: a new setting adds its row),
`docs/BENUTZUNG.md` (a short guide for people, one paragraph and a link per area;
`tests/test_doc_links.py` checks every relative link and anchor of the README, `docs/`
and the two deploy READMEs),
`docs/STECKBRIEF.md` (update its measurements each milestone), `docs/WIKI.md` (wiki use
and reverse-proxy operation), `docs/NACHRICHTEN.md` (messaging use, worker/outbox, SSE
behind a proxy), `docs/TICKETS.md` (ticket use and operation, sprints and the new
boards), `docs/KALENDER.md` (calendars, one file in three parts by reader: „Für
Personen“ and „Für die Verwaltung“ in plain language, without file names or code
identifiers but for a „Für Entwickler“ line; „Betrieb“ with settings, the worker's
loops and their connections, metrics, alerts and what M10 leaves out; then
„Nachschlagen: die Regeln im Einzelnen“, the rules with routes and codes that other
documents link to: keep its headings, their anchors are linked, and exactly one
heading „Betrieb“),
`docs/KI.md` (connections, keys, egress, assignment, usage, policy, the stub),
`docs/AGENTEN.md` (agents and automations: use, admin, worker runs and the due loop,
limits, metrics and alerts), `docs/MCP.md` (tokens, `/mcp` with Claude Code and Codex,
external agents, servers, connectors, catalogue, operation, metrics and alerts),
`docs/DRIVE.md` (Google Drive: connections per person and per space, states, the
switch, the administration, Drive apps, links of pages, tickets and spaces, browsing
folders and accounts, the search, taking a file over as a page, where each is found in
the interface, operation),
`docs/MAIL.md` (mailboxes: IMAP and Gmail per person and per space, check, states,
the switch, the administration, the inbox, drafts and sending, taking mail over into
tickets and threads, the intake of team mailboxes, where each is found in the
interface, operation, limits),
`docs/architecture/` (final package Task 10: seven diagrams, one set labelled in English
(Jan, 18 Dec 2026; `docs/de/architektur/README.md` describes them in German),
`src/<name>.json` for
Archify at commit `694919b8b402137380e97b4f65f0f9ae244cf622`, used from a clone outside
the repository, never a dependency; the light SVG from `export-svg.mjs` and a Chromium
PNG ≤ 1,600 px wide, no HTML kept; how in its `README.md`; each source cites the files
it draws from and the revision they were checked at; `tests/test_architecture_diagrams.py`
holds every SVG inert (no script, foreignObject, event attribute, outside address or
`@import`; Archify's and the font's licence notices in `<metadata>` and comments
excepted) and each diagram shown with alternative text; a change of what a diagram
draws is drawn again and its PNG looked at),
`docs/OBSIDIAN.md` (vaults: import, export, the plugin, the switch),
`docs/WHITEBOARDS.md` (whiteboards for people, for AI members, the switch),
`docs/SICHERUNG.md` (backup, restore, retention), `docs/DOCKER-SERVER.md` (install on a
server with Docker, through a hosting provider's Docker manager or the command line;
it names no provider (Jan, 24 Dec 2026), the simplest path: `DOMAIN`, then the setup wizard with the code from
the container `app`'s log; `ADMIN_*` the second way), `docs/ANMELDUNG.md` („Die erste
Person“: the wizard, the environment, a backup; when the wizard is open and closed for
good; password and OIDC sign-in, approval), `docs/SICHERHEIT.md` (ASVS rows;
`tests/test_security_doc.py`; „Einrichtung“: the code in the output as the one reasoned
exception to no secrets in logs),
`docs/GOOGLE.md` (the one Google Cloud project for sign-in, calendar, Drive and Gmail:
APIs, consent screen, client, each app's callback, restricted scopes),
`docs/ADMINISTRATION.md`/`docs/de/VERWALTUNG.md` (setting the app up for a team, area by
area of the administration, with tour pictures),
`docs/RELEASE-<version>.md` (release notes, linked from the README; `docs/RELEASE-NEXT.md`
collects what comes after the last one, task by task, until the next tag;
`docs/RELEASE-1.1.0.md` is the note of the first published release, M9b, M10, M11,
the final package and the setup wizard; `docs/RELEASE-1.7.0.md` the newest;
`tests/test_security_doc.py` holds the newest note to the ASVS counts).
Demos per milestone in `docs/demo/m*.md` (each executed and logged); the walk through
the whole app with the demo data in `docs/demo/final.md` (final package Task 12: its
findings table, the Clara read probe). The tour in pictures (`docs/TOUR.md`,
`docs/de/RUNDGANG.md`): `e2e/walk/tour.mjs` (`npm run tour`, `HERD_WALK_LANG` en|de,
`HERD_WALK_PASSWORD` from the environment only) sets up a fresh installation through
the wizard, loads the demo in that language and takes 65 stations as
`e2e/tour-screens/<lang>/NN-<name>.png` (ignored; same names in both languages, the run
fails on any finding); `node e2e/scripts/tour-images.mjs` turns them into
`docs/images/tour/<lang>/NN-<name>.webp` (≤ 1,440 px, Chromium's encoder), which
README, USAGE/BENUTZUNG, both tours, every topic document (a picture or two
before its first section) and the short tour `docs/FEATURES.md`/`docs/de/FUNKTIONEN.md`
(the app at a glance) show. A changed view is photographed again in
both languages. The interface review against unslop (CC BY 4.0) is
`docs/superpowers/reviews/2026-12-18-unslop.md`; counts in the sidebar use
`features/shared/CountBadge`.

## Stack (present)

- Backend: Python 3.13, FastAPI, SQLAlchemy 2 async + asyncpg, Alembic, Pydantic v2,
  PostgreSQL only. Tooling: `uv`, `ruff`, `mypy` (strict), `pytest`.
- Frontend (`frontend/`): React 19, TypeScript strict, Vite, Tailwind 4, shadcn/ui
  (Radix), TanStack Router (code-based routes in `src/app/router`; the administration
  in `adminRoutes.tsx`, its AI, MCP, agent and skill pages in `adminAiRoutes.tsx`, both
  under `adminBase.ts`'s `/admin`) and Query, i18next,
  react-hook-form + zod (schemas derived from `openapi.json`), next-themes. Tooling:
  `npm`, `oxlint`, `prettier`, `vitest` + Testing Library. Wiki view: react-markdown +
  remark-gfm (never rehype-raw); live editor: Tiptap 3, Yjs, `@hocuspocus/provider`.
  The visual (live) editor is the wiki's ordinary one (Jan, 25 Dec 2026): „Bearbeiten“
  and a new page open `?view=live`; the Markdown editor is „Als Markdown bearbeiten“
  (`?view=edit`) in „Weitere Aktionen“, and offered wherever the visual one cannot open a
  page or finds no connection within `collab/unreachableAfter.ts`. Its toolbar inserts
  tables, links, images and files (`wiki/collab/insert/`, also pasted and dropped ones);
  every action of it calls `markInput(editor)` first, else the load guard drops the
  change; no extension that may change the document is configured in the browser alone.
  Text the server never confirmed is offered whatever ends the document
  (`useLiveSession.keepUnconfirmed`), so an open editor stays mounted through failed
  refetches (`PageScreen`, `WikiLayout`). Its tools stand in the sticky
  `collab/EditorBar` (no ancestor below `main` may clip). Heading ids and the contents
  list come from `wiki/headings.ts` alone. e2e `visual-editor-long.spec.mjs`.
  Formulas (plan `2026-12-25-formeln-im-wiki.md`): `` $`x`$ `` and ```` ```math ````
  only, never `$x$`; one rule `wiki/formula/find.ts` for the page (`remarkFormulas`) and
  the editor, whose document keeps text and code (`insert/formulaView.ts` draws by
  decorations, no node of its own); KaTeX is loaded on demand by `formula/render.ts`
  alone (`trust` off; `formula/limits.ts`: definitions refused in KaTeX's macro table, depth
  and elements judged before any DOM, a budget per page; `turns.ts`), nothing painted
  over the page around it and no sign cut (`wiki-prose.css`, e2e); pasted HTML goes through `insert/pastedHtml.ts` (a copied
  formula by its `data-latex`), never through the shared schema; its fonts stay files (`vite.config.ts`, CSP). e2e
  `formulas.spec.mjs`; run by path (`tests/formulas.spec.mjs`).
  e2e `visual-editor.spec.mjs`; `docker-server-smoke.sh` opens a page live through
  Traefik.
  Shared rules (audit 5): a form saves at the version its input was made at, never at
  the live query's current one (else another person's change is overwritten unseen);
  only after a 409 (`shared/forms.isConflict`) at the current one. A dialog of a row
  uses `shared/opened.useOpenedRow(row, bodyOf, together)`: it sends only what differs
  from the row as opened (`together`: fields that go as one; a typed secret goes with
  its address, never to one set elsewhere meanwhile) and after the reload names what
  somebody else changed (`shared/ChangedMeanwhile`); one value saves at
  `useTypedVersion(opened, live, error)` (a told conflict covers only the row it was told
  about; a change after it is a conflict again, audit 9), a set applies its ticks to the
  stored one (`withTicks`). The AI assignments are read as one (`useAssignments`: the
  version before all groups) and follow what is stored until touched (AU9-1). A new
  dialog of a row adds a case to `test/openedForms.tsx`, one with a secret to
  `shared/openedSecrets.test.tsx`. A list whose further page fails keeps what it shows
  and retries that page: every infinite query spreads `lib/paging.pageFailure(query)`
  (`usePaged` does; the calendars' `useLoaded` and the search keep `isError` for any
  failure, their pages keep what they hold), and `states.LoadMore` (its
  `error` is required) or the one-line `MoreFailed` says `moreError`; cases in
  `shared/furtherPage.test.tsx`. Copying goes through
  `lib/clipboard.copyText` (false without https or when refused: say so and show the
  text). A box that may scroll sideways is `shared/scrollable`'s `ScrollablePre` or
  `ScrollableTable` (a tab stop only while wider than its box). An image of another
  origin is `wiki/PageImage`'s words with a link, never loaded (the CSP). Work that goes on
  by itself (waiting or queued uploads) ends with the person who began it: it takes
  `lib/signedIn.whileSignedIn()` at its start; `lib/rateLimit.onceAdmitted` does, and asks
  the server who is signed in before it sends again.
  The tabs of a browser share one session: a sign-out or another person is announced to them
  (`lib/otherTabs`), each follows as if it had happened there (`auth/watch.followSignIn`), and
  until it did `lib/api` sends no write but a sign-in (`auth.person_changed`). The same person
  back after her session ended keeps her page and its text (`back`); a tab where somebody chose
  to stay is left without asking once another person comes. A session that
  ended by itself is not announced. e2e `other-tab.spec.mjs`.
- Sidebar (`frontend/src/app/shell`, spec `2026-12-25-seitenleiste-und-bedienbarkeit-design.md`):
  activity fixed at the top, then groups that fold (`groups/NavGroup`, its
  entries in `parts`, an optional subheading each); the memory (`groups/memory.ts`, ids
  only, localStorage `herd.sidebar:<person>`) keeps the person's own choices, else the
  three groups used last are open. A folded group still shows the page one is on and what
  waits; what waits is never cut. Within `/admin` the sidebar is `SidebarAdmin`'s; a new
  admin page goes into `nav.ts` under one of `ADMIN_THEMES`.
- Quick access (spec `2027-01-01-schnellzugriff-design.md`; migration `c2f6a9d4e8b1`, no
  setting): the header (`AppShell`) holds the search (`search/SearchButton`), „Neu“ and the star
  (`features/quick`). A new kind of thing people make goes into `quick/NewMenu`. Favourites are
  the person's alone (`modules/favorites`, no audit, no event) and name only what she reads as a
  member now; recently opened pages and tickets are ids in the browser (`quick/recent.ts`),
  never sent but to ask their titles (`GET /api/quick-access`).
- Plain use (review `docs/superpowers/reviews/2026-12-25-bedienbarkeit.md`): tabs are
  `shared/TabRow`, few of them, related pages in a second row (`SpaceTabs`,
  `AiAdminTabs`); the worker is the „Hintergrunddienst“, offsite the „Zweiter Ort“, and a
  `HERD_*` name stands only where the reader must set it (`locales/plainWords.test.ts`);
  the audit log shows no ids but in the cell's title, and names every target and detail
  (`features/admin/audit/names.ts`) and every fixed value (`values.ts`, `audit.words.*`),
  objects as "name: value" lists, never JSON (`tests/test_audit_value_names.py`: a new enum
  member needs its word); a way that is switched off is told only to who can switch it on.
  `/team` is named „Personen“/“People”, a space of kind `team` „Nur für Mitglieder“ (a „Team“
  is only a `user_group` with `is_team`). An AI that works here is an „Agent“/“agent”
  everywhere, never „KI-Mitarbeiter“/“AI member”; the product term „KI-Chat“ stays. `components/ui/dropdown-menu.tsx` alone sets a
  menu's width. `MessageList` scrolls within its own list, never the window. The page menu
  offers „Eigenschaften“ only where a page has properties. What a module keeps in the tab's
  memory of a person's writing registers `lib/signedIn.forgetWithPerson`. A space's name in a
  list or select is `features/spaces/useSpaceName` (one's own is „Mein Bereich“).
- Interface rules taken from Astryx (review and spec `2026-12-26-oberflaeche-mit-astryx*.md`;
  rules only: its library and code are not used, a change of the component library is
  Jan's to decide):
  - A button of an icon alone needs an `aria-label` and gets its hint from it
    (`data-slot="hint"`, hidden from assistive technology); never a `title` beside it. Not a dialog's X: it is
    often focused first, and Escape would close the hint in place of the dialog.
  - `lib/notify.notify` tells a success one would not see otherwise, never what the page
    shows anyway nor an error of a form; what can be taken back goes through
    `lib/undo.notifyWithUndo` (a refused undo is a lasting notice).
  - Times are `shared/When` (in a sentence `useWhen`), days `shared/dayLabel`; deadlines,
    expiry, audit, backups, conflicts and technical logs keep date and time.
  - An empty list is `EmptyState` with an icon of its kind, without a second create button;
    one empty only through a search or filter is `shared/FilteredEmpty`. A page below another
    has `shared/Breadcrumbs`, a long one `shared/PageSections`.
  - Actions one seldom needs go into a menu named „Weitere Aktionen für …“ (`UserActions`,
    `drive/links/LinkMenu`), never a row of text buttons; a button beside a field is
    `outline`, `ghost` only for cancelling and for icons.
  - A message's author is `messaging/conversation/AuthorPicture` (`author.photo_tag`, only
    for who may read `directory.read`, and one's own). Text cut from a page or message is
    `search/snippet.plainSnippet`, which also mends what the cut left of a mention or link (on the
    server `messaging/snippets.start_of` never cuts within one). A release names what it is about in words
    (`approvals/ApprovalWords`), never the call's arguments.
- Calm views (review `2026-12-26-oberflaeche-eigene-bauteile.md`; Jan, 26 Dec 2026: our own
  components, improved by methods like unslop, no Astryx):
  - One filled button per view, the main action; everything else `outline`, `ghost` or in a
    menu (`welcome/StepCard` fills only the next open step).
  - A space's header holds one button and `wiki/transfer/SpaceMenu` („Aktionen für diesen
    Bereich“: export, import, Obsidian, trash); a new space action goes there.
  - A mark says a deviation: `tickets/parts.PriorityMark` shows nothing for `normal`; a
    list names the space only where it mixes spaces; `runs/RunHeader` names stop reason,
    attempts, cached tokens and handovers only where they differ from an ordinary run.
  - A field's action is an icon button on its label line (`tickets/FieldRow` `action`).
    Unread is a dot plus medium weight. The composer's key hint shows only with focus within.
- Finding and making things where one is (review `2027-01-01-bedienbarkeit-tickets-und-wiki.md`):
  a text filter that stands in the address is `tickets/useTextFilter`; a new ticket starts with
  what the view shows (`board/place.placeOf` → `CreateTicketDialog` `place`), and one a filter may
  hide is named with the way to it. A link to copy goes through `shared/copyLink` (a page by
  `/go/page/<id>`, which holds when it moves). What a browser remembers of a person's use
  (`lastSpace`, `useFolding`) is ids only, under her id. Every created ticket takes its sprint's
  lock before its parent's. Other products are never named in app, code or documents.
- Page tree (spec `2027-01-01-seitenbaum-design.md`; migration `e4a8c2f6b1d7`, no setting):
  dragging lives in `wiki/move/` (`treeDrop.ts` pure, the server's own move, the dialog stays the
  way for keyboard and touch). A template is a page with `is_template`; only
  `wiki/templates.py` copies one (its text and properties, its AI lock too). Watching is
  `modules/page_watch` (the person's alone, no audit), told through `page.changed` with reason
  `page_watch` and target `notification.page_id`: one unread entry a page, members only, never
  one's own change (migration `f6c1b8d3e9a2`: the entry keeps its own author, `notification.author_*`,
  dated by its cause). Undoing a move holds for that move's version only; an AI lock it brought
  stays. Limits of favourites and watches count only what is readable now. e2e `page-tree.spec.mjs`.
- A view of one space lives under `/spaces/$spaceId/…` below its tabs (`WikiLayout`), its
  calendar too (`spaceCalendarRoute`; `/calendar?space=` only leads there): a tab never
  leads to a page without the tabs.
- Widths (`frontend`): `AppShell` caps `main` at 160rem only; a page never sets a narrower
  cap on itself, only on running text (`max-w-3xl`/`4xl`, Markdown blocks 52rem in
  `wiki-prose.css`). Lists of cards use `card-grid` (`--card-min`), a page's sections
  `section-grid`, boxes of very different heights `section-columns` (CSS columns ≥ 28rem, no
  box torn; `src/index.css`); the profile's boxes are `features/shared/ProfileSection`. Board
  columns share the width (`flex-1 basis-0`, a minimum, never a fixed width). `e2e/tests/wide.spec.mjs` holds
  views to 1536, 1920 and 2560 px (add a page there), `narrow.spec.mjs` to 390 px.
- Messaging: outbox in `core/outbox.py` (`emit()` in the changing transaction, ids
  only), dispatcher and role `worker` in `app/worker/`, handlers per module
  (`modules/messaging/handlers.py`), live hub `modules/messaging/live.py` (asyncpg
  LISTEN via `core/listen.py`, SSE `GET /api/stream`); frontend one `EventSource` per
  tab (`src/lib/live.ts`), events only invalidate TanStack Query keys.
- Tickets: module `modules/tickets` (statuses, hierarchy, assignment, links, tagging,
  views for board/epics/counts, search part; `base.py` holds what its services share;
  M4b: `sprints.py`, `my_board.py`, `daily.py` with their repositories, routers and
  schemas; `work_item.status_changed_at` is set by a trigger),
  thread kind `thread_ticket` in `modules/messaging`, handlers `ticket_timeline` and
  `notify_on_ticket`; the key prefix is the constant `KEY_PREFIX` (`tickets/models.py`)
  and `TICKET_PREFIX` (`frontend/src/features/tickets/refs.ts`). Frontend
  `features/tickets` (board with `@dnd-kit/core`, no sortable; `sprints/`, `my-board/`,
  `daily/`); what to offer comes from `ticketAbilities(my_role)`. Sprint events go live
  as one SSE name, `sprint.changed` (`space_id`, `sprint_id`).
  The board's order by hand (spec `2027-01-01-ticket-neben-dem-board-design.md`; migration
  `d9b3e7f1a5c4`) is `ticket_place`, never the ticket's row: a place counts only while its
  `since` equals `status_changed_at`, so no path that changes a status clears it. A card opens
  its ticket beside the board (`board/beside.ts`, from 1,280 px; the same `TicketView`); text
  begun in a ticket registers with `useDraftGuard`.
- Calendars (M10, `modules/calendars`): every calendar belongs to a space (`calendar`,
  at most 20 not archived per space, 409 `calendar.limit`; archived = 404 for
  everyone and emptied at once, `archiving.archive_calendar` → `emptying.empty_calendar`,
  review M10c-C-2/C-3), rights `calendar.read` (viewer), `calendar.write` (editor),
  `calendar.moderate` (moderator), `calendar.manage` (admins) and the derived
  `calendar.sync` and `calendar.feed` (active non-guests while
  `calendar_setting.sync_enabled` resp. `feeds_enabled` is on, `calendars/standing.py`;
  `PUT /api/admin/calendar-settings`, a switch left out stays, audited). Defaults (one
  in the own personal space, one in „Allgemein“) are made by the first list call of a
  person acting for herself (`calendars/defaults.py`, space row lock plus a partial
  unique index); they have no stored name (`name` null, the frontend words them:
  `features/calendars/name.ts`), count toward the 20 and are never archived (409
  `calendar.default_kept`). Calendar lists filter with `access.member_space_ids`
  (`visible_space_ids` without the admin branch, C1): an admin reaches another team or
  personal space's calendars only by naming the space (`access.require`, audited),
  never in her own lists. The calendar routers include `auth/write_limits.COUNTED`
  (the admin switch, a setting, is exempt in `tests/test_write_limit_routes.py`); a new
  calendar content route does too.
- AI (`modules/ai`): connections (`provider.py` makes the provider calls, through
  `core/egress.py` or `HERD_AI_EGRESS_PROXY`), secrets (`core/secrets.py`: `env:HERD_AI_*`
  or `enc:` under `HERD_SECRET_KEY`; `scripts/rotate_secrets.py`), assignments and the
  derived `ai.use`, usage per call (`usage_record`), policy (`policy.py`,
  `policy_filters.py`: what AI may read, filtered in SQL with the rights), budgets
  (`budgets.py` checks before every model call, `budget_repository.py` sums the UTC
  day's usage). A change of a connection's `base_url` to another origin
  (`origins.same_origin`) names its key again in the same change, `env:` or none too
  (422 `ai.connection_secret_required`, audit AU7-7); a path on the same origin keeps it.
  The connection dialog offers `extra_body.reasoning_effort` as „Denkaufwand“
  (`connections/form.REASONING_EFFORTS`: none, low, medium, high, or the provider's
  default; other `extra_body` keys kept as stored, `extraBodyOf` sorts the keys):
  `gpt-6-luna` calls tools over Chat Completions only with `none`, which
  `ai/tool_effort.for_tools` adds to a call with tools where the connection sets none.
  What went wrong with a model call is one word, `runtime/faults.Fault` (`fault_of` reads
  the error body only to choose it): the connection's test (which has the model call a
  tool, `provider.check`), a run's stop `detail` and the notice's `stop_detail`; the
  frontend words each (`agents.stop.because`, `ai.check`). Every Compose file maps
  `host.docker.internal` to the host (`extra_hosts: host-gateway`) for a model server
  there (Ollama, LM Studio; `docs/AI.md` „Connecting a language model“).
- Agents (`modules/agents`): agents and personal agents, the read and write scope per
  place (`scope.py`), triggers and places (`triggers.py`, `place.py`), runs (`runs.py`,
  `executor.py`, `step_host.py`, journal `journal.py`, cancel and waiting
  `control.py`), the tool catalog (`toolbox/catalog.py` joins `catalog_reading.py` and
  `catalog_acting.py`, `catalog_boards.py`, `catalog_automating.py`, in the order offered) and tools (`toolbox/`, grants `grants.py`), approvals
  and questions (`approvals/`), memory (`memory.py`), run view (`run_view.py`), gauges
  (`gauge_repository.py`); a step's checks (`step_checks.py`), a provider-reading
  tool's call in two transactions around the provider (`outside_step.py`, M11 Task 17;
  what it shares with `external_step.py` in `step_two_phase.py`) and an external tool's
  call in two transactions around the send (`external_step.py`, metric and cap:
  `external_metrics.py`, `external_repository.py`); external agents (`agent.kind`,
  no runs). A model's repeated call ids are made distinct within an answer
  (`runtime/call_ids.distinct`); one release runs one call: a settled one answers
  `gate.USED`, but a reading call may be asked again after a lost worker (`repeats`);
  a call refused before the gate or a run ended first settles its release `stale`
  (`gate.settle_ended`); a model call whose run was cancelled meanwhile is still booked
  (`step_host._book`); `GET /api/approvals` is empty without `ai.use` or `agent.manage`
  (audit AU4-1..3, AU2-3). The worker's run loop is `app/worker/runs.py` (claims with
  `SKIP LOCKED` and a lease, renewed every third).
- Setting agents up (design `2026-12-25-agenten-einrichten-design.md`; migration
  `d3b7f1a5c9e2`): the create dialog asks name, description and status only; everything
  else is a section of the agent's page (`features/agents/setup/`, the same for
  organisation, personal and external agents), each saved at the version it was opened at.
  `agent.reads_open_spaces` off: open spaces only as a member; asked in
  `AgentRepository.roles` alone, never restated. Event rules also hear `page.changed`
  (`wiki/events.py`: published pages only, no import), `calendar.changed` (from
  `calendar_event.created|updated`; never private ones) and `mail.received` (the intake,
  the ticket's id only; a personal mailbox never triggers anything, J3). A rule stands in
  its owner's DM only with `watch_space_id`, elsewhere only without. `COLLECTED` kinds
  always wait a quiet time and come in turns: a run is told of the objects waiting longest
  (`MAX_OBJECTS`, files 4: `A_TURN`; pages 4 too for the agent that keeps the watched wiki), takes their events alone, the rule is due again while others
  wait. A new kind goes into `EventType`, `SOURCES`, `event_sight`,
  `event_repository` and the form's `eventForm.ts`. Only a STARTED term takes a rule's waiting
  events (`Fired.again`); a skipped one leaves them and looks again after a quiet time (budget:
  the next UTC day), the same skip in a row logged once; at most `event_models.MAX_WAITING`
  wait, 7 days (`upkeep_repository.delete_waiting_too_long`). `firing.fire_next` handles one
  automation a transaction; a rule looked at and still held up counts toward `due.BATCH`. The owner is told of every pause;
  `standing.lost_by_agent` words "the agent no longer reads the space". The spaces a rule in
  one's own DM may watch: `automations/watchable.py`. `activity_repository.ActivityEntry` is
  built positionally: new fields go last. On the agent's page `useSectionDraft.sent()` keeps
  what was typed during a save: never clear a draft unconditionally on success.
- Agents on their own (design `2026-12-30-agenten-selbststaendig-design.md`; migrations
  `b2e6d4f8a1c7`, `c9e3f7a1d5b2`): `agent.autonomous` (off) lifts only what
  `toolbox/policy.watched` adds (event rule, outside mark); external tools, a floor or entry
  `confirm`, the personal mark, rights, policy, budgets and depth stay. A personal agent goes
  above level 2 or autonomous by its owner alone; an admin then loosens no tool entry and
  changes no instructions or skills (`personal.check_*`). `create_page`
  (level 3) only where the space is `direct`. `message.posted` (from `message.created`, people
  in channels only, never one that mentions the rule's agent) and `read_channel`; a rule never
  hears what its own runs wrote. `create_automation` (always released) and `list_automations`
  only alone with the person, never in an automation's run; the card names the zone that will
  apply (`automation_tools.zone_of`, a subject of the release). `automations/times.py` tells a run
  the time and its last pass (`Asked.time`). Mail without a card: `mailbox.agents_send`
  (`outside_sending.on_its_own`), only the agent's own untouched draft for the same person and <
  `SAME_RECIPIENT` mails of agents a day and address; `ReadMail.automatic` wakes no rule (two
  machines never answer each other). The templates are the frontend's `automations/presets.ts`.
- Automations (`modules/automations`): terms and schedules (`term.py`, `terms.py`,
  `schedule.py`, `heartbeat_terms.py`), firing one term (`firing.py`, `runs.py`),
  heartbeats, event rules (`event_rules.py`, handler in `handlers.py`), pausing and
  take-over (`pausing.py`, `takeover.py`, `standing.py`), `sight.py` (who sees one),
  gauges and retention SQL (`metrics.py`, `upkeep_repository.py`). The due loop is
  `app/worker/due.py` (`SKIP LOCKED`, one transaction per term, unique
  `(automation_id, due_at)`; it also runs calendar reminders, `worker/calendar_due.py`,
  the wiki's review pass, `modules/wiki/review_pass.py`, the log's retention,
  `mcp_call`'s after 90 days and reminder notifications' 30 days after their
  occurrence (`calendars/reminder_upkeep.py`); the cleanup steps and their periods are
  `worker/due_cleanup.py`, `DueCleanup`, a base of `DueLoop`, review M11c RM11C-5;
  each part runs whatever the others did, a failure logged `due.cleanup_part_failed`
  with the part and raised after the rest, review G3-2; buried files go in a task of
  their own beside the round, `files_loop` → `remove_buried_files`: `FILES_BATCH` 100,
  `FILES_SECONDS` 30 a pass, maintenance, stop and the time asked before each file, so
  a slow store holds up no term and a replace no longer meets a cleanup, audit AU3-1/2;
  each part describes itself in its own module, `due.py`'s
  docstring only names them). Time comes from
  `core/clock.py`. Frontend `features/automations`.
- Calendar time (M10 Task 2, `modules/calendars`, pure): `zones.py` (IANA names only;
  `localise` moves a gap's wall time on by the gap and takes the first of a doubled
  one), `recurrence_rule.py` (the RRULE subset: `DAILY` up, `COUNT` ≤ 5,000, ASCII
  digits, codes `event.rrule_invalid`/`event.rrule_unsupported`, UNTIL outside
  1900–2399 `event.time_out_of_range`; the canonical text reads back as itself),
  `recurrence_series.py` (`Series`, `Occurrence`, `bounded`), `recurrence.py` (series
  and occurrences), `recurrence_scan.py` (the rule's matches: the only code that imports
  `python-dateutil`, `tests/test_calendar_imports.py` scans `app` and `scripts`;
  `recurrence_jump.py` may too). A `Series` is wall times in its zone (start,
  RDATE, EXDATE, RECURRENCE-ID; all-day: 00:00 UTC, no zone); DTSTART is always the
  first occurrence; series lie in 1900–2399 and `dateutil` runs 7,600 years ahead so its
  scan ends at our 2399 (a weekly rule's week holding 31 December 2399 breaks its scan
  in its year 10000: that week is scanned again 7,200 years ahead); an endless rule jumps whole periods to the window
  (`recurrence_jump.jump`). Where `dateutil` departs from RFC 5545 our layer corrects it
  (BYDAY mixing plain and numbered days is one list; a weekly BYSETPOS counts in the
  whole first week); `test_calendar_recurrence_oracle.py` compares with a brute-force
  RFC expander that does not use `dateutil`. Two occurrences at one instant show once
  (the earlier id); a gap occurrence's id is the rule's wall time
  (`recurrence_id_at` maps an instant back). Every write path calls `check_series`
  (refuses a rule that never matches).
- iCalendar (M10 Task 7a, `modules/calendars/ical`, pure): the only code that imports
  `icalendar`, pinned to 7.3.x (`tests/test_calendar_imports.py`; the inner names it
  uses: `tests/test_ical_library.py`). `reading.parse(data, default_zone=, limit=)` →
  `Parsed(events, problems)` is lenient and never raises for the file's sake (a last
  guard per event: `ical.event_unreadable`): odd forms (UNTIL as a date or local time,
  an all-day UNTIL instant read on its UTC day, EXDATE as a date or in another zone,
  an instant naming an occurrence in a gap) become the series' wall times (`times.py`),
  and whatever it leaves out counts once per event by an `ical.*` code
  (`problems.CODES`; a `SeriesInvalid` code maps through `problems.FROM_SERIES`). Cost
  is work: the work of one parse is charged where it is done, by counted operations,
  never the clock (`ical/budget.py`, `calendars/recurrence_cost.py`: a definition's
  size and each `Definition.offset_at` by its ruled observances and rule lists, names
  looked up, zone comparisons and rankings, rule checks and `recurrence_ids` passes by
  the periods `dateutil` scans; beyond `WORK_LIMIT` the rest is `ical.over_budget`).
  Where work is done inside C calls or Python loops without calls, a structural cap
  bounds it: a TZID ≤ 255 characters and ≤ 8 parts (`ical.time_zone_too_large`, like a
  VTIMEZONE beyond `vtimezone.MAX_*`: 1,000 observances, 20 ruled, 5,000 onsets, rule
  lists of 3 months, 3 weekdays, 10 days of the month), ≤ 1,000 RDATEs and ≤ 1,000
  overrides per series (`ical.over_limit`), lines in one flat pass (nesting ≤ 6), a
  component's properties indexed by name. `tests/test_ical_hostile.py` reads 21
  hostile shapes at 5 MiB within 15 million Python calls each (`HERD_TEST_ICAL_WALL=1`
  also times them). An import (Task 7b) parses in a child process under a CPU-time and
  address-space rlimit besides (`calendars/ical_bounded.py`, next bullet);
  subscriptions (Task 8b) do the same in the worker. `writing.calendar_ics(…, name=, now=)`
  (streamed) and `event_ics(event, now=)` write only the RFC's forms: TZID plus one
  VTIMEZONE per zone covering 1900–2399, every change `tzdata` has as onsets and yearly
  rules for today's changes (`vtimezone_out.py`; only `UTC` as `…Z`), DURATION in
  exact hours where a DTEND would land in a doubled hour, TRANSP always, a parameter
  that holds a backslash quoted (quoted parameters are read verbatim, RFC 6868 carets).
  A redacted series or override (`ExportEvent.redacted`, `ExportOverride.redacted`)
  carries only its times, TRANSP, `CLASS:PRIVATE`, `STATUS:CONFIRMED`/`CANCELLED` and
  `now` as DTSTAMP; a visible override carries `ExportOverride.stamp` (its own last
  change) or the series'. A redacted series is written under `ExportEvent.opaque_uid`
  (required), which the caller makes with `ical/opaque.opaque_uid(uid,
  key=key_from_secret(HERD_SECRET_KEY), purpose=Purpose.FEED|EXPORT, audience=<feed or
  person id>)` (HMAC-SHA-256 over length-prefixed parts, never a plain hash; an empty
  secret is refused). Never use
  `icalendar`'s date decoding or `Calendar.from_ical` on input: it resolves TZIDs
  through a process-wide cache that every parsed VTIMEZONE feeds (one organisation's
  file would define zones for the next). Zones resolve per file (`ical/zones.py`:
  IANA, the Windows table, a globally unique TZID's last three parts, then the file's
  VTIMEZONE compared with tzdata across the years the event spans, ≤ 100 comparisons
  per file; of the zones that fit: most years, a zone the definition names, canonical
  zones before links and `Etc/…` (`ical/zone_names.py`, links from `tzdata.zi`), the
  longest follower of the definition in 1981–2037). Drafts (`drafts.py`): a `Series`,
  `Content` (texts without control characters, U+2028/2029/0085 as line breaks, cut
  to decision 5's lengths; status, visibility, busy, sequence ≤ 2^31 − 1, attendees),
  overrides by recurrence id (a cancelled one is an EXDATE; one without its series is
  `ical.override_orphaned`), alarms as minutes before the start; a UID is one line.
- iCalendar import and export (M10 Task 7b, `modules/calendars`, routes
  `ical_router.py`):
  - Import `POST /api/calendars/{id}/import`, the raw `.ics` as the body
    (`calendar.moderate`, `COUNTED` and `UPLOAD`; at most
    `HERD_CALENDAR_IMPORT_MAX_BYTES`, 5 MiB, 413 `calendar.import_too_large`). The
    route checks the rights (`importing.importable`, the one admin access audit) and
    commits before it spools, scans (`core/virus_scan.py`) and reads the body.
  - Reading: `ical_bounded.parse_bounded` runs `reading.parse` in a child
    (`ical_child.py`, `python -E -s -m`, only `PATH` and `LC_ALL`, RLIMIT_CPU
    `HERD_CALENDAR_PARSE_CPU_SECONDS` (20) and RLIMIT_AS 1 GiB, JSON back through
    `ical/transport.py`); any failure there is 422 `calendar.import_too_costly`.
  - `calendars/import_gate.py`: per process and event loop 2 parses and 1 write
    phase at a time, 4 waiting each for at most 10 s, else 429
    `calendar.import_busy` with `Retry-After: 5` (nothing written, no connection
    held while waiting). Its gate is `core/slot_gate.SlotGate` (slots, queue, wait,
    the error to raise), shared with mail's `mime_bounded` (M11 Task 8).
  - Writing: `importing.import_ics` in one transaction, each event in a savepoint;
    an `IntegrityError` of one event is `ical.event_rejected` (any other database
    error fails the import). A live series with the file's UID
    (`TransferRepository.series_by_uid`, locked) is written over
    (`import_rows.update`) unless the importer lacks full sight of it or an override
    (`ical.private_untouched`) or the file changes a visibility, a new override's
    included, of an event she neither organises nor administers
    (`ical.visibility_organiser_only`; `import_checks.py`); any other UID, a
    tombstone's too, is a new row (`import_rows.create`). A new override runs
    `series.ON_OVERRIDE`. Rows admin power alone shows in full write
    `calendar.private_read` after the savepoint; a write over one is
    `calendar.admin_write` (change `import`).
  - Detached instances (a RECURRENCE-ID without its series in the file,
    `ical/reading_instances.py`, `drafts.InstanceDraft`): written onto the stored
    series of their UID as that one override (`import_instances.py`; no series:
    `ical.override_orphaned`; full sight of the series is judged before anything else,
    `ical.private_untouched`; no such live occurrence: `ical.override_unmatched`).
    Every override an import makes passes `after_change(..., made=)`, judged by
    `import_plan.moved_from` against the occurrence it replaces: moved, its people's
    answers reset and they are told, as for PATCH `scope=this`.
  - Times: `import_plan.plan` checks every row with `event_times.check` and a
    `spend` on one `Budget` (`IMPORT_WORK` 10 million, `recurrence_cost`), in a
    worker thread (`asyncio.to_thread`; pure, the stored rows' times read before as
    `stored_times`); a row whose stored times are the file's costs `ROW_WORK` alone.
    A single row whose start the file wrote in UTC (`times.Start.utc_start`, carried
    as the drafts' `utc_start`) keeps that instant: made, in the calendar's zone (Task
    7a ruling 7; a doubled hour's second pass stays there, re-check RC-M10a-4); over a
    timed row, in that row's zone: the stored times when the instants are equal, else
    the file's instants (`import_plan._at_instant`); a write never changes `tzid` only
    because a file wrote UTC (review M10a B-2: importing one's own export changes
    nothing).
    An endless rule naming at most one occurrence per period is checked for overlap
    by its first two occurrences (`recurrence_gaps.gap_floor`). Beyond the budget:
    `ical.over_budget`. 5,000 endless yearly series import whole
    (`tests/test_calendar_import_work.py`).
  - Attendees become addresses (`import_people.set_addresses`, `not_sent`; compared
    by `attendee_models.fold_address`, one for one as PostgreSQL's `lower`; where the
    index still holds two for one, e.g. an ICU `lower`, `AttendeeRepository.add`
    raises `AddressTaken` in a savepoint: the PUT 422 `event.attendee_duplicate`, the
    import `ical.event_rejected`); an
    event's VALARMs replace the importer's reminders of it (a person only), and an
    event without one leaves them. Every skipped code has de/en texts under
    `calendars.importSkipped` (`tests/test_calendar_import_code_texts.py`). The
    result is `CalendarImportResultOut` and one `calendar.imported` audit entry.
  - `calendar_event.sequence` (migration `b4d6f8a2c9e3`) rises with every write of
    `PLACING_FIELDS` (`event_writes.raise_sequence`); an import keeps the file's, at
    least stored + 1 when the placing changed. `calendar_event.organizer_email` is
    the file's outside ORGANIZER (shown only in FULL sight, written back; overrides
    and split parts keep it; EventView shows it).
  - Export: `GET /api/events/{id}.ics` (as `EventService.get`; a series with its
    overrides, an override always alone as a detached instance: the series' UID or
    the reader's opaque one, RECURRENCE-ID in the series' form,
    `export_rows.as_instance`) and `GET /api/calendars/{id}/export.ics`
    (`calendar.read`), streamed by `exporting.calendar_chunks` (`ical.writing.Writer`,
    `EXPORT_PAGE` 200 series a page) on `core/db.get_reading_session`; each page's
    transaction is rolled back before its first chunk is sent, and once more before
    `END:VCALENDAR` (no idle connection while the reader reads; tests override it with `tests/app_session.
    reading_session_override`, a session beside the test's). Both exports and every
    feed answer `Cache-Control: no-store` (review M10a, C-9).
  - Every row goes through `sight.of(..., named=True)` (`export_rows`, pure): BUSY is
    redacted under `opaque_uid(..., purpose=Purpose.EXPORT, audience=<exporter id>)`,
    an override she does not see becomes an EXDATE; without `HERD_SECRET_KEY` a
    calendar's export leaves redacted rows out (`X-Herd-Calendar-Omitted`) and a
    single one is 503 `calendar.secret_key_missing`. An admin's full sight of others'
    private rows is audited in `prepare_calendar` before the stream begins
    (`CalendarExport.audited`; a later private row goes as BUSY). Proof:
    `tests/test_private_path_ical.py`. DTSTAMP is the export's moment; only the
    exporter's own reminders become VALARMs.
  - Settings (`core/config_calendar.py`): the import limits go to the API and, since
    Task 8b, the worker (both Compose files, the chart's `herd.calendarEnv`:
    `calendar.importMaxBytes`, `calendar.parseCpuSeconds`). The import and export UI
    is Task 12b.
- Feeds (M10 Task 8a, `calendars/{feed_models,feeds,feed_repository,feed_auth,
  feed_serving,feed_event_repository,feed_ending,feed_router}.py`): `calendar_feed` (a
  person's, `calendar_id` or NULL = „Meine Termine“, `busy_only`, SHA-256 of a
  `herd_cal_` token shown once, `last_used_at` to the minute, `revoked_at`; revoked rows
  go after 30 days). `GET|POST /api/calendar/feeds`, `DELETE …/{id}` (COUNTED; list and
  revoke work while the switch is off): making one needs `calendar.feed`, a calendar of
  `member_space_ids` (else 404 `calendar.not_found`), `require_second_factor` and < 10
  live (409 `calendar.feed_limit`, recounted under an advisory lock after the code, and
  `calendar.feed` judged again on the person's row and the switch held FOR SHARE,
  `CalendarSettingRepository.standing_held`); busy-only needs `HERD_SECRET_KEY` (503).
  Feeds end without their person in `feed_ending.py`, audited once as
  `calendar_feed.ended` (ids, counts, a reason): switching feeds off ends every live
  feed (`feeds_disabled`; no token comes back with the switch), deactivating a person
  ends hers (`user_deactivated`) and so does making her a guest (`role_guest`,
  `UserService.update`; both after writing her row, at the service's `Clock`),
  archiving a calendar ends its feeds (`calendar_archived`; `archiving.archive_calendar`
  is the one path of `CalendarService.archive` and `SubscriptionService.remove`,
  re-check RC-M10a-3; a feed made for it while it is archived re-finds it locked after
  the code: 404). `FeedRepository._revoke`
  locks the rows in id order before it writes them (two such calls never deadlock,
  review M10a B-7).
  - The fetch `GET /api/calendar/feeds/{feed_id}.ics` (router `feed_fetch`, no
    COUNTED, no session): `feed_auth.resolve` reserves a `FailureLimiter` attempt per
    address (`calendar-feed-fail-addr:<limit_key(address)>`) and per feed and address
    (`calendar-feed-fail:<id>:<limit_key(address)>`), as the sign-in counts an address
    (`login_ip_rate_limit_per_minute`, 30) and an account (`login_rate_limit_per_minute`,
    5; re-check RC-M10a-2: a guesser varying the id is held, stale fetches behind one
    address do not lock its right tokens out), looks the feed
    up in one statement with its person and the switch, compares the Basic password's
    hash in constant time (a dummy for an unknown or malformed id) and raises
    `FeedDenied` for every refusal; the route answers `feed_auth.denied()` (401,
    `WWW-Authenticate: Basic`, no body). Every refusal but the lock runs the same
    statements (`tests/test_calendar_feed_fetch.py` compares them); keep it so. Only
    after the token matched: `FETCH_LIMIT` 30 fetches per feed in 10 minutes
    (`RateLimiter`, key `long:calendar-feed:<id>`, `feed_auth.LIMIT_CLOCK` a
    `WallClock`; 429 `Retry-After`, no body) and a busy-only feed without
    `HERD_SECRET_KEY` 503 `calendar.secret_key_missing` (`feed_serving.prepare`).
  - `feed_serving`: the lists' rule at every fetch (`named=False`, never admin
    power): a calendar's `listed_events_sql` or „Meine Termine“'s `attends_sql` (there
    an override she does not attend is NONE, an EXDATE, as `mine=true`), in calendars
    not archived; series with overrides, then overrides seen without their series
    (detached instances; `lone_page` judges the series by a correlated NOT EXISTS on a
    module-level table alias, the rule adapted with `ClauseAdapter`), then tombstones
    as `STATUS:CANCELLED` (`export_rows.as_cancelled`), each UID once. Rows are written
    by `exporting.build_rows` under `Reader(feed id, key, Purpose.FEED)`; busy-only
    turns FULL into BUSY. Streamed like the export (rollback per page and before the
    last chunk, `FEED_PAGE` 200). Proof: `tests/test_private_path_feeds.py`. The UI is
    Task 12b.
- Calendar subscriptions (M10 Task 8b, decision 11, I8; `modules/calendars`):
  - `calendar_subscription` (one per calendar, `(calendar_id, space_id)` foreign key,
    cascade): `url_ref` (`enc:` only, `secrets.encrypt`; 422 `secrets.key_missing`
    without a key; rotated by `ai/secret_rotation.py`), `host` (all anyone is shown:
    the address may hold a secret, never in an answer, log or audit), `etag`,
    `body_sha256` (migration `d9f2b4c6e8a1`: the SHA-256 of the last body written
    whole; dropped with the ETag on a new address, a new zone, a partial write),
    `next_fetch_at`, `leased_until`, `failures`, `last_code`, `fetched_at`,
    `paused_at`, `answered_empty`, `version`. `calendar.kind`
    `local`|`subscription`|`external` (`CalendarKind`, every member the database
    admits); a non-local calendar is read-only for everyone (409 `calendar.read_only` from
    `event_writes.read_only()` in `require_writable`, `EventService.create` and
    `importing.importable`; `calendars/linked_writes.write_refusal`) except an
    `external` one whose link is `two_way` and `ok`, for the link's person alone
    (Task 13b, review M10b-A-4/A-5: anyone else, an admin on the named way too, 409
    `calendar.read_only` with `details.reason` `linked_elsewhere`, judged before
    anything of the link, re-check RC-M10b-4; for her a link `too_large` or `gone`
    with `details.state`; an import stays refused there too); a
    person's own reminders stay allowed.
  - `subscription_urls.normalise` (webcal → https, https only, no user part, IDNA
    host ≤ 253 characters, port 0 refused, `:443` dropped, ≤ 2,048 printable
    characters, a literal private address or
    `localhost` refused unless `HERD_CALENDAR_ALLOWED_HOSTS` lists it; codes
    `subscription.url_*`); `rules_for` gives the egress rules (the allowance) and the
    proxy (`HERD_AI_EGRESS_PROXY` unless the allowance covers the host).
  - `SubscriptionService` (`subscriptions.py`, routes `subscription_router.py`,
    `COUNTED`, guard `subscription` in `tests/route_table.py`): `calendar.moderate`
    (a reader 403, an unseen space or archived calendar 404 `subscription.not_found`);
    create makes the calendar through `CalendarService.create` (counts toward the 20)
    and the row due at once; `update` (`version`, 409
    `subscription.version_conflict`): a new address forgets the ETag and failures and
    is due at once, `paused` pauses or resumes; `fetch_now` (POST `…/fetch`, 202) is
    due at once and resumes (`_due_now` also clears `leased_until`: a stopped worker's
    lease never holds a press up; each raises `version`, so a running fetch writes
    nothing, review M10c-B-1); `remove` deletes the row and archives the calendar, its
    events deleted after the calendar's lock (the fetch's order) and its feeds ended
    (`archiving.archive_calendar`, as below).
    Archiving the calendar (`CalendarService.archive`) deletes its subscription in the
    same transaction (`calendar.unsubscribed`); a new calendar `time_zone` drops the
    ETag and raises the subscription's `version` (floating times are read again).
    Audits `calendar.subscribed`, `calendar.subscription_changed` (field names),
    `calendar.unsubscribed`, ids only.
  - The system as importer: `PrincipalType.SYSTEM` (`Principal.system()`, id
    `UUID(int=0)`; output only, no input schema accepts it) acts through
    `subscription_import.system_actor` (`SystemRole.MEMBER`, no groups), so it
    organises every event it writes: nobody is busy by them (free/busy counts `user`
    organisers, and a personal space's `local` and `external` calendars only, never a
    subscription's: M10a-A-1), no default reminder, no invitation notice, `sight.organises` gives
    it FULL sight of its own rows. `calendar_event.organizer_type` admits `system`.
  - `subscription_import.mirror`: a file with no event and `ical.unreadable` is
    `subscription.not_calendar` (nothing changes); a valid calendar without events
    empties the mirror only when `answered_empty` says the answer before was empty
    too (the first writes nothing: `Mirrored.held_empty`, outcome `unchanged`); else
    `importing.write_parsed` (the one import path, shared with `import_ics`; no
    `calendar.imported` audit per fetch) and every live series whose UID the file
    lacks is deleted outright, no tombstone (review M10a B-1: a source renaming its
    events piles up nothing; overrides, attendees, reminders and notifications go by
    their `ON DELETE CASCADE` foreign keys, the row is locked `FOR UPDATE` first,
    `calendar_event.deleted` is emitted with ids only by `event_writes.emit_change`
    (no `ON_ANNOUNCE` hooks: nothing is left to reckon) and whoever held a
    notification of it is told her activity changed; an override the file dropped and
    a series left with no live occurrence, tombstones after the write, are then deleted
    the same way, `subscription_import._sweep`, re-check RC-M10a-1), keeping the UIDs the
    reader left out (`reading.Parsed.left_out`: skipped for any code, over limit or
    budget, a group of lone occurrences all skipped; carried by `ical/transport.py`;
    the kept UIDs go as one array parameter, `uid <> ALL(…)`) and holding every
    deletion while `Parsed.uid_unknown` (no readable UID, no calendar; a broken line
    in an event with a UID is not one). A write that
    left an event out (`Mirrored.partial`, `ImportResult.left_out`) keeps no ETag and
    no `body_sha256`.
    `CLASS:PRIVATE` events of a file are private with the system as organiser: busy
    only for everyone but an admin on the named way (`docs/KALENDER.md`).
  - Fetching (`subscription_fetch.fetch`): through `core/egress.py`, its own
    redirect loop (≤ 3, each target through `normalise`: private `blocked`, else
    `redirect_invalid`), `If-None-Match`, 30 s a request and 90 s in all, the body
    inflated (gzip/deflate) in bounded slices and counted packed and unpacked against
    `HERD_CALENDAR_IMPORT_MAX_BYTES` (data after the stream's end or a cut stream:
    `encoding`, reading stops); `If-None-Match` only to the stored address's host, and
    an ETag only kept when the final answer came from it; `User-Agent:
    to-herd-cats-ai/<version>` (`app.version.app_version`), never the library's;
    failures are codes only (`FetchFailed`:
    `subscription.http_<status>`, `timeout`, `unreachable`, `tls`, `blocked`,
    `too_large`, `encoding`, `too_many_redirects`, `redirect_invalid`), never the
    answer's text. Tests: `tests/support/ics_stub.py` (https for `ics.test`,
    `other.test`, `private.test`; fixtures `ics_stub`, `ics_egress` in
    `tests/factories_subscriptions.py`; `subscription_key`, `moderated` in
    `factories_subscriptions_api.py`; the loop's in `factories_fetch_loop.py`).
  - The loop (`worker/calendar_fetch.CalendarFetch`, a worker task of its own beside
    the due loop, which never calls the network; paused in maintenance, asked again
    right before each write (a fetch begun before writes nothing, its lease runs
    out); a round still waiting on a host is cancelled when the worker stops; a round
    gathers its fetches with `return_exceptions`, so none outlives it; time from a
    `Clock`): `lease_repository.claim` (generic: a model with `id`, `leased_until`,
    `version`, `due(now)`, `due_order()`; `FOR UPDATE SKIP LOCKED`, leased `LEASE`
    10 min, committed at once, each row as `(id, lease, version)`; `among=` a further
    condition; the sync loop reuses it; both loops are served by `worker/round_loop.RoundLoop`)
    takes `FETCH_AT_ONCE` (2), worked together: `FetchRepository.to_fetch(id,
    version)` copies what the fetch needs (`ToFetch`) in a short transaction, nothing
    for a row paused or no longer at the claimed version (review M10a B-3), whose
    lease then goes back at once (`subscription_outcome.let_go`); a body
    whose SHA-256 is the stored `body_sha256` is `unchanged` at once, neither parsed
    nor written (B-6); the fetch and `ical_bounded.parse_bounded` run with no
    transaction and no pooled connection; the write runs behind
    `import_gate.writing()` in one transaction (`ImportBusy`: released, due in
    1 min, `busy`). `subscription_outcome.held` locks the row (its calendar first,
    `FOR SHARE`: every path takes the calendar before its subscription, `remove`,
    `archive` and a new zone `FOR UPDATE`) and writes only for the
    lease and version the fetch began with (a moderator's change meanwhile releases
    it, a lost lease writes nothing). `succeeded` (due again
    `HERD_CALENDAR_SUBSCRIPTION_MINUTES`, 60, 15–1,440, worker only), `failed`
    (backoff 5 min doubling to the interval; the fifth in a row (`MAX_FAILURES`)
    sets `paused_at`, raises `version` and inserts one `calendar_paused` notification
    per moderator of the space now (membership of her own or a group, moderator or
    admin, `person_holds_role`; system admins without one are left out), announced
    as the system). Counted after the commit:
    `herd_calendar_subscription_fetches_total{outcome}` (`fetched`,
    `not_modified`, `unchanged`, `failed`, `paused`, `busy`).
  - Notification reason `calendar_paused` with its own target
    `notification.calendar_subscription_id` (migration `c8e1f5a3d7b2`, `contract_of`
    `9e4b6d2f8a17`: the reason, target and organiser checks only widen); the activity
    lists it while the person moderates the space (`moderated_spaces`,
    `messaging/activity_subscriptions.py`, table stubs; who sees any entry is
    `messaging/activity_sight.mine`, split from `activity_repository.py`) and shows the host
    (`ActivityOut.calendar_subscription`).
  - Settings: `HERD_CALENDAR_ALLOWED_HOSTS` (API and worker) and
    `HERD_CALENDAR_SUBSCRIPTION_MINUTES` (worker) in both Compose files and the chart
    (`calendar.allowedHosts`, `calendar.subscriptionMinutes`; with
    `networkPolicy.enabled` the worker reaches addresses through
    `networkPolicy.aiEgress`); not in the Docker server stack. The UI is Task 12b.
- Calendar sync core (M10 Task 13b, decisions 12–14, I12/I13/I15, review R13b-1..11;
  `modules/calendars/sync/`, migration `e3a7c9d1f5b2`):
  - Tables `calendar_account` (a person's, `provider` google|caldav, `connector_id` +
    `purpose` `calendar` in a composite FK, `origins`, `state`
    active|needs_reconnect|failing|paused, `next_sync_at`, `not_before` (a provider's
    wait or a failure's backoff: `SyncRepository.bring_forward` never brings
    `next_sync_at` before it), `leased_until`, `failures`, `last_code`, `version`),
    `calendar_link` (one per calendar, `mode` two_way|read_only|busy_only,
    `sync_token`, `sync_page` (the next page of a read a round left), `full_reads`,
    `state` ok|too_large|gone), `calendar_event_link` (`remote_id` =
    `remote_id_for(event_id, generation)` for events made here, `etag`, `content_hash`
    of the last reconciled state, `met_in_read` (the last full read that met it),
    `organiser_is_self`, `lossy`, `partial`, `withdrawn` (Task 14), `state`
    pending|synced|dirty, `version`) and
    `calendar_sync_conflict` (the local canon kept 30 days, `remote_deleted`;
    `Upkeep`). StrEnum columns read back as `str`: compare with `==`, never `is`.
    SQL: `sync/repository.py` (accounts, links, marks) and `event_link_repository.py`
    (event links, conflicts, tombstones, sight).
  - `reconcile.decide(base, local, remote)` (pure; "changed here" = the hash differs,
    never the version; "changed there" = the ETag first: the base's ETag again is never
    a change, else the hash, else the ETag (R13b-5); both changed: the remote wins as a
    conflict; remote delete vs local change: conflict; local delete vs remote change:
    the deletion stands; a new ETag over the same content renews the ETag only).
    `canonical.content_hash` (singles by instant and length, series by wall start,
    zone and canonical rule; content, external addresses folded; busy_only: times,
    status, busy) and `canonical.kept`.
  - Sight (R13b-1): `local.rows_of(session, actor, ...)` reads the event as the
    account's person sees it by the lists' rule (`EventLinkRepository.full_rows`,
    `sight.listed_events_sql` ∧ `full_sql(named=False)`, never admin power): a series
    she does not see in full is None (never sent; deleted remotely if it was; never
    kept), an override she does not see so is left out as an EXDATE
    (`canonical.draft_of(..., left_out=)`); `unlinked` never offers such a row; the
    marks, the push and the pull all hash this one view. `Unreadable` (a stored series
    that no longer reads) is skipped, never deleted remotely. A link whose calendar is
    not `local`/`external` in the person's own personal space is neither read nor sent
    (`LinkInfo.own`, `LINK_REFUSED`). Proof: `tests/test_private_path_sync.py` (the
    engine on savepoints of the test's connection).
  - `provider.SyncProvider` (`calendars`, `changes`, `put`, `delete`; `Access`
    headers and origins, never in a repr, and `renew` for an OAuth access (Task 14,
    `sync/access.py`); an optional `KnowsIdentity.identity(access)`, the account's
    stable id, checked by `sync/identity.py`; errors `TokenExpired`,
    `PreconditionFailed`, `RemoteIdGone`, `NotAuthorized`, `Unavailable`,
    `Throttled(retry_after)`; codes only: one that is not `calendar_sync.<word>` of at
    most 64 characters becomes `calendar_sync.failed`, `provider.known_code`). Fake:
    `tests/support/fake_calendar_provider.py` (`fail`, `gate`, `before_call`,
    `expire`, `rewrite`); factories `tests/factories_calendar_sync.py` (`linked`,
    `draft`, `sync`, `change`, `make`; fixtures `fake`, `clock`: export them with
    `__all__`).
  - `engine.sync_account(db, account_id, provider, clock, *, until, version, paused)`
    → `Result(outcome, counts)`: the access (`sync/access.access_of`: the connector's
    headers, an OAuth one renewable once a provider refuses its token (`oauth/tokens.
    renew(used=)` under the connector's row lock, headers renewed in place); a refused
    grant `NotAuthorized`, a credential not to be had now `Unavailable`
    `calendar_sync.credential_unavailable`) with no transaction open, then the account's
    identity (`engine._same_account`, a `KnowsIdentity` provider only, next bullet but
    one), then per link `pull.pull_link` and (two_way, not just
    too_large, read finished) `push.push_link`; every page and every send's answer is
    its own `Round.write()` (`sync/context.py`: maintenance asked, the lease's end by
    the clock (R13b-2: one worker takes no lease over), the account `FOR SHARE` at its
    claimed lease and version, else `Lost`); no transaction during a provider call,
    each call through `Round.call` (`PROVIDER_CALL_SECONDS` 60, else
    `calendar_sync.timeout`; `context.asking`, also on the request paths that ask a
    provider, maps `ValueError`/`OverflowError`/`RecursionError` to `Unavailable`
    `calendar_sync.invalid_answer`, review M10b-B-5). Outcomes kept by `_finish` (synced, due at once when
    work was left (`Round.more`) or something was marked or made during the round
    that it did not leave on purpose (`Round.left`, `unsettled`, R13b-10); failed with
    backoff 1 min doubling to 1 h, the fifth `failing`; `needs_reconnect`;
    `throttled`; `busy` (`ImportBusy`: due in a minute); `lost` writes nothing).
  - Pull: at most `PAGES_PER_ROUND` (50) pages a link and round, the next page kept;
    pages written behind `import_gate.writing()`, each item in a savepoint (only an
    `IntegrityError` or `DataError`, an overlong remote id or ETag: `skipped`; any other
    database error fails the page and the token stays, RC13b-4; an overlong page or
    token: `calendar_sync.token_too_long`, R13b-3); the token with the last page;
    `TokenExpired` → full read (≤ 12 months back and running series; each page marks
    what it met, skipped items included, `mark_met`, RC13b-1; at its end, also rounds
    later, unmet known events count as deleted remotely, `pull.UNMET_BATCH` (500) a
    transaction behind the gate, each batch a page of the round, the link's page
    `DELETIONS_LEFT` while some are left, one left standing marked met, review
    M10b-A-6); a link leaving `two_way` is read anew (`links.set_mode`, M10b-A-2);
    over `MAX_LINK_EVENTS`
    (20,000) the link turns `too_large`. A remote deletion reaching an occurrence she
    does not see in full (`sync/local.hides`) is not applied (`skipped_hidden`,
    RC13b-3, as her delete here is 403 `event.private`).
    Remote events are written through `importing.write_parsed` (`sync/local.write_remote`)
    as the person; alarms only for a new event (R13b-8); a UID another remote object of
    the link holds is skipped (`skipped_uid_taken`); a state the import refuses keeps
    the local one and no conflict; a copy (an event link with `copy`, known by its
    remote id) never becomes an event (`copies.pull_copy`, Task 16). A push decided in a
    read takes the remote ETag (R13b-9); our own lost send read back under the formed
    id is answered with the local state (R13b-6).
  - Push: a pending event link is committed before the first send (no double create);
    `RemoteIdGone` raises the generation; `If-Match` the base ETag;
    `PreconditionFailed` forgets the base ETag and the link's token (the next round
    reads all). A known remote object is never sent without `If-Match` (RC13b-2): a
    link with a remote object but no ETag (the full read took no remote state: the
    import refused it or it is too old) is given up (`Round.left`,
    `push_read.REMOTE_REFUSED` `calendar_sync.remote_refused`, not due at once; a link's
    `held_back` counts them, `account_repository.held_back`) until a read takes a
    remote state.
  - No tombstones in linked calendars (re-check M10a): remote deletions go outright
    (`calendars/removal.remove_outright`, shared with subscriptions; its deletion step
    alone is `removal.delete_outright`, also `subscription_import._sweep`'s; SQL in
    `removal_repository.py`; whoever held a notification of it, invitees included, is
    told her activity changed); override tombstones go once their series is pushed,
    a local deletion's tombstone once its delete is sent; until then the tombstone
    upkeep spares it (`worker/upkeep.SPARED`, `event_link_repository.unsent_deletion`,
    R13b-11); never for a copy, whose remote object `worker/upkeep.BEFORE`
    (`remote_deletion_repository.keep_copies_of_tombstones`) keeps before the
    tombstones go (Task 16, R16-9).
  - `sync/marks.on_change` (handler `calendar_sync_mark` on `calendar_event.*`): marks
    the event link `dirty` and brings the account forward only when the hash
    changed (a reminder or an internal answer sends nothing); it locks the accounts
    before the event links (Task 13c, R13c-2), the accounts that may copy the event
    among them (`hold_accounts_of_event(master, also=copying)`, Task 16); the links
    found are the series' and its overrides' (an occurrence's copy), each judged by
    its own row.
  - I12: an event whose `organiser_is_self` is false lets change only `busy`
    (`event_writes.ELSEWHERE_FIELDS`), the person's answer and reminders; else 409
    `event.organised_elsewhere` (`require_writable(..., changes=)`); one read lossily
    likewise, 409 `calendar_sync.lossy_read` (`SyncRepository.held_here`, Task 14);
    `EventOut.held` names that code in FULL sight only (`EventService.held`, GET and
    PATCH of an event, review M10b-C-1).
  - Loop `worker/calendar_sync.CalendarSync(db, providers=, clock, paused)`:
    `lease_repository.claim(..., among=provider IN the served ones)`, `SYNC_AT_ONCE`
    4, `LEASE` 10 min, `CalendarAccount.due` (active|failing, due, person active and
    no guest, `sync_enabled`); `PROVIDERS` serves `google` (Task 14) and `caldav`
    (Task 15). Counted after
    the commits: `herd_calendar_sync_rounds_total{provider,outcome}` (Task 21),
    `herd_calendar_sync_events_total{kind}`. `HERD_CALENDAR_SYNC_MINUTES` (5, 1–1,440,
    worker; both Compose files, chart `calendar.syncMinutes`). `PROVIDERS` lives in
    `sync/providers.py` (the routes ask the same map).
- Calendar operation (M10 Task 21, decisions 22, 23; `docs/KALENDER.md` „Betrieb“):
  metrics carry outcomes, kinds, codes, states and providers only
  (`tests/test_calendar_metrics.py`; its `PLAN_NAMES` maps the plan's names to the
  built ones). API counters (`calendars/metrics.py`):
  `herd_calendar_feed_requests_total{outcome}` (`served`, `denied`, `limited`,
  `unavailable`; counted in `feed_auth`/`feed_serving`) and
  `herd_calendar_import_skipped_total{code}` (`metrics.count_skipped`, after the
  commit; a code outside `problems.CODES` and `importing.IMPORT_CODES` counts as
  `other`). Worker gauges (`calendars/gauges.py`, SQL in `gauge_repository.py`):
  `herd_calendar_accounts{provider,state}`, `herd_calendar_links_too_large`,
  `herd_calendar_sync_lag_seconds` (the oldest account a claim could take: due, no
  lease running), `herd_calendar_reminder_lag_seconds`; registered by
  `calendar_gauges()` on first use, never on import (an API process exports none),
  read every 10 s by `DueLoop.update_metrics` in a step of their own after the
  automations' (own timeout, `calendar.metrics_failed`), `multiprocess_mode="livemax"`;
  in maintenance the two lags read 0 (`calendar_lags_held`). Each failed round and
  fetch logs `calendar.sync_round_failed`/`calendar.fetch_round_failed` (id, outcome,
  code). Alerts in the chart's `files/prometheus-rules.yaml` (promtool cases in
  `tests/rules-test.yaml`): `HerdCalendarSyncFailing` (per provider: over half of 30
  minutes' rounds failed, at least 5, or the lasting state, at least half of the
  active and failing accounts failing, at least 3, held 15 min by a subquery; for
  15 min), `HerdCalendarSyncLag` (over 15 min, for 15 min),
  `HerdCalendarRemindersLate` (over 5 min, for 5 min) and
  `HerdCalendarSubscriptionsFailing` (over half of an hour's fetches failed, at least
  10, for 15 min; the onset only, paused sources stay paused). A stored access the
  key cannot decrypt (`connectors.credentials.CredentialUnreadable`) turns an account
  `needs_reconnect` with `calendar_sync.credential_unreadable`; no key at all stays a
  failure, `calendar_sync.secret_key_missing` (`sync/access.py`). The compose smoke
  fires one event reminder. A new calendar metric gets a test in
  `test_calendar_metrics.py` and a row in KALENDER.md's table; a new gauge goes into
  `calendar_gauges()`, which `scripts/check_alert_metrics.py` calls.
- Managing linked calendars (M10 Task 13c, decisions 7, 13, 14, 23, I15; migration
  `f4b8d2e6a1c9`):
  - Routes `sync/router.py` (`/api/calendar/accounts…`, `/api/calendar/links/{id}`,
    `/api/calendar/conflicts…`, `COUNTED`, guard `session`): every account, link and
    conflict is its person's alone, one statement scoped by her id
    (`account_repository.AccountRepository.own`/`own_link`, `ConflictRepository`):
    anyone else's id, an admin's too, is 404 `calendar_sync.account_not_found`/
    `link_not_found`/`conflict_not_found`; agents 403 (`accounts.person_only`).
    Lists, reading, unlinking, disconnecting and her pause work while the switch is
    off; connecting, a new password, sync now, linking, a mode and resuming need
    `calendar.sync`.
  - `AccountService` (`accounts.py`): `connect` (CalDAV: `checked_origins`, 1–3 bare
    https origins through `subscription_urls.normalise`, a private host 422
    `calendar_sync.origin_private`; a header connector `Authorization` holding
    `base64(user:password)` without the `Basic ` prefix (`core/secrets` refuses a
    space; the provider of Task 15 adds it), due at once; Google: an OAuth connector
    through a calendar app, origin `GOOGLE_ORIGIN`, `needs_reconnect` until consent;
    at most `MAX_ACCOUNTS` (5) per person, counted under the advisory lock
    `calendar-accounts:<id>`, else 409 `calendar_sync.account_limit`),
    `authorize` (`FlowService.start(..., purpose=CALENDAR)`), `set_access` (a new app
    password at the account's version, 409 `calendar_sync.account_version_conflict`;
    `standing.access_restored`), `sync_now` (the account locked, `changing.changed`:
    version raised, lease let go, review M10c-B-1; 409
    `calendar_sync.not_syncing`), `disconnect(keep_events=)` (every link released,
    then the connector deleted, an OAuth one revoked; the account cascades).
    `set_access` and `disconnect` lock the connector before the account.
  - Her own pause (`pausing.set_paused`, `PUT /api/calendar/accounts/{id}` with
    `paused` and `version`): a syncing account, or one the switch or her standing
    paused, turns `paused` with `last_code` `PAUSED_BY_PERSON`
    (`calendar_sync.paused_by_person`, `account_repository.py`), which
    `AccountRepository.resume` (the switch, her standing) never resumes; a refused
    one 409 `calendar_sync.not_syncing`; resuming needs `calendar.sync`. Audited
    `calendar.account_paused`/`calendar.account_resumed`, no notification.
  - `LinkService` (`links.py`, `between=session.commit`: the provider is asked with no
    transaction or pooled connection held, within `PROVIDER_CALL_SECONDS`; a failure
    502 `ProviderFailed` with its code, an unserved provider 409
    `calendar_sync.provider_unavailable`; every request that asks counts against
    `REMOTE_LIMIT`, 30 per person in 10 minutes, `RateLimiter` key
    `long:calendar-remote:<principal>` at `LIMIT_CLOCK`, a `WallClock`, admitted in the
    transaction `between` commits, else 429 `calendar_sync.remote_limited` with
    `Retry-After`): `remote_calendars` (sorted and paged by
    remote id), `link` (an `external` calendar through `CalendarService.create`;
    two_way on a read-only remote becomes read_only), `set_mode` (link `version`, 409
    `calendar_sync.link_version_conflict`; two_way asks the provider, 409
    `calendar_sync.remote_read_only`; to or from busy_only `releasing.read_anew`),
    `unlink`. Every change of an account or its links (these, `set_access`, her pause,
    `standing.*`, a moved app) goes through `changing.changed`: the account's
    `version` rises (a running round writes nothing more, `Lost`), its lease goes
    (`leased_until` NULL) and it is due at once (never before `not_before`), so the
    next claim takes it (review R13c-1; the bulk `pause`/`resume` write the same).
    `releasing.release(keep_events=)`: kept, the calendar turns `local`; else its
    events go outright and it is archived. Emptying a calendar
    (`calendars/emptying.empty_calendar`: `releasing._empty`, also `read_anew`, and
    every archive, M10c-C-2) is set-based (R13c-5, `release_repository.py`): the people
    noted in one query, the copies kept (`before_deleting`), every row of the calendar
    in one DELETE (foreign keys take the rest), one outbox `calendar.emptied` when a
    row went (`calendars/live.EMPTIED`, in `live.TYPES`: one `calendar.changed`), then
    each noted person told (`activity.changed`, no cancellation); never one statement
    or outbox event per series (`tests/test_calendar_unlinking_scale.py`,
    `test_calendar_archiving.py` count them). `CalendarService.archive` empties a
    `local` calendar before it locks it (after the cheap refusals, `_archivable`); a
    subscription's is emptied inside `archive_calendar`, after the calendar's lock.
    Rows a writer that raced an archive left there go with the worker's upkeep
    (`archived_rows.empty_archived` in `worker/upkeep.run_upkeep`: bounded batches by
    id, `empty_calendar(..., among=)` as the system; re-check RC-M10c-C-1). A
    linked calendar is never archived (409 `calendar.unlink_first`): only `release`
    archives one, after deleting its events and link.
  - One lock order (review R13c-2): connector → account → link → event link →
    calendar. `set_access` and `disconnect` take the connector first, as
    `moving.disconnect_client` → `standing.access_lost` and `flow.finish` →
    `oauth/purpose_hooks.after_store` → `standing.access_restored` do; `release`
    deletes events and the link before it
    locks the calendar; the outbox handler `marks.on_change` locks the accounts of the
    event's links (`SyncRepository.hold_accounts_of_event`, `FOR NO KEY UPDATE`, id
    order) before the event links. Keep it on every new path
    (`tests/test_calendar_sync_lock_order.py`, `test_review_13c.py`).
  - Conflicts (`conflicts.py`): newest first (UUIDv7 id descending), `get`, `dismiss`
    (DELETE); no route writes one back. `ConflictOut.kept` is the 13b canon, only what
    she saw in full (`tests/test_private_path_sync_conflicts.py`).
  - Notification reason `calendar_sync` with target `notification.calendar_account_id`
    (cascade; unique per (user, account, reason), partial; the target check widened,
    `contract_of` `9e4b6d2f8a17`): `sync/telling.tell` (renewed: older rows deleted, then
    `ON CONFLICT DO NOTHING`, so one transaction tells once; announced as the system)
    on `failing`, `needs_reconnect` (`engine._finish`, `standing.access_lost`), a kept
    conflict (`local.keep_conflict`) and a link turning `too_large` or `gone` (`pull`). The
    activity lists it while the account is hers (`messaging/activity_sync.py`, table
    stubs) with provider, state, last code and counts of conflicts, too-large and gone links
    (`ActivityOut.calendar_account`); the frontend words it (`activity/
    CalendarSentences.SyncSentence`/`SyncDetails`; an account paused since, by her or
    for her, says so, never „wird wieder abgeglichen“, M10b-C-3).
  - `standing.py` (I15; state only, nothing deleted, audited once with the count
    `calendar.sync_paused`/`calendar.sync_resumed`): `pause_all`/`resume_all` from
    `calendars/settings.py` when `sync_enabled` changes; `pause_of`/`resume_of` from
    `UserService` (deactivate, reactivate, to and from guest; `resume_of` only while
    `may_sync`); resuming is due at once (never before `not_before`) and `failing`
    again at `MAX_FAILURES`; `needs_reconnect` and her own pause stay. `access_lost`: a calendar app's
    new endpoints (`connectors/moving.disconnect_client`) revoke and forget a personal
    calendar connector's tokens instead of deleting it, its accounts
    `needs_reconnect` with `calendar_sync.origin_moved` and told (links and mirrors
    stay); `access_restored`: the end of an OAuth flow for a calendar access
    (`oauth/flow.py`, its `Clock`) and a new password resume refused accounts.
  - Administration (`sync/admin_router.py`, `/api/admin/calendar/…`, `calendar.manage`,
    `COUNTED`): `GET /accounts` (`overview.py`: state, failures, last code, due time,
    link and conflict counts; never origins, names or content) and the calendar apps
    `/oauth-clients` through `ClientService(session, Purpose.CALENDAR)` (`ClientOut`,
    no secret). The switch stays `/api/admin/calendar-settings`.
  - Tests: `tests/factories_calendar_accounts.py` (fixture `syncing`: the fake
    provider as `caldav` in `providers.PROVIDERS`, a member and an admin, sync on;
    `connect`, `link`), `test_calendar_accounts.py`, `_unlinking`, `_conflicts`,
    `_admin`, `_sync_standing`, `_sync_moving`, `_sync_notifications`,
    `_link_held_back`, `_sync_changes` (leases, her pause), `_sync_lock_order`,
    `_account_limits`, `_unlinking_scale`, `test_review_13c.py`. Every `calendar_sync.*` literal has de/en texts
    (`calendars/errors.test.ts` scans `calendar_sync` too).
- Google Calendar (M10 Task 14, decisions 12–15, 18, I12, I13; `calendars/sync/google/`,
  no SDK; migration `a7c3e9f1b5d4`):
  - `client.GoogleClient` (one per provider call, `async with`): every request through
    `core/google_transport.send` (M11 Task 2: `core/egress.py` with `allow_private`/
    `allow_http` false, `HERD_AI_EGRESS_PROXY`; its `google.<word>` failures come back
    as `calendar_sync.<word>`),
    only when the base's origin is in `Access.origins` (else `calendar_sync.
    origin_refused`, nothing sent), `User-Agent: to-herd-cats-ai/<version>`, ≤ 8 MiB
    counted after unpacking (`too_large`; a broken gzip/deflate `encoding`), JSON
    (`invalid_answer`). 401: `Access.renew` once, then again; still
    401 `NotAuthorized`. 429 and 403 `rateLimitExceeded`/`userRateLimitExceeded`:
    `Throttled(Retry-After)` (default 1 min, 1 s–1 h), quota reasons 1 h; 403
    `insufficientPermissions`/`authError` `NotAuthorized`; 412 `PreconditionFailed`;
    `allow=` statuses come back; any other `calendar_sync.http_<n>`; transport
    `timeout`/`blocked`/`tls`/`unreachable`. Never the answer's text or a header value
    in an error or log.
  - One client serves one provider call: at most `client.MAX_REQUESTS` (50) requests
    within `CALL_SECONDS` (50, each request's timeout cut to what remains; `left`,
    `time_left`); 400, 403 (other reasons), 404 and 409 refuse one object
    (`provider.Refused` `calendar_sync.http_<n>`: pull skips that item, push gives up
    that event for the round, never the account).
  - One remote object is a series with its exceptions (`mapping.Group`; ETag
    `group_etag`, a digest of every part's id, ETag and status). `groups.read_page`
    (`events.list`, `singleEvents` false, `PAGE_SIZE` 40, `syncToken`/`pageToken`, 410
    `TokenExpired`, 404 `provider.CalendarGone`) reads every series a page touches
    whole once by one `iCalUID` listing (`showDeleted`, `GROUP_PAGE_SIZE` 1,000; a
    further page only while requests remain for the rest of the page, else `cut`,
    counted `calendar_sync.exceptions_cut`); a single event or deleted master as
    listed; an exception without its master in her calendar is a single event of its
    own (`calendar_sync.lone_instance`), never a deletion. `Changes.counts` are counted
    in the round's result. `mapping.to_local` (pure): a changed exception an
    override, a cancelled one an EXDATE, one that says what its occurrence says none
    (`held_as`); our UID in `extendedProperties.private.herdUid`; resources left out;
    her answer is the attendee whose address is the account's identity
    (`LinkState.identity`, her primary calendar's id; never `self`; `mapping_content.
    is_own`), `Content.own` (`ical/drafts.py`, never in a file): pull writes it as her
    principal attendee row (`local.answer_as_drafted`), `canonical` hashes it
    (`draft_of(own=)`, only when set, so earlier hashes hold) and marks send it;
    `organizer.self` → `organiser_is_self`. What cannot be read is an item without a
    draft (skipped, never gone). `RemoteItem.lossy` (a text or attendee list cut, an
    unreadable or surplus exception, a cut group) sets `calendar_event_link.lossy`:
    such an event takes only `busy` here (409 `calendar_sync.lossy_read`,
    `SyncRepository.held_here`) and goes out like one organised elsewhere.
  - `writing.put`: no ETag → insert with our id (`ids.event_id`, base32hex) and
    `sendUpdates=all`; 409 → read: `cancelled` `RemoteIdGone`, live (a lost worker)
    updated; with an ETag the group's is compared first, then `PATCH` the master with
    `If-Match` its own ETag, times whole (the other form nulled), `recurrence` always;
    occurrences by the pure `plan.exceptions` (only what differs from Google's
    exceptions: patch an instance, cancel one an EXDATE covers, write back one no
    longer overridden, each `If-Match` its exception's ETag; an instance Google lacks
    (404) is `Stored.left` `calendar_sync.instance_missing`). What does not fit the
    call's requests or time (`_room`, `MARGIN_SECONDS`) is left: `Stored.complete`
    false, the link `partial` (and `dirty`, the account due at once); the next read
    takes its ETag and sends the local state again, never a conflict. Organised
    elsewhere or lossy (judged again on Google's group at each put): only her answer
    and `busy` (`mapping_out.held_out`), `busy` alone with `sendUpdates=none`. A
    cancelled series is withdrawn (`Stored.withdrawn`; deleted there, never sent if
    never sent; the link `withdrawn`, its tombstone no deletion here); taking place
    again makes it anew under the next generation id. `delete`: ETag compared,
    `If-Match`, 404/410 no failure. The stored ETag comes from Google's answers.
  - A calendar gone at Google (`CalendarGone`) turns its link `gone` (no longer read,
    told, `ActivityCalendarAccount.gone`); the account stays active.
  - Identity (review 13c, `sync/identity.py`): each round of a `KnowsIdentity`
    provider asks it before anything is read (Google: `users/me/calendarList/primary`
    id) and keeps only `calendar_account.identity_digest` (HMAC-SHA-256, key HKDF from
    `HERD_SECRET_KEY`, provider and id length-prefixed; never the id or address) and
    `identity_key` (`key_print`, the key's 8-byte fingerprint); the first round keeps
    it, another account is `NotAuthorized` `calendar_sync.identity_changed` (stays
    `needs_reconnect`, told), a digest under `HERD_SECRET_KEY_PREVIOUS` counts and is
    rewritten, one under an unknown key is learned anew and audited
    (`calendar.account_identity_relearned`, R14-8); no key: `calendar_sync.
    secret_key_missing`. `links._asked` (through `access.access_of`, renewing like a
    round) compares too (502, writes nothing). The account is locked alone (lock
    order kept).
  - `preset.py`: `POST /api/admin/calendar/oauth-clients/google` (`name`,
    `client_id`, `client_secret`) makes the calendar app with Google's endpoints and
    issuer (`core/google_oauth.py`, shared with Drive's apps, M11 R3-7) and the two
    scopes `calendar.events` and `calendar.calendarlist.readonly` (the purpose adds
    `access_type=offline`, `prompt=consent`).
  - Tests against `tests/support/google_calendar_stub.py` (https `google.test`; its
    state `google_calendar_state.py`: own ids with 409, deleted ids stay, instances,
    `If-Match`, `organizer.self`, `sendUpdates` logged, `fail(...)`, `refused`
    tokens, `subject`); fixtures `tests/factories_google.py` (`google_stub`,
    `google_egress` also sets the secret key, `google_linked`, `real_units`; import
    them, `__all__`); the OAuth stub's `offline_only`. `test_google_mapping.py`,
    `test_google_provider.py`, `_provider_writes.py`, `test_google_access.py`,
    `test_google_sync_reads.py`, `test_google_sync_puts.py`,
    `test_calendar_sync_identity.py`, `test_calendar_sync_answers.py`; the private
    path `test_private_path_google.py` (every body sent, `stub.state.log`).
- CalDAV (M10 Task 15, decisions 13, 18, 19, I14; RFC 4791, 6578, 6764; no
  migration, no setting; `calendars/sync/caldav/`, `sync/caldav_xml.py`): `PROVIDERS`
  holds `caldav` (`caldav/provider.CalDavProvider`), so the worker syncs CalDAV
  accounts. No scheduling.
  - XML only through `caldav_xml.py`: the standard library's expat, hardened (no
    `defusedxml`): DOCTYPE, entity declarations and external entities refused, ≤ 8 MiB,
    depth 32, 250,000 elements, text kept ≤ the answer's size (`buffer_text`, R15-2)
    (`calendar_sync.xml_refused|xml_too_large|xml_invalid`); always read through
    `read_multistatus`/`read_error` in a thread (`asyncio.to_thread`), never on the
    event loop; only it and `core/s3_client.py` (trusted, not hardened) import an XML
    parser (`tests/test_caldav_xml.py`).
  - Requests (`caldav/client.DavClient`, one egress client per request): through
    `core/egress.py` (`hrefs.rules`: a listed host directly, else the proxy),
    `User-Agent: to-herd-cats-ai/<version>`, `Accept-Encoding: identity`, bodies read
    bounded (`request(..., limit=)` below `MAX_BYTES`); `Authorization: Basic <secret>` (`provider.basic`: the stored token68
    `base64(user:password)`) only to a URL `hrefs.within` the confirmed origins
    (`Access.origins`), anything else `calendar_sync.href_outside` before sending;
    ≤ 3 redirects, each judged again. `client.check`: 401 `NotAuthorized`, 429/503
    `Throttled`, else `calendar_sync.http_<status>` (worded with its status by the
    frontend's `lib/errors.codeText`, R15-9). An ETag, from a header or XML, counts
    only as ≤ 256 printable ASCII characters (`client.etag_value`, R15-7).
  - Spelling (`caldav/hrefs.py`): `http://` only for a host `HERD_CALENDAR_ALLOWED_HOSTS`
    lists (else `calendar_sync.origin_not_https`), a private one only listed
    (`origin_private`); hrefs compare with percent-encoding normalised (`same`,
    `within`; `member` counts `href_on_another_host`/`href_outside`, never asked; dot
    segments, encoded or not, are never members, R15-6); a
    member's remote id is its segment without `.ics`; our files are
    `<remote_id>.ics` (`file_name`: the engine's event id + generation, never the
    UID); a calendar's remote id is its absolute collection URL.
  - Discovery (`caldav/discovery.py`): `find_origin(url)` PROPFIND
    `/.well-known/caldav` without credentials, ≤ 3 redirects (a private target after
    one: `redirect_blocked`), each answer ≤ `DISCOVERY_BYTES` (64 KiB, R15-3);
    `find_calendars(origin, headers, *, confirmed)`: principal, home set, address set,
    `VEVENT` collections with `sync-collection`; a home off `confirmed` is named
    (`other_hosts`), never asked; a principal or home without an origin we spell
    `calendar_sync.caldav_href_invalid` (R15-5); `addresses_of` (for
    `organiser_is_self` from ORGANIZER) only when a page has an organiser.
  - Reading (`caldav/changes.py`): a page is JSON `{b, f, a}` (base token, the
    segment's first token, after remote id): each page runs the REPORT from `b` again
    and takes the next `PAGE_SIZE` (100) members by remote id through
    `calendar-multiget`; the read's token is the segment's first, so nothing changed
    meanwhile is lost; 507 on the collection goes on as a new segment; 403/409
    `valid-sync-token` is `TokenExpired`; no `sync-collection`
    `calendar_sync.caldav_no_sync_collection`; a listing over the byte cap is
    `provider.TooLarge` (`calendar_sync.listing_too_large`), which `pull` turns into
    the link's `too_large` (counted `listing_too_large`, the person told, R15-11).
    Only a 404 or 410 deletes (listing or multiget, R15-4); only the members asked are
    taken from a multiget (others `member_not_asked`); any other status, an answer
    without ETag and data, or an ETag off the rule is an item with no draft
    (`member_unreadable`, `etag_invalid`). One resource is one series with its
    overrides (`caldav/resources.from_parsed`); a page's bodies are read in **one**
    child under **one** budget (`ical_bounded.parse_many_bounded` → `ical_page_child`,
    `ical/pages.parse_many` with one `Budget`, `reading.parse(..., budget=)`, bodies
    and answers framed by `pages.frame`; the import's gate and rlimits; R15-1): a page
    it gives up on is unread (`page_unreadable`), never deleted. An unreadable item is
    a `RemoteItem` with no draft, which `pull` counts `skipped_unreadable_remote` and
    never applies; `Changes.counts` join the round's counts.
  - Writing (`caldav/writes.py`): `If-None-Match: *` or `If-Match`; a create's 412
    reads the member's ETag and writes over it once (I13), else `PreconditionFailed`;
    `CALDAV:no-uid-conflict` writes over the holder with its ETag and returns its
    remote id in `Stored`; a PUT without ETag is followed by PROPFIND `getetag`; a PUT
    or DELETE with `If-Match` answered 404/410 is `PreconditionFailed` (R15-10); a
    DELETE without one answered 404/410 is done. A copy's create answered 412 reads
    the member: carrying this account's `X-HERD-COPY` it is ours and written over with
    its ETag, else `Refused` `remote_ids.ID_TAKEN` (M10b-B-1, re-check RC-M10b-2).
    Review M10b-B-2: a `two_way` link's event link keeps the resource's text as last
    read or written (`calendar_event_link.remote_text`, migration `c3f7a9e1d5b8`,
    deferred: loaded only by `push_read` through `event_link_by_id(..., text=True)`;
    ≤ `merge.MAX_BASE_BYTES` 256 KiB, else the read is lossy; ≤
    `text_room.LINK_TEXT_BYTES` 32 MiB a link in sum, `Round.texts`: a read beyond it
    is lossy, a write beyond it keeps none; never busy_only or a copy; deleted with
    the link, `repr=False`, never answered or logged, `test_private_path_caldav_text.py`,
    RC-M10b-7); a push merges into it (`caldav/merge.py`, pure, content lines only
    (`merge_lines.py`), never `icalendar`; VEVENTs matched by the occurrence their
    RECURRENCE-ID names in any form (`merge_match.py`, zones by name only; a base
    override in an unknown zone that matches none is `Unmergeable`, RC-M10b-5, held
    too, RC2-M10b-2; folded by offsets, linear, ≤ `merge_lines.MAX_BYTES` 8 MiB and
    `MAX_LINES` 100,000 else `Unmergeable`, run in `asyncio.to_thread` by
    `writes._body`, never on the event loop, RC2-M10b-1). Where
    she organises it and the read was whole (`own`): our `MODELLED` properties, the
    rest of the base with its parameters, its VTIMEZONEs ours lack, ORGANIZER the
    base's, ATTENDEE the base's line as written per address we send, VALARMs ours if
    any. Else (organised elsewhere or lossy, RC-M10b-1): the base whole, only TRANSP
    ours, an occurrence she changed without a base override added as the base
    series' lines at our times. `Unmergeable` is `Refused`
    `calendar_sync.resource_unmergeable`); a link without text GETs the member once
    (`If-Match` its ETag). `SCHEDULE-AGENT=CLIENT` only on ATTENDEE lines we add (the
    server's stay as written); a copy goes whole (`merge.whole`) with `X-HERD-COPY`
    (`remote_ids.owner_mark`). A CalDAV read with any reader problem but
    `resources.HARMLESS` is lossy.
  - Connecting (`sync/caldav_connect.py`; `AccountService(..., between=session.commit)`
    in the router): `POST /api/calendar/accounts/caldav/discovery`
    (`CalDavDiscoveryIn`/`Out`, a person with `calendar.sync`) answers `find_origin`
    within `PROVIDER_CALL_SECONDS` (`calendar_sync.timeout`, R15-3); `connect` judges
    the account limit (no lock), runs `checked_origins`, `basic_secret` (moved there)
    and `secrets.encrypt` (no key: 422 `secrets.key_missing` before a password goes
    out), then `verify` through the optional protocol `provider.Verifies` after
    `between()`, within `PROVIDER_CALL_SECONDS`: `OtherHosts` 409
    `calendar_sync.caldav_other_host` with `details.hosts` (≤ `MAX_ORIGINS`, 3; she
    confirms them and connects again), no `sync-collection` 422, `NotAuthorized` 422
    `calendar_sync.not_authorized`, else 502 `ProviderFailed` (`sync/errors.py`); then
    the limit again under the advisory lock `calendar-accounts:<id>` (`between`
    committed; R15-8), and only then the connector and the account. Discovery and a
    CalDAV connect count against the R13c-4 limit (`sync/remote_limit.count`, which
    holds `REMOTE_LIMIT`, `REMOTE_LIMITED`, `LIMIT_CLOCK` for `links.py` too) before a
    server is asked. `set_access` does not verify.
  - Tests: the stub `tests/support/caldav_stub.py` (+ `caldav_stub_dav.py`; https for
    `dav.test`, `home.test`, `other.test`, `private.test`; decision 19's `Switches`;
    fixtures `caldav_stub`, `caldav_egress` in `tests/factories_caldav.py`),
    `test_caldav_{xml,hrefs,discovery,resources,provider,sync,connect}.py`;
    `test_caldav_compatible_server.py` runs with `HERD_TEST_CALDAV_URL`, `_USER` and
    `_PASSWORD`, in CI's job `caldav` against Radicale
    (`deploy/scripts/radicale-test-server.sh`, uv's tool cache, never in the image;
    its dependencies pinned by date, `RADICALE_EXCLUDE_NEWER`). The review's proofs:
    `test_review_task15.py`, `test_caldav_fixes_15.py`.
- Mirror copies (M10 Task 16, decisions 7 and 15, I17, review 16; migration
  `b8d4f2a6c1e3`, no setting; `calendars/sync/{copies,copy_repository,copy_target,
  linking,push_read,withdrawal,remote_deletions,disconnecting}.py`):
  - `calendar_account.copy_link_id` (FK `calendar_link`, `ON DELETE SET NULL`) names
    the account's copy target, a `two_way` link of the same account:
    `PUT /api/calendar/accounts/{id}/copy-target` (`link_id` or null, the account's
    `version`; `copy_target.set_copy_target`: 409 `calendar_sync.account_version_conflict`,
    422 `calendar_sync.copy_target_invalid` for another account's or an unknown link,
    409 `calendar_sync.copy_target_not_two_way`, 409 `calendar_sync.copy_target_unavailable`
    with `details.state` for one not `ok`; a target turning `too_large` or `gone`
    is cleared, audited with `reason`, `withdrawal.unavailable`, M10b-A-5; choosing needs `calendar.sync`,
    clearing not; the old target's copies let go, `withdrawal.let_go`;
    `changing.changed`; `AccountOut.copy_link_id`). Every clearing is audited
    `calendar.copy_target_set` (`withdrawal.TARGET_SET`; `link_id` null also when the
    target is unlinked or its account disconnected, `withdrawal.unlinked`). The
    target's mode stays `two_way`: `links.set_mode` answers 409
    `calendar_sync.copy_target_mode` (R16-5).
  - A copy is an event link with `calendar_event_link.copy` set; `copy_ours` (a check:
    only with `copy`) says it was made here (`copies.ours`, never the remote id's
    form, R16-17). Due (`CopyRepository.due`): a live row, not cancelled, ended ≤ 365
    days ago (`copies.MAX_AGE`) that she takes part in (`copy_repository.takes_part`:
    a series or single event she organises or is invited to and did not decline, or
    an override she alone is invited to, `alone`, copied as a single event under its
    own remote id and `copies.occurrence_uid`, R16-12), seen in full by the lists'
    rule only (`sight.listed_events_sql` ∧ `full_sql(named=False)`, never admin power;
    `tests/test_private_path_google_copies.py`), in no calendar of the account, with
    no event link in any of its links and whose UID no live series of the target's
    calendar holds (`not_held_in`, R16-6; CalDAV refuses a copy over a member holding
    its UID, `calendar_sync.copy_uid_taken`). The push of the target link makes each
    `pending` under `remote_ids.copy_id(account, event, 0)` (review M10b-B-1: a digest
    of account and event in base32hex after `v`, plus the generation; never the
    event's own id, so two accounts on one remote calendar never share a copy; stored
    ids stay, `remote_ids.formed`; making or renaming one forgets its kept deletions,
    `RemoteDeletionRepository.forget_remote`, M10b-A-1) within `PUSH_BATCH`, marked
    with `remote_ids.owner_mark(account)` (Google `extendedProperties.private.herdCopy`,
    CalDAV `X-HERD-COPY`): an object under its id with another mark is `Refused`
    `calendar_sync.copy_id_taken`, and an unknown item carrying another account's mark
    is skipped (`pull_item.FOREIGN_COPY`). `CopyRepository.due` starts from her own
    rows (`taking_part`, M10b-A-3; `_finish` asks it at every round's end that sent
    for the copy target, so a copy due meanwhile is due at once, RC-M10b-6);
    `copies.copy_rows`
    is `local.rows_of` without attendees, her answer, organiser and alarms,
    `HERD_PUBLIC_URL/calendar?event=<id>` appended to the text when set; None once no
    longer due (`takes_part`, the link still the target): `push_read` withdraws it
    there (`copies.withdraw`, counted `copy_no_longer_due`). Copies never count toward
    `MAX_LINK_EVENTS` (`EventLinkRepository.count`, R16-10) and never hold a tombstone.
  - Withdrawal (R16-1/3/5): whatever takes a copy's event link away first keeps its
    remote object in `calendar_remote_deletion` (account, the remote calendar's id, the
    remote id, the last ETag; one INSERT … SELECT per deletion, never a statement per
    event; `core/retention.py` 30 days) and wakes the accounts through the outbox event
    `calendar_sync.copies_withdrawn` (account ids only; handler `calendar_sync_wake`,
    `withdrawal.wake`, locks only accounts in id order, `bring_forward`):
    `removal.delete_outright` and `releasing._empty` (`before_deleting`), archiving a
    calendar (`emptying.empty_calendar` → `before_deleting`), a target let go or
    unlinked (`let_go`, `unlinked`), a no longer due copy (`copies.withdraw`), purged
    tombstones (`EventLinkRepository.purge_tombstones`, the upkeep's `BEFORE`). Each
    round works them off at its start and end (`remote_deletions.work_off`, `BATCH`
    100: `If-Match` where an ETag is known, a refused precondition sent without, 404/410
    done, counted `copy_withdrawn`); one refused for its object (`Refused`, or
    `REFUSED_STATUSES`: a CalDAV 403, 405, 423) drops its row, counted
    `remote_deletion_refused`; a transient failure leaves the rows for the next round
    (`remote_deletion_waiting`, `Round.deletions_waiting`); neither fails the round
    or keeps its links from being read (re-check RC16-3). An account holding some is
    due (`engine._waiting`) unless one failed for now. Disconnecting
    (`AccountService(..., between=session.commit)`) first withdraws them in the
    transaction `between()` commits (`disconnecting.withdraw_copies`: target cleared
    and audited, `let_go` per link, `changing.changed`; RC16-1: nothing is sent while
    a copy's event link stands), then deletes at most `disconnecting.AT_ONCE` (50) kept
    rows, the access included within `PROVIDER_CALL_SECONDS` (RC16-4), after one
    `remote_limit.admit`, forgetting each row sent; the rest stays at the provider
    once the account goes (`docs/KALENDER.md`).
  - Locks (re-check RC16-2): a copy's event link belongs to another person's account
    than its event's calendar, so every path that may delete event rows outright
    takes their copies' event links first (`RemoteDeletionRepository.hold_copies_of`,
    `withdrawal.hold_copies`, `FOR UPDATE` in id order: `before_deleting`,
    `purge_tombstones`, `pull_item` before `rows_of`, `local.delete_local`,
    `local.write_remote`), as a push, a mark and a read-back take an event link before
    its event. Not their accounts: the deleting path may hold its own already, and a
    mark holding one of theirs would wait for it in a circle
    (`tests/test_calendar_copy_lock_order.py`, also a deadlock's retry).
  - Read back (`pull_item` → `copies.pull_copy`): never an event, never a conflict; a
    remote change is overwritten (`partial` set, so `push_read.read` pushes); deleted
    there (`_deleted_there`): not ours, or no longer due at this link, only the event
    link goes (R16-2, R16-8); an organiser's copy `withdrawn` until the event's hash
    changes, then made anew under the next generation (`copies.takes_place_again`); an
    invitee's decline (`InvitationService.respond`) in its own savepoint: a refusal
    counted `copy_decline_refused` and the link goes, a 409 `copy_decline_later` and
    the link's token and page forgotten (`Round.read_again`), the item read again next
    round (R16-4).
  - A new remote item in the copy target only, whose UID names an event outside her
    linked calendars that she organises or is invited to (declined too) and sees in
    full (`linking.match`, `CopyRepository.match`), is linked as a copy under its own
    remote id (`copies.link_matched`, counted `linked`, `copy_ours` false): never sent
    nor deleted remotely, kept while she takes part (`settle_linked`; once not, the
    link goes and the link's token is forgotten, so the object is read as an event,
    R16-7). Google gives `sendUpdates` invitations their own UID, so this mostly
    serves CalDAV and imports.
  - `marks.on_change` also judges copies by `copy_rows`' hash and brings forward every
    account with a target whose person organises the event or is invited to it or an
    override (`CopyRepository.copying_accounts`) and holds no copy of the series yet;
    `engine._waiting` asks `due_for(..., 1)` after a round that copied.
  - Delivery (decision 7): `DeliveryRepository.delivery(event)` (a `two_way`, `ok`
    link of a Google account to a calendar of its person's own personal space, the
    account `active`) makes an address `provider` once the series' event link is
    `synced` (R16-11), `pending` before (review M10b-C-2; `InvitationService.attendees`
    → `Attendees.by_link`, `AttendeeOut.listed(..., by_link=)`); the send that settles
    an event with attendees emits `calendar_event.updated` with no fields
    (`push._announce_sent`); CalDAV, read-only links and anything else stay
    `not_sent`. Frontend: `calendar.attendees.byProvider`.
  - Tests: `tests/factories_copies.py` (`google_for(..., target=, mode=)` a Google
    account per person on the real database, `invite`, `answer`, `synced`,
    `masters_in`), `test_calendar_copies.py`, `_copies_linking`, `_copies_count`,
    `_copies_ours`, `_copy_target`, `_copy_withdrawal`, `_copy_declines`,
    `_copy_unlinking`, `_copy_occurrences`, `_copy_lock_order`,
    `test_calendar_remote_deletion_failures.py`, `test_private_path_google_copies.py`,
    the proofs `test_review_task16.py`, `test_recheck_task16.py`. Task 19's `copy_out` goes into
    `CopyRepository.due` and `takes_part`.
- Overlays (M10 Task 9, `calendars/overlays.py`, `GET /api/calendar/overlays`): open
  tickets' due days, sprints and active automations' next terms in `[from, to)` days,
  stored nowhere, one statement per kind in the module's own repository
  (`ViewRepository.due_between`, `SprintRepository.overlapping`,
  `ManageRepository.terms_between`). Tickets and sprints of `member_space_ids` only
  (never admin power, no audit); automations by `automations/sight.py` and only in a
  member space or one's own. Paged by (starts_on, kind, id), automations within a day
  by their term (`at`); a term's day is the viewer's (`time_zone`) whose midnights
  hold it (`_day_of`, rising with the instant; computed in Python, as PostgreSQL's
  zone names lack tzdata's links), the cursor bound to it. Private events never show
  (`tests/test_private_path_overlays.py`); done/cancelled tickets do not either.
- Free/busy (M10 Task 5, `calendars/freebusy.py`, `busy_spans.py`,
  `freebusy_repository.py`, `slot_search.py`, `availability_router.py`;
  `POST /api/calendar/freebusy` and `/free-slots`): busy is no content, answers carry
  instants only (schemas checked in `tests/test_freebusy.py`). A person is busy by
  events of her personal space's `local` and `external` calendars
  (`freebusy_repository.PERSONAL_BUSY_KINDS`, `BusyRow.owners_busy`; a subscription's
  make nobody busy, M10a-A-1), events she organises and events she is invited to and
  did not decline (per row: an override's own attendees), `busy` and not cancelled
  only, private ones too (times only); never by sight (`sight.py` is not asked). The
  window is widened to the 5-minute grid before loading; spans are rounded outward,
  merged and only then cut to the window (a narrow window tells no minute). One
  statement loads the rows of all people (`busy_rows`, the people each row concerns as
  a column); `busy_spans.spans_of` expands each row once through `expansion.effective`
  (an all-day row once per zone of its people, `app_user.time_zone`, else UTC) under
  one `Budget`: its work bounds the query (422 `calendar.window_too_dense`), its
  occurrence cap (2,000) each person alone: a denser person is named in
  `not_computable` (free slots: `not_considered`, the slots laid for the others) and
  nobody else's answer changes. Agents are always free; ids that are no active person
  or agent the directory shows the asker are left out. `except_event` and
  `except_occurrence` (both routes, Task 12a, `freebusy_except.py`): the named row and,
  for a series, its overrides are left out, each only when the asker sees it in FULL
  by the lists' rule (`listed_events_sql` ∧ `full_sql(named=False)`,
  `FreeBusyRepository.rows_of`, one statement; never admin power); with
  `except_occurrence` (a naive wall time, as PATCH's `occurrence`) and a series named,
  only that occurrence is dropped (added to `spans_of`'s `taken`, under the same
  `Budget`) with an override standing for it; anything unseen or mismatched is ignored
  silently, a malformed occurrence is a schema 422 for everyone
  (`tests/test_freebusy_except.py`, `test_private_path_freebusy.py`). `directory.read`, ≤ 50 people,
  ≤ 62 days, 60 queries per asker in 10 minutes for both routes together
  (`core/ratelimit.RateLimiter` with `window=`, key `long:freebusy:<principal>`,
  judged at the wall time `freebusy.LIMIT_CLOCK`, a `core.clock.WallClock`; 429
  `calendar.freebusy_limited`, counted; `freebusy.count` commits). A run's step counts
  with `count(..., run=True)` (`slot_search.find_slots(..., run=True)`) inside its
  transaction (`RateLimiter.admit`) under the asking person's runs' own key
  `long:freebusy-agent:<principal>`, `freebusy.RUN_LIMIT` (30) in the same 10 minutes:
  all her agents together, never her own 60, and her requests never wait on a step's
  lock of the key. The routes are POST reads, exempt from the write limit.
  `slots.free_slots` is pure (working hours as wall times of a zone, `zones.localise`
  per day; slots of a multiple of 5 minutes, else 422 `calendar.invalid_duration`, laid
  from each gap's start on the grid; every page reads the whole range and continues
  from the last slot's end, so pages are one long page). `app_user.time_zone` (IANA or
  null) is set in `PATCH /api/auth/me` (null clears it; 422 `users.invalid_time_zone`)
  and in the profile (`features/profile/TimeZoneSection.tsx`).
- Agents read calendars (M10 Task 18, decision 20; `calendars/agent_sight.py`,
  `agent_sight_repository.py`, `agents/toolbox/calendar_reading.py`,
  `calendar_free_time.py`): `list_calendars`, `list_events` (≤ 62 days, pages of 50),
  `read_event`, `find_free_time`, all level 1 READ taking a `CallContext` (in FULL
  sight `read_event` names `version` and an override's series and occurrence,
  `list_events` `occurrence=<recurrence id>` or an override's `series id=`: what
  `update_event`/`invite_external` take; busy lines nothing, review M10c-A-2)
  (`find_free_time` a `ToolContext`: it needs the place). `agent_sight.for_call(session,
  actor, location, alone_with=await ctx.alone_with())` decides what they see (plain
  values: `calendars` never imports `agents` for it; its SQL is the repository's and
  `sight.py`'s, `test_event_scope`'s no-SQL guard lists it; `CallContext.alone_with()`
  is None, a run's `ToolContext` names the asker at the place `ALONE`): the lists' rule
  (never admin power, never the named way) ∩ `ai_space_ids(org, location)` in the
  statement (`window.list_window(among=, judge=)`, the clause in `sight.window_sql`; a
  judge is refused with `space_id` or `query`), then per row, **before** the space's
  rule, whether it is the asker's own (`Shown.personal`: a personal space, or FULL for
  her only as organiser/attendee). Own: as she sees it only alone (each line "(yours)",
  the whole result sets `Reads.personal`, journaled `read.personal`, not in
  `MARKS_LINES`), else BUSY; of a space: the space's rule within the run's read scope,
  private always BUSY. A row read by its space's rule notes its space in `Reads.spaces`
  (leak rule, rights check, strictest policy); an own row only in `Reads.own_spaces`
  (journaled `read.own_spaces`, replayed; the strictest policy alone: she need not read
  that space, the mark says who may read the row). Alone with her, rows of hers left
  out for the run's scope are counted on `list_events`' first page (a count only; it
  marks the run like her own rows, `read.personal`). Attendees by name or "external
  attendee <n>" (also for a name that holds `@`), kind, role, answer; never an
  address.
  `find_free_time`: `slot_search.find_slots(..., run=True)`, refused where a guest reads
  along (`scope.guest_reads_along`), errors by code only; not over `/mcp`. Tests:
  `test_agent_calendar_*.py`, `test_agent_free_time.py`, `test_private_path_agents.py`.
- Calendar over `/mcp` (M10 Task 20, decision 21): `mcp_tools/exposed.READ_TOOLS`
  holds `list_calendars`, `list_events`, `read_event` (the catalog's runners, for every
  token mode and agent tokens within their grants; an agent token's calendars are its
  agent's spaces where its responsible person is a member too, never by her admin
  right); never `find_free_time` or a calendar write. Their catalog descriptions hold
  for a run and a token alike (no place named). `TokenContext.from_outside` (a `CallContext` property, False
  elsewhere) makes `calendar_reading._sight` call `agent_sight.for_client(session,
  actor, location)` instead of `for_call`: the token's actor as it is (its read scope
  is the token's spaces ∩ policy), nothing is the person's own (`personal` always
  False, no mark, no `(yours)`), so a row shows by its space's rule within the scope
  (`sight.of(..., attends=False)`): private always BUSY (her own token too), a row she
  only organises or attends outside the spaces she reads there NONE (absent, `read_event`
  answers like an unknown id), her personal space a space like any. Linked
  (`external`) calendars never: `agent_sight.SERVED_OUTSIDE` (`local`, `subscription`) passed as
  `kinds` to `window.list_window` (`sight.window_sql`'s `Calendar.kind` clause) and to
  `AgentSightRepository.calendars`/`find`. `mcp_tools` imports the tools, never
  `agent_sight` (`test_agent_calendar_sight_only.IMPORTERS` unchanged). Tests:
  `test_mcp_calendar_tools.py`, `test_mcp_calendar_reach.py`, `test_private_path_mcp.py`.
- Agents propose and write events (M10 Task 19, decision 20, I18; migration
  `d6e1a3f7b9c2` on `c3f7a9e1d5b8`; `agents/toolbox/{calendar_write_args,calendar_write_checks,
  calendar_writing}.py`):
  - What a call finds is what the reading tools see (`calendar_reading.sight_of`): a
    calendar `list_calendars` names, an event `read_event` shows in FULL; a BUSY one
    answers `PRIVATE` (`event.private`), never touched; anything else `NOT_FOUND`.
  - `propose_event` (level 2, PROPOSE, `CALENDAR_READ`): no run rights at the
    calendar; `ProposalService.propose(actor, calendar, …)` (`calendars/proposals.py`,
    `proposal_{models,repository,router,schemas}.py`) stores a `calendar_event_proposal`
    for the asking person alone (people and agents only, ≤ 50; `copy_out` from the run's
    reads), told once by the notification `event_proposal`
    (`notification.event_proposal_id`, announced as the agent;
    `messaging/activity_proposals.py`, listed while open and not expired). Routes
    `/api/calendar/proposals` (guard `session`; anyone else's id, an admin's too, 404
    `event_proposal.not_found`): list (`from`/`to`, open ones only), get (also her
    decided ones until they go: `state`, `event_id`, review M10c-A-6), `accept`/`reject` at
    `version` (409 `event_proposal.version_conflict`/`decided`/`expired`). Accepting
    makes the event through `EventService.create` as her, with her rights then (a
    refusal keeps it open), organiser her, the AI mark set, its `copy_out` kept. Open
    ones expire after `EXPIRES_AFTER` (14 days); rows go 30 days after `expires_at`
    (`core/retention.py`). Schemas are `EventProposal*` (page proposals own
    `Proposal*`).
  - `create_event`/`update_event` (level 3, WRITE, `CALENDAR_WRITE`): a team calendar
    needs `agent_write_policy = direct` (else `PROPOSE_INSTEAD`), `calendar.write` for
    the run's actor and `linked_writes.write_refusal(ctx.session, ctx.actor, calendar)
    is None` (also `propose_event`; a linked calendar only through her `two_way` link
    that is `ok`, else `calendar.read_only`), and is written with the run's actor,
    released or not. Her own, for writing, is a calendar of her personal space only
    (`AgentSight.own`; an event she only attends or organises in a team calendar is
    the space's, by its rule or not at all, review R19-2): only at the place `ALONE`
    (`OWN_ONLY_ALONE`) and always after her release (`ctx.owed.release`); then
    `AgentSight.writer(space_id, released=True)` gives her actor narrowed to exactly
    that space (`_narrowed`: her principal, `read_scope` and `write_scope` that one
    space, so admin power stays capped; the principal stays hers, as M10b-A-4 compares
    it), never an unscoped actor for writing (R19-4). No tool passes
    `AgentSight.reader` to a service (`test_agent_calendar_sight_only`).
    Attendees people and agents only (`ADDRESSES_REFUSED`); `update_event`'s list
    replaces people and agents and keeps addresses, on the row the scope names: with
    `scope=this|following` and no other field it first makes the override or the split
    part through `EventService.update`, as a person's PATCH does (an occurrence with an
    override already: 409 `event.occurrence_overridden`, named by its own id; review
    M10c-A-5). The audience: a team calendar
    `writing.leaks_into`, her own `carries_draft`, and every person reached must read
    every space the run read (`ScopeRepository.read_by_all`, else `LEAKS`): those
    invited now, those already invited, the organiser (a person) and, for
    `scope=all|following`, the people of the overrides it reaches
    (`AttendeeRepository.people_reached`, R19-3). A replay makes no second event
    because the journal holds the committed step; the UID `ctx.key(...)@agent.herd`
    is only a backstop (a second create is 409 `event.uid_taken`).
  - `invite_external` (level 4, `floor=Grant.CONFIRM`: never looser than confirm):
    addresses only to her event in a calendar linked `two_way` with Google
    (`DeliveryRepository.delivery`: `PROVIDER` or `PENDING`, the next round tells them;
    `NOT_SENT` is `NOT_DELIVERED`); the release binds event, version and addresses; it
    passes the run's `copy_out_for(ctx)` (RC19-1).
  - I18: an `external` calendar is the data location `external`: `copy_out_for(ctx)`
    (`agents/read_policy.reads_allowed_at`, shared with `step_checks.policy_allows`)
    refuses a run whose read spaces' strictest policy excludes it (`LINKED_REFUSED`);
    what it writes elsewhere gets `calendar_event.copy_out = false`, which mirror
    copies skip (`sync/copy_repository`). A run's write only ever lowers it
    (`EventService.update(..., run_copy_out=)`, `InvitationService.set_attendees(...,
    run_copy_out=)`, `EventRepository.mark_copy_out`/`lower_copy_out`: over a series its
    overrides and split parts too, R19-1/R19-3); only a person's change (`run_copy_out`
    None) sets it true again. An accepted proposal passes the proposal's value. A new
    override (`series.add_override`, also an import's `import_rows.override_row`) and
    the part a split makes (`series_split`) take `copy_out` and `created_by_run_id`
    from the row they come from (review M10c-A-1/A-4); a person's write then frees the
    rows it wrote.
  - The AI mark `calendar_event.created_by_run_id` (no foreign key) shows as
    `EventOut.by_agent` (FULL sight only, never the run's id, R19-6; `EventView` says
    „Von einem Agenten angelegt“). `update_event` leaves no mark on the event: the
    release and the run's journal are the record (R19-7, `docs/AGENTEN.md`).
  - `personal_step.run_tool` catches `ReleaseFirst` outside the personal mark too; an
    unmarked call takes no savepoint of its own (a calendar write asks in
    `writing.effect` before it writes anything, R19-12).
  - Proposals of an archived calendar are in no list and no activity and expire
    (`proposal_repository.open_page`, `activity_proposals.seen`, R19-9). A decision
    emits `activity.changed` for her (`withdrawn_as`); `notification.created` and
    `activity.changed` invalidate `calendarKeys.proposals` (R19-11).
    `EventProposalOut` carries `created_at` and each invitee's `name`
    (`ProposalService.names`, `DirectoryRepository.names`: a person the directory
    shows her, an agent only by `directory.nameable`; null otherwise, RC19-2), and `ProposalCard` shows
    what accepting makes: the rule in words (`proposals/words.ts`), the private mark,
    the text folded, the invitees counted with their names on demand (R19-5, R19-10).
  - Frontend `features/calendars/proposals/` (`queries.ts`: `useProposals`,
    `useDecideProposal`; `ProposalCard`, `ProposalStrip` above the view in
    `CalendarPage`); the activity words `event_proposal` and opens its day
    (`calendarTarget`). Tests: `test_event_proposals.py`,
    `test_agent_calendar_writing.py`, `test_agent_calendar_writing_outside.py`,
    `test_private_path_agent_writes.py`, `test_event_proposal_schema.py`,
    `test_review_task19.py`, `test_recheck_task19.py`, `test_agent_calendar_linked_writes.py`
    (the tools under M10b-A-4/A-5 and the deliveries).
- Calendar page (M10 Task 10, `frontend/src/features/calendars`; the plan's
  `features/calendar/` is this one folder): route `/calendar` (`search.ts`: `space`
  the named way, `view` month|week|day|agenda, `date`), sidebar „Kalender“ under
  „Arbeit“, a „Kalender“ link in a space's tabs. Own components, no calendar or date
  library: `dates.ts` (plain `YYYY-MM-DD` days on UTC dates; `weekStart(locale)` from
  `Intl.Locale` week info; a view's window = its days' starts in the viewer's zone,
  `dayStart` moves a skipped midnight on; an all-day occurrence floats on 00:00 UTC, so
  its days are the same in every zone), `layout.ts` (`columns` for overlaps, wall
  minutes per grid day, `byDay`), `views/` (MonthView: WAI-ARIA grid, roving tab stop,
  arrows/Home/End, Enter opens the day, 3 events then „+N weitere“; TimeGrid for week
  and day; AgendaView pages with „Weitere Termine laden“; `EventChip` a button whose
  name starts with its visible text; the month shows events first, then at most one
  overlay line, the rest in „+N weitere“). The viewer zone is the profile's
  `time_zone` (`zone.ts`, `useCalendarZone`; the browser's while it has none or one
  the browser does not know; decision 9 as changed in Task 12a), named on the page
  with a link to the profile when the browser's differs (`ZoneNote.tsx`); the first
  sign-in without one PATCHes the browser's zone from the app shell, once per browser and
  person, never from an unattended tab (`profile/zoneOffer.useOfferZone`; localStorage
  `herd.calendar.zoneOffered:<id>`, marked on success or 422, and whenever a stored zone is
  seen).
  `queries.ts`: `useCalendars`, `useSpaceCalendars`,
  `useWindow` (pages of 100; grid views fetch page after page, the agenda on request;
  the last answer stays while the next window loads, so a view stays mounted and the
  month keeps its focus; a 422 `calendar.window_too_dense` keeps what loaded; calendar
  queries never retry a 4xx, `retryCalendar`). `sources.ts` words calendars
  (`name.ts`), tones them (`display.ts`, eight fixed tones as edge and dot only) and
  takes their abilities from the space's `my_role` (`calendarAbilities`; none, and a
  default named „Standardkalender“, until the spaces are known). Hidden calendars live
  in localStorage (`visibility.ts`, a refused write keeps them for the page) and are filtered from the loaded window (never
  `calendar_ids`, no refetch: events of calendars the list does not hold stay, named
  „Kalender“). Tones in `display.ts` keep ≥ 3:1 against page, muted and accent in
  both themes.
  Opening an event shows `event/EventView` (Task 11; see the next bullet). `search.ts`
  also takes `event` (+ `occurrence`, the start instant of one occurrence) and
  `subscription` (a subscription calendar's id): `linked.ts` opens the event from the
  window (an override of it too), else from its stored row, or the subscription's
  dialog, then takes the keys out of the address (replace); a series named without
  `occurrence` that the window lacks moves the address to its next live occurrence from
  now, else its last (`linkedSeries.seriesOccurrence` over one's own events of its
  calendar, `mine`, in steps up to two years; `queries.useSeriesOccurrence`, key outside
  `calendars`), and with none found opens as itself (`EventView` `whole`: no times, no
  editing), never its stored first occurrence (RC-M10a-7); `opening.useOpening` holds
  the opened event, its `found` and the window's read. The activity's „Öffnen“ on the
  four calendar reasons leads there (`activity/CalendarSentences.calendarTarget`,
  M10a-C-8). Dialogs opened
  from state return the focus through `focus.useReturnFocus` (`onCloseAutoFocus`): to
  what opened them, else to the period's heading (`Toolbar`'s `h2`, `tabIndex=-1`),
  which also takes the focus when a day opens (M10a-C-2/C-6). `useViewerZone()`
  (`zone.ts`) is the read-only zone (profile, else browser); the activity's calendar
  times use it and name it where the browser's differs (M10a-C-3).
  `calendar.changed` → `calendars/live.ts` (`calendarEventKeys(spaceId)`: lists,
  the space's list, every window, events); keys in `calendars/keys.ts`.
- Event dialog (M10 Task 11, `features/calendars/{event,recurrence,attendees}`):
  `event/EventView` (one opened occurrence: `GET /api/events/{id}`, its series for an
  override, its attendees; „Bearbeiten“/„Löschen“ only with `calendarAbilities(my_role)
  .write` and full sight: not `redacted`, attendees not 403 `event.private`, and not
  `held` (`event/heldState.heldOf` reads `EventOut.held`, `event.organised_elsewhere` |
  `calendar_sync.lossy_read`: no edit, delete or attendee editor; `HeldBusy` says why
  and offers „Als belegt zeigen“, PATCHed at once on the opened row, `scope=all`,
  M10b-C-1)),
  `EventDialog` („Neuer Termin“ in the page header where some listed calendar is
  writable; attendees are PUT after the create, a failed PUT keeps the event and says
  so), `EventEdit`/`EventForm`/`EventFields` (react-hook-form, checked as the
  `EventCreate` body plus `form.problemsOf`). Pure: `event/form.ts` (wall dates and
  times in the event's zone, all-day first/last day;
  `EventValues.loaded`, the opened instants, used by `instantOf` while the fields
  still show them, so the end-before-start check and `boundsAt` work on instants on
  the day the clocks go back; `zonedToIso` reads a doubled wall time as the first, as
  the server does (the automations' `zoned.ts` too, and a skipped one moves on by the gap,
  as `localise` does, audit AU6-3; the automations form keeps a one-off term's loaded instant the same
  way, `AutomationValues.loadedAt`); `clock.ts` names the zone time where the clock shows a time twice,
  and `layout.segmentOn` gives a box at least its real length (M10a-C-5); `moveStart` keeps the length and,
  only when creating, lets a one-day weekly rule follow), `event/change.ts` (`kindOf`
  single/series/override, `targetOf(choice)`: an override's „nur dieser“ is its own
  row `scope=all`, its „folgende“/„alle“ go to the series at the override's
  `recurrence_id` and the series' version; `changeOf` sends the version and only what
  changed: with `scope=all` the times move the series' first occurrence by the opened
  occurrence's move; `ruleOf` sends a rule only when the person set one (`ruleIsNew`,
  the form alone at one anchor) or ticked all-day on or off (the end in the new kind;
  never for `this` or an override's own row): a rule left as it was is moved by the
  server; one set moves with the start (weekdays and
  UNTIL by the days moved unless chosen, a month's day from the moved start, or as the
  form read it at `Target.ruleDay` when the start keeps its day); a custom rule stays,
  leaving it also sends `rdates: []`). An override's rule is read at its
  `recurrence_id` (`form.ruleAnchor`). `event/ScopeDialog` asks this/following/all on
  save and delete; a new rule blocks „nur dieser“; `following`/`all` with a new rule
  or times show the `dry_run` counts before saving, and a 409 of the dry run reloads
  like one on saving (`onPreviewConflict`); a change that makes a series public again or
  lets it take place again says, for `following`/`all`, that private and cancelled
  exceptions stay so (`ScopeDialog` `reopens`, review A-3). `recurrence/rrule.ts`:
  form ↔ RRULE (daily, weekly on days, monthly on the start's day, n-th or last
  weekday (never a fifth: `monthlyChoices` offers it as the last, `-1XX`, a stored
  `5XX` is custom; `monthlyShown`), yearly, also with the start's BYMONTH/BYMONTHDAY written out;
  never/until/count; UNTIL a date when all-day, else the day's end in the zone as
  UTC; an UNTIL instant before the start's time of day (`Anchor.time`) reads as the
  rule's last occurrence before it, a part split off); anything else, and every
  series with RDATEs, is „Eigene Regel“ and never sent unless the person picks
  another kind. Writes do not await their
  invalidations; a dry run is a counted write, so its key (`keys.dryRunKey`,
  `['calendar-dry-run', …]`) lies outside `calendars` and it never refetches
  (`staleTime: Infinity`); an event deleted as a whole is not refetched, one after a
  refused delete is. The opened occurrence follows the event (`event/live.ts`, M10a-C-1): a single event's
  or an override's times from its stored row, a series occurrence's from the window by
  its recurrence id (`inWindow`, `currentOf`); one the window shows as an override made
  since shows the override's row (`live.movedTo`, `useEvent(id, { keep: true })` so an
  open form stays, `changedSince` compares row ids too; RC-M10a-6). „Bearbeiten“,
  „Aktuelle Fassung laden“ and a 409's reload of a series occurrence wait until the
  window was read at the row's version (`event/step.ts`: `useWindowRead` notes the
  row's cached version when the window's fetch begins, from the query cache's own
  events, never renders; `inStep`; `useStepGate` asks the window again, says „Der
  Kalender wird neu geladen …“ and, when the window fails, says so and opens nothing;
  RC-M10a-5). One that is gone, or an event 404
  `event.not_found`, shows „Diesen Termin gibt es so nicht mehr.“ with „Schließen“
  (`ViewNotes.Gone`). The edit form holds the event and the occurrence as opened
  (`EventView` keeps both in state; a refresh never remounts the form): when the live
  version or the occurrence's times differ it says so and offers „Aktuelle Fassung
  laden“ (which takes both); 409 `event.version_conflict` refetches,
  then re-keys the form with the fresh event and says so; respond likewise. A single event's weekly rule
  follows its start in the form as when making one. Attendees: `attendees/{AttendeeList,AttendeeEditor,Attendees}`
  (directory search with `directory.read`, groups filtered by `DirectoryCombobox`'s
  `accept`; addresses with an optional name; the whole list PUT at the event's
  version; `not_sent` addresses „nicht zugestellt“, and `Attendees` then links the event's
  `.ics`, `eventIcsUrl`, Task 7b; `pending` „wird über Google zugestellt“ without it
  until the round sent the event, `provider` „über Google zugestellt“, M10b-C-2),
  `AnswerButtons`; the activity answers an invitation after reading the event's
  version and refuses when its times moved since the entry (`useAnswerInvitation`,
  `InvitationMoved`). The private mark
  is editable by the organiser or with `calendar.manage` (from `/auth/me`). An event
  whose zone the browser does not know is read in the viewer's zone (`form.valuesOf`,
  `change.baseWall`, `timeline.pickInterval`; `form.unknownZone` → a note in
  `EventEdit`), and no zone is sent unless one is chosen.
- Calendar UI of M10 Task 12a (`features/calendars/{availability,overlays,reminders}`,
  each with its own `queries.ts`): `reminders/Reminders` in `EventView` (one's own,
  ≤ 3 presets, PUT at the event's version, 409 refetches and keeps the choice, 404
  hides it; none at creation). `availability/` (only with `directory.read`):
  `FormAvailability` under the create and edit forms (`EventForm` children may be a
  function of the form), people from `people.ts` (organiser/„Du“ first, declined
  left out, addresses only named, ≤ 50), `useFreeBusy` (key `calendar-freebusy`,
  outside `calendars` so live refresh never spends the 60-per-10-minutes limit; 60 s
  stale) for every day the event touches in its zone (`isZone` else the browser's;
  free/busy said only when the answer covers the event as the form holds it), bars
  of the first day `aria-hidden` with an sr-only list; editing sends `except_event`
  (the edited row's id) and, for an occurrence of a series that is no override,
  `except_occurrence` (`availability/queries.LeftOut`) to both routes; `FindTime` dialog → `SlotList`
  (`useFreeSlots` keyed by a round per press, `gcTime` 0: each search asks anew;
  starts at max(day start, now rounded up to 5 minutes), a range that is over is said,
  not asked), `timeline.ts` (pure: bars, `hourMarks` on 23/25-hour days,
  `searchProblem` mirrors the server's codes, `pickInterval` moves the form like
  `moveStart`). `overlays/`: switches per kind (`herd.calendar.overlays` holds the
  kinds switched off; automations only with `ai.use` or `agent.manage`; none on: no
  request), `useOverlays` through `queries.useLoaded`, `overlaysByDay` →
  `ViewProps.overlays` (week/day in the all-day row, agenda up to the last loaded
  day; none during a title search; „Keine Termine“ only with none listed),
  `OverlayChip` links to ticket, sprints or automation; `ticket.*`, `sprint.changed`
  and `automation.changed` also invalidate `calendarKeys.overlays`. Every
  `calendar.*`/`event.*` literal in `backend/app` is worded or on the commented
  `NOT_ANSWERS` list (`calendars/errors.test.ts` reads the backend through
  `import.meta.glob`; `vite.config.ts` allows `backend/app` under Vitest only).
- Calendar UI of M10 Task 12b (`features/calendars/{manage,transfer,subscriptions,feeds,admin}`,
  each with its own `queries.ts`): `calendarAbilities(my_role, kind)` gives `write`
  to `local` calendars only, so subscription and external calendars never offer
  „Neuer Termin“, edit/delete or a target (the list marks them „Abo“/„nur lesen“).
  The page header's „Kalender verwalten“ (`manage/CalendarActions`: new calendar and
  subscribe in `sources.moderated` spaces, own personal space first; „Feeds …“ with
  `calendar.feed`) and a menu per listed calendar (`manage/CalendarMenu`: export link
  `transfer.calendarExportUrl`; with moderate: import (local), „Abo verwalten …“
  (subscription), edit, archive (never a default)). `manage/form.changesOf(opened,
  values, version)` sends only what changed against the opened row, so a 409's
  reload takes only the version and keeps the input, and `changedMeanwhile` names the
  fields the fresh row changed; a named default's empty name is refused in words
  (`nameProblem`; the API cannot null a name). Import posts the raw file
  (`text/calendar`), the result in a `role="status"` with every skipped code worded
  (`calendars.importSkipped.<code>`, else `transfer.unknownCode`; any 413 is
  `import_too_large`). Subscriptions show only `host`; `useSubscriptions` asks again by
  `pollDelay` (every 5 s while one is due, else when the earliest comes due, ≤ 1 h);
  `subscription.http_<n>` is worded with its status. Feeds: the token and Basic user
  (the feed id) only in `FeedsDialog`'s state until „Fertig“ (closing otherwise asks
  first); a TOTP code field when `useTotpStatus().enabled_at`. Mutations carrying a
  secret (feed creation, subscribe, a subscription's update) have `gcTime: 0`, as
  access tokens. The admin page `/admin/calendar` (`calendar.manage`) PUTs only the
  switches the person touched that differ from the stored row as it stands now
  (`settingsBody(stored, touched, version)`, review M11 R7-2: a switch she left alone is
  never sent; untouched ones show the stored row, also after a 409's reload), asks before switching feeds
  off only when she did, shows a refusal in that dialog and invalidates `/auth/me`. The event's `.ics` link is in `EventView`
  (`attendees/queries.eventIcsUrl`). e2e `tests/calendar-transfer.spec.mjs`:
  `global-setup.mjs` serves `e2e/fixtures/ics/*.ics` over https on public port + 8,
  listening before anything else starts (`listenOn`: a taken port fails in words)
  (`HERD_CALENDAR_ALLOWED_HOSTS=localhost`; `calendar-helpers.mjs`, whose
  `clearSpaceCalendars` the spec runs afterwards).
- Calendar UI of M10 Task 17 (`features/calendars/{accounts,conflicts}` and
  `admin/{CalendarApps,GoogleAppDialog,AccountOverview,appsQueries}`; pure logic in
  `accounts/{state,modes,caldav,copyTarget}.ts`, `conflicts/{kept,keptTimes}.ts` and
  `recurrence/words.ts`): routes
  `/calendar/accounts` (`search.calendarAccountsSearch`, `status` the OAuth return,
  worded under `calendar.accounts.consent.*`, kept on the page and taken out of the
  address once shown, `onStatusShown`) and `/calendar/conflicts`; offered by
  `/auth/me` (`calendar.sync`: connect, pick, sync now; letting go and her own pause
  without it; `calendar.manage`: the admin sections). `accounts/queries.ts`:
  `useAccounts` and `useLinks(account)` ask again by `state.pollDelay`;
  `useRemoteCalendars` (key `remoteKey`, `['calendar-remote', id]` outside
  `calendars`, `gcTime` 0, never retried or refetched: the provider is asked, 30 in
  10 minutes, only when the picker opens); `useLinkedCalendars` (a map calendar →
  `LinkedCalendar` {link, account}, so `calendarAbilities(my_role, kind, mode, state)`
  gives `write` to an `external` calendar only through her own `two_way` link in state
  `ok`: another person's linked calendar, an admin's view included, and one too large
  or gone are read-only, M10b-A-4/A-5; the list marks it „verknüpft“, and
  `CalendarList.syncSign` adds a link to the accounts page while its account is
  paused, failing or to be connected again, or the link is too large or gone,
  M10b-C-9; `CalendarInfo.busyOnly`, a link `busy_only` or not known to her, words an
  untitled event „Belegt“, `display.eventTitle`, M10b-C-7; `lib/errors.detailText`
  words `calendar.read_only` by `details.state`);
  `useLinkMutations`, `useCalendarApps` (`GET /api/calendar/apps`, Task 17's one
  backend route: `id`, `name`, needs `calendar.sync`). Every account answer carries
  `app_name` (the Google app, null for CalDAV; `sync/account_view.accounts_out`, one
  statement a page, `account_app_repository.py`), so `state.accountTitles` names
  several Google accounts by their app when each differs, else „Google 2“. A link whose
  calendar is not listed is named by `names.remoteName` (a CalDAV collection's last
  segment, else „Verknüpfter Kalender“), never its address. `accounts/mutations.ts`:
  secret-bearing mutations (`connect`, `setAccess`, `createGoogle`) and `discover` (an
  address may hold credentials) have `gcTime` 0; password fields start empty
  (`new-password`) and nothing stored comes back. Sync now, pause and an app's removal
  reload on any answer and offer „Aktuelle Fassung laden“ on 409 (a paused account is
  not polled); `useGoogleConnect` remembers the account it made per app, so pressing
  again after a failed authorize asks consent for it and makes no second. States
  (`state.stateOf`): a Google account `needs_reconnect` with no code waits for consent,
  `paused` with `calendar_sync.paused_by_person` is her own pause. CalDAV
  (`CalDavConnect`): discovery without credentials → the origin confirmed (redirects
  said) → user name and app password; 409 `calendar_sync.caldav_other_host` lists
  `details.hosts` (`caldav.otherHosts`) and resends with them only after „Auch diesen
  Server bestätigen“ (`withHosts`; null beyond 3 origins, then no confirm and
  `caldav.tooManyHosts` in words); `caldav_no_sync_collection` gets its own note; each
  step takes the focus (the origin found, then the user name). The J1 note (`PrivacyNote`, `role="note"`) sits in the connect dialog and
  the picker. A mode change to or from `busy_only` or away from `two_way` (it empties
  the calendar since M10b-A-2) asks first (`modes.emptiesOnChange`, worded by
  `modes.changeQuestion`, RC-M10b-3);
  disconnect and unlink ask keep or remove (`ReleaseDialog`, keep the default; it says
  what happens at the provider, `releaseText` from the target's `provider` and
  `copies`: her events stay, the invitations' copies go, a Google access is revoked,
  unsent changes never arrive, M10b-B-6/C-5; once
  let go the focus goes to its `fallback`, the account's heading, else the page's
  through `focus.PageFocus`, provided by the calendar, accounts and conflicts pages;
  `PageHeader`'s `headingRef`). An `external` calendar's menu offers „Verknüpfung lösen
  …“, never archive; the page header's menu links „Verbundene Kalender …“ with
  `calendar.sync`, while a listed calendar is `external` (`sources.hasExternal`) or
  while she holds any account (`accounts/queries.useHasAccounts`, M10b-C-8), and
  the conflicts page links back. Conflicts: the kept version read-only (`keptView`:
  the event's rows, a series with its first occurrence's end, an all-day one's days,
  its rule in words through `recurrence/words.ruleWords` or „Eigene Regel“ with the
  rule as code, extra and left-out dates and her answer `own`; each override its own
  block of what differs from the series, its time only if moved, named by the
  occurrence, an all-day series' by its day), „Termin öffnen“ while `event_id`,
  „Erledigt“ deletes and moves the focus to the next card's heading (else the page's). The activity's `calendar_sync`
  „Öffnen“ (`activity/syncTarget.ts`) leads to the conflicts when only conflicts wait,
  else to the accounts. `/admin/calendar` adds Google apps from the template (the
  callback copied with `Callback`'s `copyLabel`; „Ändern …“, `GoogleAppEditDialog`,
  PATCHes only what changed against the listed app at its version, a typed secret
  alone, `gcTime` 0, M10b-C-4; `oauth_client.in_use` worded with `details.accounts`,
  the count, and that their people disconnect them) and the overview table (`user_name`, state worded as the
  person's, the next sync only while active or failing). e2e `tests/calendar-sync.spec.mjs` against
  `tests.support.caldav_stub_process` (public port + 9, Host rewritten to `dav.test`,
  `POST /_stub/retitle`). Each account card's „Ziel für Einladungen“
  (`accounts/CopyTarget.tsx`, Task 16's `PUT …/copy-target` at the account's version
  through `useAccountMutations().copyTarget`) offers the account's `two_way` links in
  state `ok` (M10b-A-5) and
  „keins“ (`copyTarget.copyChoices`), choosing only with `calendar.sync`, clearing
  always; any answer reloads the accounts (a 409 version conflict keeps her choice to
  apply again, a 403 reloads `/auth/me`), and a mode change reloads them too; a mode
  change Task 16 refuses for the target (409 `calendar_sync.copy_target_mode`) keeps
  the mode and is worded by its code, else generically.
- Drive connections (M11 Task 3, decisions 3–7, 25; migration `c7e2a4f9d1b3`;
  `modules/drive/{models,repository,accounts,account_router,admin_router,schemas,
  consent,ending,notifications,notice_repository}.py`):
  - `drive_account`: `owner_id` XOR `space_id` (a team or open space), `connector_id`
    (`SET NULL`: `shown_state` reads `needs_reconnect`), `label`, `google_sub_hash`
    (`drive/identity.py`: `<key print>.<HMAC>` under `HERD_SECRET_KEY`, the previous
    key counts, an unknown one is learned anew; never the Google id), `state`
    active|needs_reconnect|paused, `pause_code` switch_off|user_deactivated,
    `last_code`, `version`. At most 3 a person, 1 a space, counted under the advisory
    lock `drive-accounts:<owner or space id>` (409 `drive.account_limit`).
  - `AccountService`: connecting holds the switch `FOR SHARE` (`standing_held`,
    `may_connect`; a space first through `reach.space_repository(...,
    connecting=False)`, so an unseen space is 404 before any 403), makes the OAuth
    connector and the row `needs_reconnect`, and starts the flow. By id (`_reach`): a
    person's row is hers alone (anyone else, an admin too, 404
    `drive.account_not_found`), a space's 404 to whoever cannot read the space and
    needs `drive.moderate` to change; `version` else 409
    `drive.account_version_conflict`. Lists use `member_space_ids` (never admin
    power); `admin_list`/`admin_disconnect` need `drive.manage` and never use one.
    Which connection serves a call is decided where it is used (`attaching.usable`,
    `details.candidates`, `search_plan.connections`); the first two take a space's
    through `require` (an admin outside the space audited); never another person's
    (review M11a MA-3: `accounts.usable_for` is gone). A search's plan reads the space connections
    unlocked (`DriveAccountRepository.of_spaces(..., lock=False)`; endings lock, MA-2).
  - The OAuth flow's per-purpose work is `oauth/purpose_hooks.py` (`before_store`
    after the exchange with no transaction open, `after_store` once the tokens are
    stored): a Drive consent asks Google's `about` (`drive/consent.identify`), locks
    the row before its connector (`admit`) and refuses another Google account
    (`other_account`: nothing stored). A refused consent (`failed`, `other_account`,
    `invalid`) only forgets the new tokens, never revokes them: Google's revocation
    takes the whole grant of account and app, a running connection's tokens too
    (review R3-2; `purpose_hooks.drop` is gone; to be confirmed against real Google at
    J1). Stored, the row turns active (a pause stays), `drive.connected` is audited
    (an identity learned anew under an unknown key also
    `drive.account_identity_relearned`, `identity.judged` → `Judged(sub_hash,
    relearned)`, R3-6), and a space's row takes the space's orphaned links
    (`links.adopt_orphans`, Task 4).
  - Endings in `drive/ending.py` (as `calendars/feed_ending.py`): `release` (revoked
    after the commit, row and connector deleted, `drive.disconnected` with a reason),
    `end_person` (`UserService.reject_signup`), `end_space` (no path deletes a space
    yet); `pause`/`resume_switch` from `IntegrationService` when `drive_enabled`
    changes, `pause`/`resume_person` from `UserService.deactivate`/`reactivate`; only
    what the switch paused resumes with it. Every path holds the switch first
    (`IntegrationSettingRepository.held()`: the row made at version 1 if missing, then
    `FOR SHARE`; the switch's own change `lock()`s it `FOR UPDATE`): person row →
    switch → drive rows, never the other way (R3-1); `pause`/`resume` take the rows by
    id, `ORDER BY id FOR UPDATE` (`_held_ids`, R3-4); `resume` returns
    `Resumed(ids, to_tell)` and a row that consented once and comes back
    `needs_reconnect` is told then (`ending._tell`, R3-3).
  - Drive apps (R3-7, `drive/apps.py`, `app_router.py`): `GET|POST(/google)|GET|PATCH|
    DELETE /api/admin/drive/oauth-clients…` through `ClientService(session,
    Purpose.DRIVE)` (`drive.manage`, audited `oauth_client.*`, no secret answered; the
    template: `core/google_oauth.py`'s endpoints and issuer, scope `drive.readonly`);
    `GET /api/drive/apps` (`drive.connect`, id and name). Tests `test_drive_apps.py`,
    the review's `test_review_m11_task3.py`.
  - Notification `drive_reconnect` (target `notification.drive_account_id`, cascade):
    `notifications.access_refused` (Google refused the access; a link's details call
    it, `drive/details._open`, Task 4) and
    `access_lost` (a Drive app's new endpoints, `connectors/moving.disconnect_client`,
    which locks the rows before the connectors) tell the owner, or the space's
    moderators now (`spaces/moderators.space_moderators`, shared with page proposals
    and calendar subscriptions), only on the turn from active; the activity lists it
    while that holds (`messaging/activity_drive.py`, table stubs). Lock order: switch →
    `drive_account` → connector. Tests: `tests/factories_drive_accounts.py` (fixtures
    `drive_google`, `drive_app`; `connect`, `consent`), `test_drive_accounts.py`,
    `test_drive_account_states.py`, `_reconnect`, `_races`,
    `test_private_path_drive_activity.py`.
- Drive links (M11 Task 4, decisions 3, 4, 7, 25, I1–I4, I8; migration
  `d8f3b1a6c4e9`; `modules/drive/{link_models,link_repository,links,link_store,details,
  attaching,below,targets,reaching,limit,sight,live,handlers,link_router,link_schemas}.py`):
  - `drive_link`: always `space_id`; exactly one of `page_id`, `ticket_id` (both
    cascade with their target) and `space_target`; `account_id` (`SET NULL`: the link
    stays with its title), `via_space` (made through a space connection), `file_id`,
    `title` (≤ 255, as attached), `mime`, `is_folder`, `no_ai`, `added_by_type`/
    `added_by_id`, `version`; unique per target and `file_id`; index `(org_id,
    file_id) WHERE no_ai`. At most `MAX_PER_TARGET` 50 a page or ticket,
    `MAX_ON_SPACE` 200 on the space, counted under the target's lock (409
    `drive.link_limit`).
  - Targets (`targets.py`): read as their own routes read them (unseen: the target's
    404, I4); editing a page `page.edit`, a ticket `ticket.edit` (`tickets.base.
    editable`, the ticket locked), the space itself `drive.moderate` (advisory lock
    `drive-links:<space id>`). Lock order: target → `drive_account` (`FOR SHARE`, read anew at the write: a
    connection paused, to reconnect or gone meanwhile is 404 `drive.file_not_found`,
    review M11 R4-2) → `drive_link`.
  - `LinkService` (`links.py`): `list_for` (stored fields only, `web_link` from the
    checked id, `locked_elsewhere`; Google never asked); `attach`: the target's edit
    right, the connection judged before Google is asked (`attaching.usable`: her own
    active one with `drive.connect`, or the target space's; never another person's;
    every refusal 404 `drive.file_not_found`), its access read, `between()` commits,
    then `files.get` and, through a space connection without `drive.moderate`,
    `below.below` (≤ 5 `get`s up the parents, below a folder linked there through it)
    with no transaction open (I5); the write is `link_store.LinkStore.store` (target
    locked again, `may_attach`, an orphan of the same file rebound with version + 1,
    else 409 `drive.link_exists`). By id a link whose target she cannot read is 404
    `drive.link_not_found`; `detach` the target's edit right (a link locked for AI
    also `drive.moderate`, else 403, review M11 R4-1); `lock` `drive.moderate`
    and `version` (409 `drive.link_version_conflict`), audited `drive.link_locked`.
    `adopt_orphans` from `consent.connected` (a space's links with `account_id IS
    NULL` and `via_space`).
  - `LinkDetails` (`details.py`): `details` counts first (`limit.count`, 60 a person
    in 10 minutes, key `long:drive:<principal>`, `LIMIT_CLOCK` a `WallClock`; 429
    `drive.limited`), then asks with no transaction open through `candidates`: the
    space's connection only when the link came through it and she holds `drive.read`
    (`require` audits an admin outside), then her own (I2, I3); no access, a vanished
    file and no connection answer alike (`access: false`, `file: null`); it never
    writes the link. `refresh_title` the target's edit right, a connection that opens
    the file, `version`; it and attaching count only against the write limit, never
    the 60 (review M11 R4-4, documented). `rewalk` (Task 5) counts, the target's edit
    right, a folder (else 422 `drive.not_a_folder`), `version`. `opening(actor, link,
    only=, own_only=)` gives the file and the access that opened it (`Opened`, for
    browsing and the take-over; `own_only`: never the space's) and returns with no
    transaction open: connections refused while asking are told in a short
    transaction of their own, committed before it returns (review M11 R5-1). A passing
    failure (5xx, timeout, quota) asks the next connection; with none that opened, 502
    with the last passing code (review M11a MA-4).
    Connections Google refuses are told through `details.tell_refused`, in id order
    (review M11 R4-3). `ProviderFailed` 502 carries Google's code.
  - `sight.py`, the one rule: `readable_links_sql(actor)` (member spaces only, never
    admin power; a page she sees, drafts only where she sees drafts, not trashed; a
    ticket where she reads tickets; the space itself), `for_agents_sql(org_id,
    location)` (the space in `ai_space_ids`, no lock on the link, its page or the same
    file anywhere: I8; never a reader's rule alone: Task 17 combines it with
    `readable_links_sql` or the run's read scope and proves a link on a draft and on a
    trashed page stays unseen, review M11 R4-5), `locked_elsewhere_sql()`.
  - Outbox `drive_link.created|updated|deleted` (`link_id` only); live `drive.changed`
    (`space_id` only, for members with `drive.read`, never admin power:
    `live_repository._holds`); a ticket's timeline `ticket.drive_linked`/
    `ticket.drive_unlinked` (`tickets/events.Field.DRIVE_LINK`, the link id only;
    frontend `features/tickets/display.ts`). No title in outbox, live, audit, log or
    metric. Routes (all `COUNTED`): `GET|POST /api/pages/{id}/drive-links`,
    `/api/tickets/{number}/drive-links`, `/api/spaces/{id}/drive-links`, `GET|PATCH|
    DELETE /api/drive/links/{id}`, `POST …/{id}/title`; guards in `route_table.py`
    as the target's, the link by id `session`.
  - Tests: fixture `tests/factories_drive.linked_file` (`LinkedFile`; the stub's
    `only` map lets one token alone open a file; `LINK_KEYS`), `reaching.BASE`/
    `ORIGINS` pointed at the stub by `drive_google`; `test_drive_links.py` (acceptance
    (a), first part: `test_without_drive_access_a_link_shows_only_its_title`),
    `test_drive_link_changes.py`, `test_drive_attaching.py`,
    `test_drive_link_sight.py`, `test_private_path_drive.py` (the 50th link's race on
    `real_db`).
- Drive folders and search (M11 Task 5, decisions 7, 9, I1–I5; migration
  `f2a6c8e4b1d7` on `e8b4d2f6a9c1`; `modules/drive/{walk,browse,search,search_plan,
  search_check,search_cursor,browse_router}.py`):
  - The walk (`walk.folders_under(client, folder_id, *, calls=20, seconds=20.0)` →
    `Walked(ids, truncated, at)`, `walk.CLOCK`): level by level, the level's folders
    packed into `files.list` requests for subfolders (`ids.subfolder_query`,
    `ids.pack` with `ids.fits_subfolders`, ≤ 40 a request), ≤ `MAX_FOLDERS` 200 (the
    folder itself counted, first) and `MAX_DEPTH` 5 levels; any budget, a folder gone
    meanwhile or a Google failure ends it `truncated`, keeping what it found (never
    raises for Google's sake). It runs with no transaction open on attaching a folder,
    only once the attachment is admitted and the target has room (`link_store.room`,
    looked at unlocked; a refused attach asks Google nothing more, review M11 R5-2)
    (`links.attach` → `link_store.note_walk`), and on `POST /api/drive/links/{id}/walk`
    (`details.LinkDetails.rewalk`, at the link's `version`; the plan's `walk.rewalk`
    lives there to avoid an import cycle); never in a search. Stored as
    `drive_link.folder_ids` (JSONB, 1–200, folders only: check `ck_drive_link_walk`),
    `walked_at`, `walk_truncated`; `DriveLinkOut` shows the last two, never the ids.
  - `browse.Browse.inside(actor, link_id, path, params)` (`GET
    /api/drive/links/{id}/children?path=`): the link as every route reads it, a
    folder (422 `drive.not_a_folder`), opened as its details open it (the space's
    connection only for a link made through it, I3); `path` ≤ `MAX_PATH` 5 ids, each
    `files.get` and taken only when it is a folder whose `parents` hold the one before
    (the plan named `below.below`; stepwise is stricter), else 404
    `drive.file_not_found`, checked again on every page; connections Google refuses
    while browsing are told and committed before the answer (review M11 RC5-1).
    `pick(actor, account_id,
    folder, q, params)` (`GET /api/drive/accounts/{id}/browse`): the root (`root`), a
    folder or `name contains` (`client.find`) of a whole account, only for who manages
    it (`AccountService.managed`, the unlocked half of `_reach`: her own while she
    holds `drive.connect`, a guest or the switch off 404, review M11 R5-3; a space's
    with `drive.moderate`, else 403, unseen 404 `drive.account_not_found`); not
    active 409 `drive.account_unavailable` with `details.state`.
  - `search.DriveSearch.search(actor, q, params)` (`GET /api/drive/search?q=`):
    folder links she reads (`LinkRepository.readable_folders`, `readable_links_sql`,
    ≤ `MAX_LINKS` 500, by id; a page's link counts as a way in only while its page is
    published and not trashed, `sight.way_in_sql`, review M11a MA-1), each through one
    connection (`search_plan.connections`:
    the space's when made through it and she holds `drive.read`; else hers it was
    attached through; else her oldest active one; never another person's); per
    connection its folders (`folder_ids`, else the folder) packed by `ids.fits` into
    requests of ≤ 40, ≤ `MAX_REQUESTS` 8 in all (more, a refused connection or
    `incompleteSearch`: `truncated`); a page is one Google page of one request, empty
    ones ask on up to `ASKS_PER_PAGE` 8. A hit names the oldest link whose folder holds
    it, read again after Google (`LinkRepository.readable`). Hits through a space's
    connection count only from a folder that still lies below its linked folder,
    checked upward at Google after the search (`search_check.still_below`: ≤ 5 steps,
    ≤ 40 `files.get` a page, each folder once; what is left unjudged is dropped and
    `truncated`; review M11 R5-4): the stored walk only says where to search; Task 6
    and Task 17 check the chain live and never trust `folder_ids`. Linked single files
    are not content-searched (Drive cannot narrow a search to ids; DRIVE.md says so).
  - Cursors (`search_cursor.seal`/`unseal`): `<payload>.<mac>` base64url, HMAC-SHA-256
    cut to 16 bytes under HKDF(`HERD_SECRET_KEY`, info `to-herd-cats-ai drive cursor
    v1`) over the list, its binding (person; link and path; account, folder and text;
    the search text) and the payload; anything that does not open is 422
    `validation_failed` before `limit.count`. The search's carries the request number,
    Google's token, a bit mask of folders Google dropped and a digest of the requests:
    another layout since is 409 `drive.search_changed`.
  - All four routes count under `long:drive:<principal>` with the details (429
    `drive.limited`), commit before asking Google (I5), are `COUNTED`, guard
    `session`. `tests/test_hostile_cursors.DRIVE_LISTS` leaves children and browse to
    `test_drive_browse.test_hostile_cursors_on_drive_lists`; the search is hit there
    with `EXTRA` `q`.
  - The stub's listings respect `only` (a file `only` other tokens open is not listed;
    as a named parent it is 404 under `strict_parents`). Tests `test_drive_walk.py`,
    `test_drive_browse.py`, `test_drive_search.py`, the private path in
    `test_private_path_drive.py`; helpers `test_drive_browse.team_folder`,
    `test_drive_walk.tree`/`walk_requests`; the review's fixes `test_drive_fixes_r5.py`.
- A Drive file as a page (M11 Task 6, decision 10, I1, I3, I5, I8; no migration;
  `modules/drive/{takeover,taking_over,locks,takeover_router}.py`, the converters in
  `modules/conversion`, bullet „Converters“):
  - `takeover.py`: `CONVERTERS` is `conversion/registry.CONVERTERS` (the same dict;
    `Converter`, `Markdown`, `register`, `convertible_type` passed through; run here in
    `asyncio.to_thread`), and registers Google's own three types on import; `EXPORTS`
    (Docs `text/markdown`, Sheets `text/csv`, Slides `text/plain`; every other file
    `alt=media`), `convertible`, `text_of(client, file, max_bytes)` (Task 17 shares
    it): a folder or an unregistered type (PDF, Office) 422
    `drive.conversion_unavailable` before anything is read; beyond `max_bytes`, or
    beyond Google's own export limit (403 `exportSizeLimitExceeded`:
    `DriveClient.export` raises `TooLarge`, review M11 R6-3), 413
    `drive.file_too_large` (`FileTooLarge`). A CSV file from Drive converts as a table
    too (M5 rest, decision 1), its delimiter found; a Sheets export always by `,`.
  - `taking_over.TakeOver.as_page(actor, link_id, *, space_id, parent_id, file_id)`
    (`POST /api/drive/links/{id}/page`, `COUNTED`, guard `session`, 201
    `DriveTakeOverOut`: `page`, `link`, `truncated`): `limit.count`, the link as every
    route reads it, `page.create` in `space_id`, a `file_id` only below a folder link
    (else 422 `drive.not_a_folder`), the stored type judged — all before Google; then
    `LinkDetails.opening` (into another space than the link's `own_only`: a space's
    connection serves its space alone); a named file by `files.get` and its chain
    (`locks.chain_of`: the file and every folder `below.above` meets walking up, ≤ 5
    `get`s), taken only when the linked folder is in it, never by `folder_ids` (404
    `drive.file_not_found`); `HERD_DRIVE_READ_MAX_BYTES` (`core/config_drive.py`, 5
    MiB, API and worker; chart `drive.readMaxBytes`). One transaction after Google:
    `PageService.create(..., source=VersionSource.IMPORT, no_ai=)` (a draft, no page
    events; `no_ai` new on `create`), locked when the chain is locked anywhere
    (`locks.locked_chain` → `LinkRepository.any_locked`: a link of any id of the chain
    by its own `no_ai` or its page's, or a locked folder link whose stored walk
    `folder_ids` holds one; review M11 R6-1, whichever link the take-over goes
    through; a lock above both the live walk and the stored one is not seen, documented
    in `docs/DRIVE.md`; Task 17 reuses `drive/locks.py`) or the space of the link gone
    through has the policy `none` (`locks.locked_as_copy`, also the copy's below, review
    M5 MB5-4; that link's space alone, read as committed, its row not held; never used
    by agents' tools, whose rule stays `locked_chain`; the new link locked so locks the
    file for agents in every space, kept on purpose and said in the dialog, audit
    AU1-3); the source link at the new
    page through the opening connection
    (`LinkStore.store(..., linked=True, no_ai=)`: `attaching.may_attach(linked=)`
    skips the folder rule, the connection is judged as ever); audit `drive.taken_over`
    (ids and the lock). The page's own `page.created` audit names its path, as for
    every page. Tests `test_drive_takeover.py` (helpers `attached`, `take`),
    `test_drive_takeover_scope.py`, `test_private_path_drive_takeover.py`, the
    review's `test_review_m11_task6.py` and `test_drive_fixes_r6.py` (the stub's
    `export_too_large`). What it shares with the copy below is `drive/fetching.py`
    (`named_below`, `Fetching.fetch(..., take)`: the file, its live chain and what
    `take` makes of it, Google's refusals mapped, no transaction open).
- A Drive file as an attachment (M5 rest Task 9, decision 12, I1, I3–I5, I8; no
  migration, no setting; `modules/drive/{copying,fetching,copy_router}.py`): the way
  PDF and Office files from Drive reach the wiki; the role `convert` works on
  attachments, never on Drive.
  - `copying.Copy(session, between).as_attachment(actor, link_id, *, page_id,
    file_id)` (`POST /api/drive/links/{id}/attachment`, `COUNTED` and `UPLOAD`, guard
    `session`, 201 `AttachmentOut`). Before Google: `limit.count`, the link as every
    route reads it, `page.edit` on the page (`targets.editable`, its own 404 or 403), a
    `file_id` only below a folder link, a type with bytes (`fetching.copyable_type`:
    all but `application/vnd.google-apps.*`, else 422 `drive.copy_unavailable`; judged
    again on Google's answer). Opened as the take-over opens (`own_only` for a page of
    another space), the chain read live, never `folder_ids`.
  - The bytes go through `DriveClient.download_to` (metric `op` `download`) into a
    spool slice by slice (`google_transport.send(..., into=)`), at most
    `HERD_ATTACHMENT_MAX_BYTES` (413 `attachment.too_large`, before asking when Google
    states the size) within `DOWNLOAD_SECONDS` (60); then
    `AttachmentService.upload(..., admit=)`: type by content, virus scan, conversion
    row, `attachment.uploaded`, as for every upload. `admission=` (`attachments.
    Admission`, only the copy passes one; review M5 RA9-1/RA9-3): `look(page)` judges
    link and connection (`attaching.may_attach(..., linked=True)`) before the file is
    stored, holding no row; the file is stored ahead of its row as every upload's
    (`AttachmentService._store`; a refused copy's goes with the cleanup after 48 h);
    then the page is read again and `judge(page)` decides in the transaction that adds
    the row, its answer `attachment.no_ai` (`locks.locked_as_copy`: `locked_chain` or
    the link's space with the policy `none`, MB5-4). Lock order there:
    `locks.hold_pages` (pages of links that reach the chain) → the connection → `locks.
    hold_links` (those links, then an advisory lock per file, `LinkRepository.
    hold_file`, which `LinkStore.store(no_ai=True)` takes too), rows `FOR SHARE` in id
    order: a lock being set is waited for and seen, a later one waits for the copy.
    `filename_of` normalises first (`attachments.normal_filename`), adds the type's
    ending where it has none we know, cut to 255, never before a combining mark
    (RA9-2).
  - No link back to Drive. Audit `drive.copied` on the link (`attachment_id`,
    `page_id`, `space_id`, `no_ai`; never a name). `copyable` on `DriveLinkOut` and
    `DriveItemOut` beside `convertible`. Tests `test_drive_copy.py` (helpers `a_page`,
    `copy`, `refused`), `test_drive_copy_scope.py`, `test_drive_copy_races.py` (`Bench` on
    `real_db`), `test_private_path_drive_copy.py`, the review's `test_review_m5_task9.py`.
- Drive UI (M11 Task 7; no route, no migration; `frontend/src/features/drive/{keys,
  target,abilities,queries,mutations}.ts`, `accounts/`, `links/`, `pick/`, `search/`,
  `takeover/`, `features/admin/integrations/`):
  - What to offer comes from `driveAbilities(me, my_role)` (`drive.connect`,
    `drive.manage`, a viewer's `read`, a moderator's `moderate`) and `makesPages(role)`
    (editor up, for the take-over); the server judges again.
  - Where: her connections in the profile (`accounts/DriveAccounts`, ≤ 3; without
    `drive.connect` only those she has, to let go); a team or open space's connection
    and its own links on the space page (`accounts/SpaceDriveAccount`, never for a
    personal space, nothing asked there); `links/DriveLinks` under a page
    (`PageView`, editable with the page's edit right), in a ticket (`TicketView`) and
    on the space (editable with `drive.moderate`), hidden for a reader while empty;
    `/drive/connected?status=` (`accounts/ConnectedPage`, outcomes in
    `accounts/outcome.ts`, back to the page kept in `sessionStorage`
    `herd.drive.return` before the consent, else `/profile`); `/drive/search?q=`
    (`search/DriveSearchPage`, reached from the command palette's „In Drive nach …
    suchen“, offered only with `drive.connect` or once a folder link she reads is
    loaded, `search/offer.useOffersDriveSearch`, review M11 R7-5); `/admin/integrations`
    (`drive.manage` or `mail.manage`, else not found; nav „Integrationen“): the
    switches (`settingsBody(stored, touched, version)`: only switches touched that
    differ from the stored row as it stands now are sent, R7-2; a 409 reloads and keeps
    them), with
    `drive.manage` the Drive apps (create from the template with `gcTime` 0, remove;
    `oauth_client.in_use` worded; no edit dialog) and the overview of connections
    (owner as person or space name, „Trennen“). The activity's `drive_reconnect`
    „Öffnen“ leads to the profile or the space (`activity/syncTarget.driveTarget`).
  - Counted asks (60 per person in 10 minutes): the list (`useDriveLinks`, pages of
    50) never asks Google; details (`useLinkDetails`, only once opened, 60 s stale),
    a folder's content and an account browsed (`pick/queries.ts`), the search and the
    take-over ask only on a press, keys `googleKeys` (`['drive-google', …]`, outside
    `driveKeys.all = ['drive']`, so live and resync never refetch them; `staleTime`
    Infinity, `refetchOnReconnect` false), never retried on an API answer
    (`retryDrive`), and `access.changed` invalidates everything but them
    (`messaging/live.ASKS_A_PROVIDER`, `GOOGLE_ROOT`; review M11 R7-1). Live
    `drive.changed` invalidates `driveKeys.links`; resync all of `driveKeys`.
  - Attaching (`links/AttachDialog`, `links/sources.useSources`): her own active
    connections (`drive.connect`), the space's with `drive.moderate`, and the folders
    linked through the space's connection (the target's and the space's own; an
    editor's only way to the space's files), browsed (`pick/AccountBrowser`,
    `pick/FolderBrowser`, ≤ 5 deep) or pasted (`links/fileId.fileIdOf`: an id or a
    Google address); the AI lock is anyone's choice. Connecting (`useConnectDrive`)
    remembers the row it made per app, so pressing again asks the consent for it
    (`reconnect`); `drive.app_required` offers the apps. The take-over
    (`takeover/TakeOverDialog`) offers a file the server calls `convertible`
    (`DriveLinkOut.convertible`, `DriveItemOut.convertible` from
    `takeover.convertible_type`, review M11 R7-4), any space where she makes pages,
    says another space than the link's and whether the page will be locked, and opens
    the page made; for a file that does not convert it points to the copy. The copy as
    an attachment (M5 rest Task 9, `copy/CopyDialog`, `useCopyFile`) is offered for a
    `copyable` file, starts at the page the link hangs on, else asks for one, and reads
    that page's attachments again; while it runs a `role="status"` says so and the
    dialog may be closed, the copy goes on (RA9-5); its page list is
    `wiki/PageParentSelect.PageOptions` (no-break spaces, RA9-4). Both
    buttons are `links/FileActions` (link rows, a folder's content, search hits; only with a space where she makes pages).
    Both dialogs say the lock for AI beforehand (`links/useLockNote`: `willLock`,
    `willLockSpace` for a link's space without AI, else `mayLock`). The
    deepest level a picker opens (5) lists its folders as links
    without opening them (`pick/ItemList`, `drive.pick.deepest`, R7-3); a browsed
    account's root is named by its owner („Meine Ablage“ or the space's, R7-5).
  - Every `drive.*`, `google.*` and `integrations.*` literal of `backend/app` is
    worded or on the commented `NOT_ANSWERS` list (`features/drive/errors.test.ts`);
    `google.http_<n>` is worded with its status (`lib/errors.ts` `FAMILIES`). Tests:
    `src/test/drive.ts` (`makeDriveLink`, `makeDriveAccount`, `makeDriveItem`),
    `src/test/withRouter.tsx` (`renderWithRouter`: one component under a router of
    its own), `DriveLinks.test.tsx`, `AttachDialog.test.tsx`, `Accounts.test.tsx`,
    `TakeOver.test.tsx`, `DriveCopy.test.tsx`, `DriveSearch.test.tsx`,
    `IntegrationSettings.test.tsx`.
- Agents read Drive (M11 Task 17, decisions 21–23, I1–I5, I8; no migration, no route;
  setting `HERD_DRIVE_MAX_READS_PER_RUN`, 30, 1–1,000, worker only, chart
  `drive.maxReadsPerRun`; `HERD_DRIVE_READ_MAX_BYTES` is read by the worker too):
  - Tools (level 1, READ): `list_drive_links` (exactly one of `ticket`, `page_id`,
    `space_id`; pages of 50 by `after`; Google never asked; `agents/toolbox/
    drive_tools.py`), `search_drive` (`query` 1–200; one Google page per request of
    `search_plan.lay_out`, ≤ 20 hits; `drive_search_tool.py`) and `read_drive_file`
    (`link_id`, optional `file_id` below a linked folder, `part` 1–34; text by
    `takeover.text_of`, ≤ 200,000 characters in `skill_tools.split` parts that fit the
    loop's 8,000 cut with their header, each part read anew; `drive_read_tool.py`).
    Names and titles shown quoted and cut to `toolbox/shown.NAME_CHARS` (200, `shown`),
    types to `MIME_CHARS` (100); a link list or a search stops before `TEXT_CHARS`
    (7,000, `within`): the list names `after=` the last line shown, the search says it
    is truncated (review M11 R17-2). Results framed
    `<untrusted source="drive">`; not over `/mcp` (`test_mcp_offered_tools`).
  - Sight (`drive/agent_access.py`, plain values, `drive` never imports `agents`):
    `LinkRepository.agents_see` = `readable_links_sql(run actor)` ∧
    `for_agents_sql(org, location)`; anything else answers `NOT_FOUND` like an unknown
    id; `read_ticket`/`read_page` never name links. A file below a folder only when the
    folder is in its live chain (`locks.chain_of`), refused when `locks.locked_chain`;
    a search hit likewise on its live chain up to its link's folder
    (`agent_reading._chains` → `search_check.chain_to` on an `Up` per connection,
    `CHAIN_CALLS` 40 `files.get`, `MAX_DEPTH` 5; unjudged: dropped, `truncated`;
    `Found.chain`; review M11 R17-3: never the stored walks alone). What a run read
    is noted in `Reads.drive_links` and `Reads.drive_files` (the live chain; journaled
    `read.drive_links|drive_files`, replayed): `ReadRepository.now` blocks the run, and
    `search_past_runs` its hits, once such a link is gone or a file of it is locked
    for AI by `LinkRepository.any_locked` (review G2-1).
  - Connection (`AgentDrive.via`): the space's when `via_space`, active and the run
    actor holds `drive.read` (`Reads.spaces` += the link's space, and its target as
    reading it would: `Reads.pages` += a page, so the host notes a draft as a draft,
    `Reads.tickets` += a ticket; `drive_tools.note`, review M11 R17-1); else the asking
    person's own, only where `agents/own_things.person_of(ctx)` names her (alone with
    her, or `RunRef.own_automation`: an automation run that is no event rule's,
    `step_host.ref`) and she holds `drive.connect` (the attaching one if hers, else her
    oldest): `Reads.personal` and `own_spaces` += her personal space and the link's
    space, `Reads.drafts` += the space of a draft page it hangs on (never `pages`, so
    the space stays hers, decision 21). Never another person's.
  - `ToolSpec.outside` (`OutsideTool(prepare, call, record, sends_words, family,
    limit)`, `Prepared.through_space_account`) → `agents/outside_step.call_outside`:
    first transaction (owned, granted, the cap by entries with `content.outside ==
    family`, `READS_EXHAUSTED`: tool calls that asked the provider, never its requests,
    review M11 R17-4; `sends_words` needs `policy_allows(EXTERNAL)` else
    `POLICY_REFUSED`; `prepare`; a `confirm` grant, or under the personal mark a
    `sends_words` call through a space connection, goes through `approvals/gate`), the
    call with no transaction, then a second transaction that `record`s and writes the
    entry (`step_two_phase.write_entry`) marked `outside`. Reading calls: nothing
    is written before the call, so a lost worker asks again; a recorded entry replays.
    A sending call (`OutsideTool.begin`, M11 Task 19's `send_mail`) keeps
    `external_step`'s rule: it always goes through the gate, unreleased it is refused
    (`UNRELEASED`), `begin` runs after the release in a savepoint of the first
    transaction (a `ToolResult` rolls it back and is the result), and the entry written
    then, committed before the call, is `OutsideTool.unknown` and alone carries the
    family the cap counts (`exhausted` its refusal text); a lost worker replays it and
    never sends twice, a second transaction that times out leaves it as the result, and
    so does a send whose outcome's own record timed out (`call_outside` catches it
    around `outside_sending.sent`: the model hears the mail may have gone out, never
    the step's timed-out text, review M11c RM11C-3; the draft stays `sending` and reads
    `unknown` once stale). A reading call whose record timed out after the provider
    answered writes the timeout as its entry marked with its `family`
    (`step_two_phase.write_timed_out`, its release settled `failed`), so the per-run cap
    counts it (review G2-3).
    The sending half lives in `agents/outside_sending.py` (review M11 R19M-1/3/5):
    `begun` settles the release RAN only once `begin` succeeded (the gate is asked with
    `settles=False`), STALE when `begin` refuses; `sent` shields the call and
    `OutsideTool.settle` (its outcome written in a unit of its own right after the
    call, before `owned` judges cancel, lease or deadline) and calls
    `OutsideTool.settled` (metrics) after that commit; a call refused before or at the
    gate settles an approved release STALE (`gate.settle_left`, also
    `settle_timed_out`'s FAILED).
  - Tests: `tests/factories_agent_drive.py` (fixture `drive_bench`: the bench's agent a
    viewer of `linked_file`'s space, `d-team` through the space's connection, `MINE`
    through Alice's; `use`, `call`, `tool_events`; the egress resolver also takes
    addresses for the model's stub), `test_agent_drive_tools.py`,
    `test_outside_step.py`, `test_private_path_drive_agents.py`, the review's
    `test_review_m11_task17.py`.
- Agents read mail (M11 Task 18, decisions 19 reading part and 20, J6, J7; migration
  `a9d4e2f6c8b1` on `e5b1c7d3f9a2`; setting `HERD_MAIL_MAX_READS_PER_RUN`, 50,
  1–1,000, worker only, chart `mail.maxReadsPerRun`; `mail/{ai_switch,agent_access,
  agent_repository,outside_hooks}.py`, `agents/outside_mark.py`,
  `agents/toolbox/mail_reading.py`):
  - `mailbox.ai_access` (default false, check `ck_mailbox_ai_access_personal`: only
    with `owner_id`): `PATCH /api/mailboxes/{id}` `ai_access` (her own only, as every
    change of it; a space's 422 `mailbox.ai_access_personal_only`, `ai_switch.py`);
    frontend `features/mail/mailboxes/AgentSwitch.tsx` (asks before opening).
  - What exists for a run is `mail/agent_access.AgentMail` (`for_call(session, actor,
    location, own_person=await own_things.person_of(ctx))`; plain values, `mail` never
    imports `agents`): her own personal mailboxes with `ai_access`, only when the
    run's actor is her (`own_person`: alone with her or her own automation, never an
    event rule: `RunRef.event_rule`, from `step_host.ref`, makes `person_of` None
    first, even alone with her, review R18-4), while she holds `mail.connect`, the row
    usable (state, provider,
    connector, address) and her personal space's policy admits the run's location.
    **Never a team mailbox** (J6). Anything else `NOT_FOUND` like an unknown id.
  - Tools (level 1, READ, `OutsideTool` family `mail`, `limit` the setting, through
    `outside_step.py`): `search_mail(mailbox_id?, query)` (`sends_words`: refused
    `POLICY_REFUSED` unless the run's reads admit `external`; no id: the one open
    mailbox, several listed, nothing asked, but the listing marks the run personal,
    her personal space in `own_spaces`, journaled by `outside_step` on a prepare's
    answer so a replay keeps it, review R18-3; `HITS` 20) and `read_mail(mailbox_id,
    remote_id, part)` (≤ `MAX_CHARS` 50,000 in ≤ `MAX_PARTS` 12 parts, attachments by
    name only, `message_id`/`reply_to` for Task 19; `toolbox/mail_view.parts_of`,
    review R18-2: a head of ≤ 10 addresses a field and ≤ 20 attachments, then „+N
    more“, names cut to 100, ≤ `HEAD_CHARS` 3,000, whole on part 1 only, later parts a
    short head naming mail and part; parts sized by `skill_tools.split(..., first=)`
    so head, part and frame fit `runtime/untrusted.MAX_TOOL_CHARS`, never cut by the
    loop). Prepare: `inbox.count` (her inbox limit,
    120/10 min), `backoff.before_call`, the access; call with no transaction
    (`inbox.asking`, `inbox.read_for`); record: `backoff.after_call`, the mailbox
    found again, `Reads.personal`, her personal space in `own_spaces`,
    `outside_mark.note`. Framed `<untrusted source="mail">`; codes only.
  - The outside mark (`agents/outside_mark.py`, decision 20): `Reads.outside`,
    journaled `read.outside` on tool events and the take-up's `mark`, replayed; set
    by the mail tools, `read_ticket` (ticket and parent; `origin: an e-mail from
    outside`), `search`/`search_tickets` hits, `read_conversation` (`(from outside)`,
    mail messages shown), the history window (a mail message or a taken-over one as
    an `other` turn „an e-mail from outside“), the take-up in an outside ticket's
    thread, `search_past_runs` and carried answers (`PastRunRepository` reads it).
    `tickets`/`messaging` answer through hooks `mail` registers
    (`outside_tickets`, `outside_messages`; `mail_ref`). `toolbox/policy.watched(...,
    outside=)` turns `allow` into `confirm` for every tool of effect `WRITE` whatever
    its level (`create_ticket`, `comment_ticket`, `set_ticket_status`, `update_memory`,
    `post_message` too), level ≥ 3 and remote tools; `PROPOSE` tools stay free (review
    R18-1: stricter than an event rule's run, whose level-2 writes stay free); it
    never passes. Every reading tool that names tickets or messages is in
    `tests/test_outside_mark_guard.py`.
  - Tests: `tests/factories_agent_mail.py` (fixture `mail_bench`: Alice's IMAP mailbox
    opened, a stranger's mail; `MailBench.put`, `searches`, `ctx`, `own_automation`),
    `tests/factories_outside.py` (`outside_ticket`, `taken_into_thread`,
    `mail_message`), `test_agent_mail_tools.py`, `test_agent_mail_runs.py`,
    `test_private_path_mail_agents.py`, `test_mailbox_ai_access.py`,
    `test_outside_mark.py`, `test_outside_mark_runs.py`, `test_outside_mark_guard.py`,
    `test_mail_view.py`, `test_agent_mail_fixes18.py` (R18-3, R18-4, the run view),
    `test_agent_mail_gmail.py` (a run on Gmail, a refused token renewed), the review's
    `test_review_m11_task18.py`, `test_review_m11_task18_mail.py`.
- Agents draft and send mail (M11 Task 19, decisions 19 writing part, 20, 22; migration
  `c5e7a9b1d3f6` on `a9d4e2f6c8b1`: `mail_draft.run_id`; setting
  `HERD_MAIL_MAX_SENDS_PER_RUN`, 5, 1–100, worker only, chart `mail.maxSendsPerRun`; the
  worker now reads `HERD_MAIL_SEND_PER_DAY` too; `agents/toolbox/{mail_writing,
  mail_send_tool}.py`, `mail/approval_view.py`, `agents/approvals/shown.py`):
  - Where a run writes: `AgentMail.sendable()` (`Sendable(mailbox_id, label)`, the label
    by `activity_mail.shown_label`: never the address, whole or cut, R19M-2) and
    `writable(id)`: her own mailboxes on the reading terms (`ai_access`,
    `own_things.person_of`) and team mailboxes (`AgentMailRepository.team_mailboxes`:
    member and AI-policy spaces) where the run's actor holds `mail.send` (its write
    scope), usable and with an address. No reading tool takes these ids (J6).
  - `draft_mail` (level 2, PROPOSE, subjects the mailbox at its `route_version`):
    refused `POLICY_REFUSED` unless the reads admit `external`, `DRAFTS` after a draft
    read; no `mailbox_id` and no `reply_to_ticket`: the sendable list by id and label,
    nothing written (her own listed marks the run personal) and no release asked, even
    on `confirm`: `draft_subjects` gives None for a listing or a refused target (review
    M11c RM11C-1); `reply_to_ticket` takes the
    mailbox and `In-Reply-To` from the ticket's oldest `mail_ref` (`mail.no_origin`,
    `mail.mailbox_mismatch`), `DraftService.create(..., by=ctx.by, reply=Replying(...))`
    (author the agent, `run_id`); a team mailbox passes `leaks_into` and, under the
    personal mark, `effect`'s release; ≤ `MAX_DRAFTS` 10 a run
    (`DraftRepository.of_run`, `mail.drafts_exhausted`). The result names the draft id
    and version only.
  - `send_mail` (level 4, WRITE, `floor=Grant.CONFIRM`, subjects the draft at its
    `version` and the mailbox at its `route_version` in its space, a gone draft version
    -1; `OutsideTool(prepare_send, call_send, record_send, sends_words, family
    mail_send, limit=HERD_MAIL_MAX_SENDS_PER_RUN, begin=begin_send, unknown, exhausted)`):
    a draft not `draft` is `mail.draft_not_open` before any card; after the release
    `begin_send` is `sending.begin(..., by=None, route_version=)` (an `AppError` a tool
    refusal; it passes `run=Authorship(agent, run id)`), `call_send`
    `transmitting.transmit` (module-level import, patched by tests), `settle_send`
    `sending.finish(..., by=None, run=)` (the `mail.sent` audit adds `run_id` and
    `agent_id`, R19M-8), `settled_send` `metrics.sent` after its commit (R19M-7),
    `record_send` only words the outcome. A personal mailbox's draft made or sent by a
    run announces `mail.changed` to its person alone (`live.draft_changed(...,
    owner_id=)`, payload `mailbox_id`, `user_id`; `MailboxRef.owner_id`; R19M-6).
  - The release: `GET /api/approvals/{id}` gives the person asked a pending
    `send_mail`'s `mail` (`ApprovalMailOut`: `stale`, sender, label, to, cc, subject,
    text, `reply`, `reply_ticket`: the key of the ticket whose `mail_ref` the draft
    answers when she reads it as a member, never a Message-ID, R19M-10;
    `approval_view.for_draft(session, actor, draft_id, version, route_version)` →
    `Shown | Stale`, stale when the draft, its state, its mailbox or the mailbox's
    `route_version` moved or she may not send, `approval_view.may_send`, member rights
    only, never admin power, R19M-4);
    `ApprovalService.decide` refuses approving without `shown.may_release` (403
    `approval.not_permitted`: her own mailbox only its owner with `mail.connect`, a
    team one `mail.send`). Frontend `features/approvals/MailSubject.tsx` (stale: only a
    note, `useReleasable` false); new tool codes are on `mail/errors.test.ts`'s
    `NOT_ANSWERS`.
  - Tests: `tests/factories_agent_mail_writing.py` (`draft_call`, `send_call`, `ask`,
    `go_on`, `approval`, `decide`, `team_box`, `drafted`, `sent`),
    `test_agent_mail_writing.py`, `test_agent_mail_drafting.py`,
    `test_agent_mail_release.py`, the review's `test_review_m11_task19.py` and
    `test_agent_mail_fixes19.py`; frontend `MailRelease.test.tsx`.
- Mailboxes (M11 Task 11, decisions 3, 4, 11, 13; migration `e8b4d2f6a9c1`;
  `modules/mail/{models,repository,endpoints,mailboxes,mailbox_changes,mailbox_check,
  mailbox_rules,access,checking,providers,ending,gmail_profile,gmail_consent,mailbox_router,
  admin_router,schemas}.py`):
  - `mailbox`: `owner_id` XOR `space_id` (team or open space), `kind` imap|gmail,
    `address` (fixed once set: not in `MailboxChangeIn`; Gmail's comes with the
    consent), `connector_id` (`SET NULL`: `shown_state` reads `needs_reconnect`),
    IMAP/SMTP host, port, security and `username` (imap only), `file_sent`, `state`
    active|failing|needs_reconnect|paused, `pause_code` switch_off|user_deactivated|
    failures, `last_code`, `route_version` (rises with every new server, port,
    security, user name, secret and with "Neu verbinden"; a send's release binds it,
    Tasks 13/19), `version`. At most 3 a person and 3 a space, counted under the
    advisory lock `mailboxes:<owner or space id>` (409 `mailbox.limit`).
  - `endpoints.normalise(host, port, security, role)`: `connectors/origins.host_spelling`
    (IDNA, ≤ 253), ports IMAP 993/143, SMTP 465/587, else only a host
    `HERD_MAIL_ALLOWED_HOSTS` lists (`mailbox.host_invalid`, `mailbox.port_refused`).
  - Asking the servers (connect, a route change, reconnect, `check`) runs in three
    steps, never inside a transaction (I5): rights, spelling, key and
    `checking.count` (10 per person in 10 minutes, `long:mail-check:<principal>`, 429
    `mail.check_limited`) → `between()` (`session.commit`) → `checking.ask` (through
    `mail/gate.calling` and the provider's `check`) → the switch held FOR SHARE
    (`mailbox_rules.hold_switch`), the rights again, the advisory lock and the count
    again, then stored. A refused password, blocked host, TLS failure or missing
    login is 422 with its `mail.*` code and `details.part`; anything else 502
    `mail.unavailable`; nothing is stored on a failure.
  - Passwords are `enc:` of the base64 of their UTF-8 (`connectors/credentials.
    password_ref`/`password_for`), as `core/secrets` takes printable ASCII without a
    space only; empty or NUL 422 `connector.secret_invalid`.
  - `access.for_use(session, actor, mailbox_id, action) -> (MailboxRef, Access)` is
    the one place that hands out an access: a person's mailbox to her alone and only
    while she holds `mail.connect` (anyone else, an admin too, and she as a guest or
    while mail is off: 404 `mailbox.not_found`, review R11-5), a space's through
    `can`/`require` now (an admin outside the space audited), a resting one 409
    `mailbox.unavailable` with `details.state`. `access.of_mailbox(session, box,
    connector)` builds it: IMAP the password (`password_of`), Gmail
    `google_api.access_for(..., Purpose.MAIL)` with `gmail/reaching.ORIGINS` (a
    credential it cannot read, a wrong purpose or kind 409 `mailbox.needs_reconnect`);
    `Access.address` is the mailbox's address for both. A kind with no provider 409
    `mailbox.provider_unavailable`. "Prüfen" and "Neu verbinden" hold the switch FOR
    SHARE before the mailbox and refuse while mail is off (R11-2, R11-4); switching
    off takes over a pause by `failures` (R11-2); without a label the address cut to
    120 characters (R11-3); the endings hold the switch row through `held()` (R11-6).
    Lists (`readable`) use `member_space_ids` and `mail.read`, never admin power;
    `admin_list`/`admin_disconnect` need `mail.manage` and never use one
    (`MailboxAdminOut`: no address of a person's mailbox).
  - Gmail: `connect_gmail` makes the row `needs_reconnect` with an OAuth connector
    (origin `https://gmail.googleapis.com`) and starts the flow; `oauth/purpose_hooks`
    → `gmail_consent` asks `users.getProfile` (`gmail_profile.address_of`, `BASE`/
    `ORIGINS` patched by tests) with no transaction open, locks the row before its
    connector, refuses another address (`other_account`: the new tokens are only
    forgotten, never revoked, review M11 R3-2) and,
    once stored, sets the address (first consent), turns active unless paused and
    audits `mail.connected`.
  - Endings in `mail/ending.py` (as Drive's): `release` (Gmail revoked after the
    commit, row and connector deleted, `mail.disconnected` with a reason, ids and the
    IMAP host, never the address), `end_person` (`UserService.reject_signup`),
    `end_space` (no path deletes a space yet), `pause`/`resume_switch`
    (`IntegrationService`, `mail_enabled`), `pause`/`resume_person`
    (`UserService.deactivate`/`reactivate`, the switch held FOR SHARE first, R3-1;
    rows locked in id order, R3-4), `access_lost` (a mail app's new endpoints,
    `connectors/moving.disconnect_client` locks the mailboxes before the connectors:
    usable ones `needs_reconnect`, `mail.access_lost`, version + 1). Telling people
    (`mail_paused`) is Task 15a. While a draft of the mailbox is `sending`, a new
    route (`_checked_route`), "Neu verbinden" (`_reconsent`) and disconnecting (the
    owner's, a moderator's and the admin's, `mailboxes.disconnect`/`admin_disconnect`,
    review M11b MB-3) are 409 `mailbox.sending` (`mailbox_rules.not_sending`, at
    `draft_reach.CLOCK`, Task 13).
  - Lock order: switch FOR SHARE → advisory lock → `mailbox` → connector.
  - Tests: `tests/factories_mailboxes.py` (`mailing`, `imap_body`, `connect_imap`,
    `row`, `audits`), `tests/factories_mailboxes_gmail.py` (`gmail_mailing`,
    `mail_app`, `connect_gmail`; the Gmail stub of `tests/factories_gmail.py`),
    `test_mailboxes.py`, `test_mailbox_{access,admin,states,races,gmail,schema}.py`,
    `test_mail_endpoints.py`.
- The inbox (M11 Task 12, decisions 2, 11–13, I5, I9, I11; migration `a3d7f1c9e5b2`;
  setting `HERD_MAIL_TEXT_FETCH_BYTES`, 2 MiB, 64 KiB–8 MiB, API and worker (the
  intake and the agents' tools read mail too; so do `HERD_MAIL_MAX_BYTES` and
  `HERD_MAIL_PARSE_CPU_SECONDS`, review M11b MB-6);
  `modules/mail/{inbox,inbox_router,inbox_schemas,attachments,cursors,backoff,
  backoff_repository,metrics}.py`): nothing of a mail is stored; every request asks
  the provider.
  - Routes `GET /api/mailboxes/{id}/messages`, `…/messages/search?q=`,
    `…/messages/{remote_id}`, `…/messages/{remote_id}/attachments/{index}` (`COUNTED`,
    guard `session`, `Cache-Control: no-store`); the route judges `remote_id`
    (`remote_ids.any_form`) and `index` (0–99) before anything (404 `mail.not_found`),
    the service the form of the mailbox's kind (`of_kind`).
  - `InboxService.open`: `count` (`LIMIT` 120 per person in 10 minutes,
    `long:mail:<principal>` at `LIMIT_CLOCK`, 429 `mail.limited`), `access.for_use(...,
    MAIL_READ)`, `backoff.before_call`, then `between()` (`session.commit`): no
    transaction or pooled connection while the provider answers
    (`test_mail_inbox_held.py`). Each call through `inbox.asking` (the gate, 429
    `mail.busy`; counted `herd_mail_provider_calls_total{provider,op,outcome}`), its
    outcome written by `backoff.after_call(..., began=)` in a short transaction of its
    own. The person's share of the gate (`gate.person`, `PER_PERSON` 2) is held across
    a call and the reading child or a download's cut and scan (the calls inside count
    their mailbox only), and `gate.download` holds one of `OPEN_DOWNLOADS` (2) per
    person from the request until the stream ends (`Download.release`; review M11
    R12-2).
    Failures by code (`inbox.answer`): `Missing` 404, `mail.too_large`/
    `search_too_broad` 422, `mail.cursor_stale` 409, `Throttled` 503 `mail.throttled`
    with `Retry-After`, else 502 `MailUnavailable` with `details.part`.
  - Backoff (`mailbox.timeouts`, `mailbox.not_before`): three timeouts in a row (`IN_A_ROW`)
    leave the mailbox alone `REST` (1 min), `Throttled` until told (≤ 1 h); before
    `not_before` 503 `mail.backing_off` with `Retry-After`; an answer (also a mail
    missing, too large, a stale cursor) resets and clears an active row's
    `last_code`, but only for a call begun after the wait was set
    (`BackoffRepository.reached(id, began)`: a `not_before` after `began` stays with its
    timeouts; review M11 R12-1); `NotAuthorized` turns a usable row `needs_reconnect` only at the
    `route_version` the call began with (`MailboxRef.route_version`). These writes
    never raise `version` (`BackoffRepository`, one UPDATE each).
  - Cursors (`cursors.py`): the provider's cursor sealed `<payload>.<mac>` (HMAC-SHA-256
    cut to 16 bytes, HKDF of `HERD_SECRET_KEY`, info `to-herd-cats-ai mail cursor v1`)
    over mailbox, list (`inbox`|`search`) and search text; anything else 422
    `validation_failed` before counting (`test_mail_inbox_cursors.py`, excluded from
    `test_hostile_cursors` as `MAIL_LISTS`).
  - Reading: `fetch_text` up to `HERD_MAIL_TEXT_FETCH_BYTES`, then `inbox.shown`:
    beyond `HERD_MAIL_MAX_BYTES` `head_only(..., mail.too_large)`, else
    `read_bounded(..., complete=)` in the child (`MailTooCostly`: the head with its
    code); `herd_mail_parse_total{outcome}`. `inbox.read_for(ref, access, remote_id, *,
    person_id=)` reads with no session (tasks 14, 15b, 18). `MailOut`: head, one text,
    `truncated`, `from_html`, attachments by index, `attachments_complete`, `problems`.
  - A head-only or cut answer lists no attachment that is not really there: the
    partless multipart root is never an attachment (`mime/parts.py`), and an
    attachment of a mail read only in part is served only when the view listed it
    (`attachments.require_listed`, else 404 `mail.attachment_not_found` before the
    whole mail is fetched; review M11 R12-3; Gmail's `format=full` is not used, J1).
  - Attachments (`attachments.download`): `fetch_to` writes the whole mail into a
    `mkstemp` file in `core/spool.spool_dir()` (beyond `HERD_MAIL_MAX_BYTES` 422 before
    it is asked), `attachment_bounded` cuts the part into a second file (404
    `mail.attachment_not_found`), both unlinked once the second is open,
    `virus_scan.scan`, streamed `application/octet-stream`, `Content-Disposition:
    attachment`, `nosniff`.
  - Tests: `tests/factories_inbox.py` (`inboxed`, `inbox_clock`, `quick_imap`,
    `messages`, `mime`; import them, `__all__`), `test_mail_inbox.py`,
    `test_mail_inbox_{cursors,gmail,held,partial}.py`, `test_mail_backoff.py`,
    `test_private_path_mail.py`. Every mail private path proves against
    `tests/factories_mail.private_mail` (`PrivateMail.words`; review M11 R12-4).
- Drafts and sending (M11 Task 13, decision 15, I1, I7; migration `b9e4c2a7d5f1`;
  setting `HERD_MAIL_SEND_PER_DAY`, 200, 1–10,000, API only; `modules/mail/
  {draft_models,draft_repository,draft_reach,draft_texts,draft_schemas,drafts,
  draft_router,sending,transmitting}.py`):
  - `mail_draft`: `mailbox_id` (cascade), `author_type`/`author_id`, `to`/`cc` (JSONB
    `{name, address}`, ≤ 50 each), `subject` (≤ 500), `text`, `in_reply_to`,
    `references` (≤ 20), `thread` (Gmail's thread of a reply), `message_id` (made at
    creation on the mailbox's domain, `writing.new_message_id`; send and resend carry
    it), `state` draft|sending|sent|failed|unknown|discarded (`sending`: a send runs;
    `unknown`: it may have gone out; migration `c4f8a2d6e1b9`, review M11 R13-1;
    `EDITABLE` draft, failed; `OPEN` those, sending and unknown; a `sending` row whose
    `sending_at` lies `SEND_STALE` (2 min) back reads as `unknown`,
    `draft_models.state_at`), `sending_at`, `ended_at` (sent or discarded; rows go 30
    days after, `core/retention.py`), `last_code`, `mail_ref_id` (a reply from a ticket,
    Task 14), `run_id` (the agent run that wrote it, M11 Task 19, migration
    `c5e7a9b1d3f6`, partial index), `version`. `mail_send_attempt` (`mailbox_id`,
    `at`): one row per send begun, a resend's too; the daily limit counts them; two
    days kept (R13-3).
  - Routes (`draft_router.py`, `COUNTED`, guard `session`, `no-store`): `POST
    /api/mailboxes/{id}/drafts` (201), `POST …/messages/{remote_id}/reply` (`all`;
    the mail read through `InboxService.read_threaded`, counted like the inbox), `GET
    /api/mailboxes/{id}/drafts` (not discarded, id descending, paged;
    `test_mail_inbox_cursors` with the mail lists), `GET|PATCH /api/mail/drafts/{id}`,
    `DELETE …?version=` (204), `POST …/send` and `…/resend` (`version`; the draft back).
  - Reach (`draft_reach.py`): the mailbox through `access.reached(..., MAIL_SEND)` (a
    personal one only its person while she holds `mail.connect`; an admin outside the
    space audited), locked `mailbox` → `mail_draft`; an unreachable mailbox 404
    `mailbox.not_found`, its draft like an unknown one 404 `mail.draft_not_found`.
    `draft_reach.CLOCK` dates ends (tests patch it, `factories_drafts.draft_clock`).
  - `DraftService` (`drafts.py`): ≤ `MAX_OPEN` 200 open a mailbox under its lock (409
    `mail.draft_limit`); a mailbox without an address yet 409 `mailbox.unavailable`;
    `update` only draft/failed (409 `mail.draft_state`, `details.state`) at `version`
    (409 `mail.draft_version_conflict`, `details.current_version`), a change raises
    `version` and makes failed a draft; `discard` all but sent/discarded, never while
    a send runs (409 `mail.draft_sending`, R13-2), an unknown one audited
    `mail.unknown_discarded`. Saved fields are checked by `draft_texts.checked` (`mail.recipients_too_many`,
    `mail.recipient_twice` by casefold, `mail.text_invalid` for NUL, then
    `mime/writing.check`); a reply is prefilled unchecked (`reply_of`: Reply-To first,
    valid ids only, the last 20 references, a fixed quote line) and checked at send;
    reply-all beyond 50 recipients is 422 `mail.recipients_too_many`, never cut
    (R13-4).
  - Sending (`sending.py`): `begin` (one transaction: locks, `Stale` 409
    `mail.draft_stale` for a named `route_version` no longer the mailbox's, state
    (`send` from draft/failed, `resend` from unknown, failed or a stale sending, never
    while a send runs), version, a usable mailbox,
    `backoff.before_call`, `compose` from the mailbox's address alone (no recipient 422
    `mail.recipients_missing`), `HERD_MAIL_SEND_PER_DAY` in 24 h by
    `mail_send_attempt` (every attempt counts) and `SEND_LIMIT` 10 in 10 min (`RateLimiter`
    `long:mail-send:<mailbox>` at `LIMIT_CLOCK`), else 429 `mail.send_limited` with
    `Retry-After`; then `sending`, `version` + 1, committed before anything goes out);
    `transmitting.transmit` (no transaction, through the gate: `Sent(copy_code)`,
    `Refused(code)` only for `SendRefused` and the gate's `mail.busy`, `Unknown` for
    `SendUnknown` and any other failure; the sent copy when `file_sent`, its failure
    only `mail.sent_copy_failed`); `finish` (`sending_finish.py`, re-exported as
    `sending.finish`, which callers and tests use; one transaction: `backoff.after_call`, a
    refused sign-in `needs_reconnect`; the draft only while `sending` at `begin`'s
    version and not stale: sent (audit `mail.sent`, mailbox id and the count), failed,
    or unknown with the code; a stale one writes nothing). A route change and
    "Neu verbinden" are held up only by a send that runs (`mailbox.sending`). Nothing is resent on its own, passing causes included (a refused
    send is `failed` and sent again by hand); `resend` sends the same `Message-ID`.
    `herd_mail_sends_total{outcome}` (`sent`, `failed`, `unknown`, `limited`).
  - Gmail: `Fetched.thread` (`gmail/mapping.thread_of`) becomes the reply's `thread`,
    sent as `threadId`.
  - Tests: `tests/factories_drafts.py` (`drafting`, `draft_clock`, `make_draft`,
    `send`, `draft_row`, `sent_messages`), `test_mail_drafts.py`,
    `test_mail_sending.py`, `test_mail_sending_races.py` (`real_db`: marked before the
    send, a lost send, two sends, the daily limit), `test_mail_sending_gmail.py`,
    `test_private_path_mail_drafts.py`, `test_mail_send_states.py`, the review's
    `test_review_m11_task13.py`.
- Mail taken over (M11 Task 14, decision 16, I1, I5, lock order 4; migration
  `d7a3f9c1b5e2`; `modules/mail/{ref_models,ref_repository,quoting,takeover,
  takeover_router}.py`):
  - `mail_ref`: `mailbox_id` (`SET NULL`: the copy stays), `remote_id`, `message_id`
    (≤ 998, the mail's Message-ID or NULL), `message_id_hash`
    (`ref_models.identity_hash`: SHA-256 of the Message-ID, else of
    `remote:<remote_id>`), exactly one of `ticket_id` and `message_id_row` (both
    cascade; check `ck_mail_ref_target`), always `space_id`, `created_at`; unique
    `(mailbox_id, message_id_hash)` where a ticket. `mail_draft.mail_ref_id` (`SET
    NULL`).
  - `quoting.py` (pure, decision 16): the mail's text in a fence longer than any
    backtick run (`fenced`), names, addresses, the subject and attachment names as
    padded code spans longer than any run in them (`code_span`), `title_of` (≤ 200,
    `NO_SUBJECT` „(ohne Betreff)“), `as_ticket` (≤ 100,000: head „Von … am … UTC“,
    a mail without a known date „Von …“ alone (`headers.date_of` reads a Date whose UTC
    instant overflows or lies outside 1970–2399 as None, review R14-1),
    `Hinweise:` with the reader's codes, the fence, `Anhänge:`), `as_message` (≤
    20,000, `Betreff:`); cut by bisection on the text with `CUT_NOTE` after the fence.
  - `TakeoverService` (`takeover.py`, `between=session.commit`): `as_ticket` judges
    `ticket.create` first, reads the mail as the inbox does (`InboxService.read`:
    counted, `mail.read`, no transaction while the provider answers), takes the
    mailbox again by her rights now (`access.for_use`) and locks it
    (`mailbox_rules.lock_reached`), then the ticket (`TicketService.create`) and the
    ref in one savepoint; a second time 409 `mail.already_taken` with
    `details.key`/`number` only when she reads that ticket (the loser at the unique
    index rolls her ticket back and hears the same). `into_thread` judges the
    conversation first (a DM, with no space, 422 `mail.thread_invalid`; `require_post`),
    then posts her message (`MessageService.post`, no mentions). `refs_of(actor,
    number, params)` for the ticket's readers (`tickets.base.readable`), oldest
    first, `can_open` by `access.may_read` (her rights now, no audit, a resting
    mailbox counts), `mailbox_id`/`remote_id` only then. `ticket_ref`/`same_mail`:
    a reply with `mail_ref_id` names a ref of a ticket she reads on that very mail
    (else 404 `mail.ref_not_found`), whose Message-ID the mail still has (else 409
    `mail.ref_moved`). `from_outside_ticket`/`from_outside_message` are Task 18's
    hooks. Audit `mail.taken_over` (target `mail_ref`; mailbox, space, ticket or
    message ids only).
  - Routes (`COUNTED`, `no-store`): `POST /api/mailboxes/{id}/messages/{remote_id}/
    ticket` (`space_id`) and `…/thread` (`conversation_id`, `thread_root_id`), 201
    `TakenOut`; `GET /api/tickets/{number}/mail-refs` (guard `ticket`, paged).
  - The frontend reads mention tokens only outside code (`messaging/codeRanges.ts`:
    `mentionsIn` sends none from code, `asChips` leaves them as written there for
    `MessageMarkdown`, which ticket descriptions use too); ticket cards already skip
    code (`tickets/refs.ticketRefs`). The UI is Task 16.
  - Tests: `tests/factories_takeover.py` (fixture `taking`: a team space with Alice
    moderator, Bob editor, Carol viewer, a channel and a team mailbox on the stubs;
    `as_ticket`, `take_ticket`, `into_thread`, `refs_url`), `test_mail_quoting.py`,
    `test_mail_takeover.py`, `test_mail_takeover_refs.py`,
    `test_private_path_mail_takeover.py`.
- Mail in tickets (M11 Task 15a, decision 18; migration `f1c5a9e3d7b4`, `contract_of`
  `9e4b6d2f8a17`; no setting, no route; the intake that writes is Task 15b):
  - `tickets/intake.create_from_outside(session, org_id, space_id, *, title,
    description_md)`: a task reported by `Principal.system()` (`reporter_type`
    `system`), the space's first open status, `ticket.created` and its audit as ever;
    a title over 200 or a NUL `ValueError`. Outputs give `{type: system}`;
    `read_ticket` and `/mcp` say „system“; a mail message's search hit names `system` as
    its author (`search/schemas.py`, review R15a-4); `SystemEntryOut`/`ActivityAuthor` name the
    system `system` (type `system`) and the frontend words it
    (`features/messaging/actor.actorName`, „E-Mail-Eingang“). No notification goes to
    the system; its events carry no `run_id`, so they are nobody's own effect.
  - `messaging/mail_messages.post_mail(session, conversation, *, body, client_id)`:
    `message.kind` `mail` (`author_type` `system`, no author; check: `kind IN
    ('system','mail')` ⇔ `author_type = 'system'`), a body whose content is wholly
    in one fence (`fenced_body`, as `mail/quoting.py` writes it, an optional
    `CUT_NOTE` after), no mention, card or trigger; `client_id` unique among system
    messages (another conversation `ValueError`: Task 15b derives it per mailbox,
    mail and conversation). Counted unread, `ticket_comment` to reporter and
    assignee (ids only), searched through `ix_message_search_text` (built `CONCURRENTLY`
    outside a transaction by migration `c2e8a4f6b9d3`, `IF NOT EXISTS`, an invalid one
    of a failed build dropped first, review R16-4; inside a caller's transaction (a
    restore, a replace) plainly; `f1c5a9e3d7b4` adds its widened
    checks `NOT VALID` and validates them apart, review R15a-1; `kind IN
    ('human','mail')`; the old `ix_message_search_tsv` stays until a contract);
    moderators delete it, nobody edits it. Agents still read only human and agent
    messages (framing mail is Task 18). Frontend: badge „E-Mail“, the fence as code.
  - `mail/notifications.py` (+ `notice_repository.py`): reason `mail_paused`, target
    `notification.mailbox_id` (cascade; unique per user, mailbox, reason), renewed
    on each turn, announced as the system, to the owner or the space's moderators
    now: a usable mailbox turned `needs_reconnect` (`backoff.after_call` at the call's
    `route_version`, `BackoffRepository.failed` returns the org on the turn; "Prüfen"
    with refused credentials; `ending.access_lost`; `paused(session, box, code)` for
    15b) and a resumed one still waiting for access (`ending.resume_*`). Activity
    `messaging/activity_mail.py` → `ActivityOut.mailbox` (`id`, `label`, `space_id`,
    `state` as now, `last_code`; never the address, and no `label` that is the address,
    whole or cut, `activity_mail.shown_label`, review R15a-2), listed while hers or while she
    moderates the space (`Viewer.mail_spaces`). Tests
    `test_mail_in_tickets_schema.py`, `test_ticket_system_reporter.py`,
    `test_mail_messages.py`, `test_mail_paused_notices.py`,
    `test_private_path_mail_activity.py`; the review's fixes `test_drive_fixes_m11a.py`.
- Mail intake (M11 Task 15b, decision 17, J8; migration `b6f2d8a4c1e7`; setting
  `HERD_MAIL_POLL_MINUTES`, 5, 1–1,440, worker only, chart `mail.pollMinutes`;
  `modules/mail/{intake,intake_repository,intake_switch,outcome,poll_reading,polling,
  poll_work,gauges,gauge_repository}.py`, `worker/mail_poll.py`):
  - `mailbox.intake` (a space's only, check `ck_mailbox_intake_team`), `intake_since`,
    `poll_cursor` (≤ 512), `last_polled_at`, `next_poll_at`, `leased_until`,
    `failures`, `stuck_remote_id`, `stuck_tries`, `poll_skipped` (migration
    `e5b1c7d3f9a2`: the open batch's skipped remote ids, ≤ 50, emptied when the cursor
    moves, `outcome.moved`/`skip`; review R15b-7). `PATCH /api/mailboxes/{id}` takes
    `intake` (`mail.moderate`; personal 422 `mailbox.intake_team_only`; on: `intake_since`
    now at `intake_switch.CLOCK`, cursor, failures, stuck and skipped mail forgotten); a
    change and "Prüfen" make it due never before `not_before` (`intake_switch.due_again`),
    and every version raise of `mailbox_changes` lets the lease go
    (`intake_switch.changed`, R15b-9). Resuming a mailbox sets `failures` 0; so do
    "Prüfen" and a fresh Gmail consent of one paused by `failures`
    (`mailbox_check.settle`, `gmail_consent.connected`; review M11b MB-2), neither
    clearing `mail.intake_limited` (`mailbox_check.forget_code`, MB-4). A new IMAP
    host, port or user name (`mailbox_changes._ANOTHER_INBOX`) runs
    `intake_switch.moved`: cursor, `last_polled_at`, stuck and skipped mail forgotten,
    `intake_since` now while the intake is on (MB-5). A round waits for its slowest
    mailbox (≤ `SHARE` each; MB-7, Task 23 measures 100 mailboxes).
  - Loop `MailPoll(db, clock=, paused=, settings=, providers=)` (`RoundLoop`): claim by
    `Mailbox.due`/`due_order` (`MAIL_AT_ONCE` 8, `LEASE` 10 min, kinds served);
    `polling.Poll.one` copies in a short transaction (`poll_reading.to_poll`), asks
    `news` (floor IMAP `intake_since`, Gmail the later of it and `last_polled_at` −
    `poll_reading.FLOOR_MARGIN` 1 h, R15b-6) and
    each `fetch_text` + `inbox.shown` with no transaction (I5); each mail written by
    `poll_work.Work.write` in one transaction at the claimed lease and version
    (`outcome.held`: a change meanwhile lets the lease go, committed; lost writes
    nothing); the cursor moves only after a whole batch, taken mails are passed before
    fetching (head Message-ID and remote id); `SHARE` 60 s, `PER_ROUND` 50, `MARGIN`
    2 min. A mail failing three times for its own sake is skipped (`stuck_*`, log
    `mail.intake_skipped`): `ANSWERED` codes, its write, or `mail.protocol`/`timeout`
    after another fetch of the poll answered; anything else is the mailbox's failure
    (`poll_work._fetch_failed`, R15b-3). `outcome`: succeeded, failed (backoff 5 min
    doubling to `max(interval, LONGEST_BACKOFF 1 h)`; the fifth `paused`/`failures`,
    version + 1, `notifications.paused`), throttled (`not_before`), limited; only the
    poll clears `mail.intake_limited` (`outcome.wrote`, never `BackoffRepository.
    reached`, R15b-8).
  - `intake.take(session, box, mail, listed, *, raw, now)` → `Taken` own|duplicate|reply|
    ticket|id_reused|limited (lock order 4; reply through `mail_ref.message_id_hash` or
    `mail_draft.message_id` → `mail_ref_id` of this mailbox, only to a ticket of the
    mailbox's space (R15b-4; a ref on a message, `message_id_row`, through its
    conversation's `work_item_id` when that is a `thread_ticket`,
    `IntakeRepository.tickets_by_hash`, review M11b MB-1), `post_mail` with
    `client_id = uuid5(mailbox, identity:conversation)`, a ref on the message; a mail
    without a Message-ID, or with one another mail of the mailbox already has (ruling
    R14), keyed by `bytes_hash(raw)`, the SHA-256 of what `fetch_text` returned (R15b-2;
    a `remote:<remote_id>` ref of a take-over by hand still counts, `identity_of`); an
    IMAP id of another UIDVALIDITY is the taken mail only while its INTERNALDATE is
    unknown or ≤ the ref's `created_at` + `RENUMBERED_MARGIN` 1 h (`same_mail`,
    R15b-5); `HOURLY` 60 tickets and replies together (`written_since`, asked before
    either, R15b-1), else nothing written, cursor kept, `last_code`
    `mail.intake_limited`, moderators told once, worded by the activity). The system
    never answers a mail. `mime/reading.head_only` reads In-Reply-To and References.
  - Metrics `herd_mail_intake_total{outcome}` (`metrics.took`), `op` `news`; gauges
    `herd_mailboxes{state}`, `herd_mail_poll_lag_seconds` (`mail_gauges()`, read by
    `DueLoop.update_metrics`, 0 in maintenance). Tests `tests/factories_mail_loop.py`
    (`intake` on savepoints, `ready` on `real_db`, `Hooked` provider),
    `test_mail_intake.py`, `test_mail_poll_loop.py`, `test_mail_poll_real.py`,
    `test_mail_intake_switch.py`, `test_mail_intake_metrics.py`,
    `test_private_path_mail_intake.py`, `test_mail_intake_fixes.py`; the review's
    proofs `test_review_m11_task15b.py`, `_gmail.py`. `PrivateMail.words` hold letters
    only (no id or timestamp can contain one).
- Drive and mail operation (M11 Task 21, decision 26; no migration, no route;
  `docs/MAIL.md` and `docs/DRIVE.md` „Betrieb“):
  - Metrics carry fixed words only (`tests/test_m11_metrics.py`): `drive/metrics.py`
    `herd_drive_calls_total{op,outcome}` (counted in `DriveClient._call`: `op` `about`,
    `get`, `list`, `export`, `download`; `outcome` `ok`, `missing` (403/404), `http_4xx`,
    `http_5xx` or a known `google.<word>` without its prefix, else `failed`;
    `metrics.outcome_of`); worker gauge `herd_drive_accounts{state}`
    (`drive/gauges.drive_gauges()`, lazily registered, livemax; SQL in
    `drive/gauge_repository.py`, a row without connector reads `needs_reconnect`), read
    by `DueLoop.update_metrics` in a step of its own (`drive.metrics_failed`, skipped in
    maintenance); `herd_mail_gate_waiting` (livesum): `core/slot_gate.SlotGate(...,
    waiting=)` calls `waiting(+1)`/`(-1)` around a wait for a slot only (a free slot is
    taken without counting), `mail/gate.py` passes `metrics.gate_waiting`.
    `herd_mail_sends_total` and `herd_mail_intake_total` pre-create every outcome so
    `increase()` sees the first. A new Drive or mail gauge goes into its `*_gauges()`,
    which `scripts/check_alert_metrics.py` calls.
  - Alerts (`files/prometheus-rules.yaml`, promtool cases in `tests/rules-test.yaml`):
    `HerdMailPollLagging` (`herd_mail_poll_lag_seconds` > 1,800 for 10 min),
    `HerdMailboxesFailing` (≥ 3 failing or ≥ half of active and failing, 30 min),
    `HerdMailSendUnknown` (any `unknown` send in 24 h; only what a live process
    settles: a send whose process was lost reads `unknown` on its draft uncounted,
    said in MAIL.md and the alert, review M11c RM11C-2), `HerdMailIntakeSkipping` (any
    skipped mail in an hour), `HerdDriveAccountsFailing` (over half of 30 minutes'
    Drive calls failed, at least 10, not counting `missing`, `too_large`, `throttled`;
    or ≥ half of active and to-reconnect accounts to reconnect, at least 3, held 30
    min; for 15 min).
  - Settings (decision 26, ruling MB-6): in `deploy/compose/compose.yml` (`app`) and
    `compose.nodes.yml` (the API anchor the shared ones, the worker all) and the chart
    (`drive.readMaxBytes`, `drive.maxReadsPerRun`, `mail.allowedHosts`, `mail.maxBytes`,
    `mail.textFetchBytes`, `mail.parseCpuSeconds`, `mail.sendPerDay`, `mail.pollMinutes`,
    `mail.maxReadsPerRun`, `mail.maxSendsPerRun`; helpers `herd.driveEnv`/`herd.mailEnv`
    for API and worker, the per-run limits and the poll interval worker only, none in
    collab or the migrate job); never in the Docker server stack
    (`tests/test_m11_settings_deploy.py`, also that chart defaults equal the code's).
    `mail.egress` (default any address on TCP 993, 143, 465, 587; `[]` none) becomes a
    NetworkPolicy `<fullname>-mail-egress` for API and worker under
    `networkPolicy.enabled`; Gmail and Drive go through `networkPolicy.aiEgress`. Chart
    rules `deploy/helm/scripts/chart-rules-integrations.sh`. A new Drive or mail setting
    goes into both Compose files, the chart (values, schema, helper, chart rule) and that
    test.
- Mail UI (M11 Task 16; no route, no migration; `frontend/src/features/mail/{keys,
  abilities,queries,mutations,format}.ts`, `mailboxes/`, `inbox/`, `drafts/`,
  `takeover/`, `refs/`, `features/admin/integrations/{MailApps,MailAppDialog,
  MailboxesOverview,mailQueries}`, routes `app/router/mailRoutes.tsx`):
  - What to offer comes from `mailboxAbilities(me, mailbox, my_role)` (her own while
    `mail.connect`; a space's `read` viewer, `send` editor, `moderate`/intake
    moderator; `read` editor up, as the server's `mail.read`, review R16-2). Sidebar
    „E-Mail“ only while `useReadsMail()` (the list asked for everyone). Lists name a
    sender always with the address (R16-3); the take-over pages spaces and channels.
  - Where: her mailboxes in the profile (`mailboxes/Mailboxes`, ≤ 3), a team or open
    space's on its page (`SpaceMailboxes`, with `IntakeSwitch`: warns who then reads the
    tickets, asks before on, off at once); `/mail` (`inbox/MailPage`, search `mailbox`,
    `mail`, `draft`, `q`, `view`), `/mail/connected?status=` (Gmail's consent, back to
    `sessionStorage` `herd.mail.return`); „Aus E-Mail“ under a ticket (`refs/MailRefs`,
    „Original öffnen“/„Antworten“ only where `can_open`) and „E-Mail-Eingang“ as the
    reporter in `TicketFields`; `/admin/integrations` with `mail.manage`: Gmail apps
    and the mailbox overview (never a person's address). The activity's `mail_paused`
    „Öffnen“ is `activity/syncTarget.mailTarget`.
  - Provider asks (inbox, search, a mail; key root `mail-provider`, `providerKeys`,
    outside `mailKeys.all = ['mail']`, in `messaging/live.ASKS_A_PROVIDER`) only when
    opened or pressed, `staleTime` Infinity, never retried on an API answer
    (`retryMail`). Live `mail.changed` (review R16-5; `mail/live.py`, handler
    `mail_live`, outbox ids only: `mailbox_id`, `space_id` or `user_id`; payload key
    `i`): on a mailbox's connect, change, check, reconnect, pause/resume, access lost,
    release, a shown state's change in a poll, an intake ticket or reply, a take-over
    and a team mailbox's draft made, saved, discarded or sent; to a personal box's
    person, or members with `mail.read` (`live_repository._holds`, never admin power);
    invalidates `mailKeys.mailboxes`, that box's drafts and `mailKeys.refs`, never
    provider keys (`test_mail_live.py`, `test_private_path_mail_live.py`). Secret-bearing mutations
    (connect IMAP, change, reconnect, a Gmail app) have `gcTime` 0; password fields
    start empty (`new-password`); `useConnectGmail` remembers the row it made per app.
  - Drafts (`drafts/DraftEditor`): saved at `version` (409 reloads the draft, keeps what
    she typed), send saves first and confirms with the saved recipients
    (`SendDialog`); `unknown` offers only „Erneut senden …“ with a warning and
    „Verwerfen“; `useDraft` polls every 2 s while `sending`.
  - Every `mail.*`/`mailbox.*` literal of `backend/app` is worded or on the commented
    `NOT_ANSWERS` list (`features/mail/errors.test.ts`). `scripts/check-i18n.mjs`
    takes a lone `_<word>` key other than a plural form as no plural group
    (`errors.mail.recipients_too_many`). Tests: `src/test/mail.ts`, `ConnectImap`,
    `IntakeSwitch`, `MessageView`, `MessageList`, `MailPage`, `DraftEditor`,
    `MailRefs`, `MailAdmin`, `format`; `locales/i18n.test.tsx` renders `/mail`.
- Gmail (M11 Task 10, decisions 11, 13, 15, I5, I7; no migration, no setting;
  `modules/mail/gmail/{reaching,asking,mapping,reading,news,sending,provider,preset}.py`,
  `mail/{apps,app_router,outgoing}.py`): `GmailProvider` is `PROVIDERS["gmail"]`
  behind the same `MailProvider` as IMAP and passes `tests/mail_provider_contract.py`.
  - No SDK: every request through `core/google_api.call` to `gmail/reaching.BASE`
    (`https://gmail.googleapis.com/gmail/v1`; `BASE`/`ORIGINS` read at call time,
    pointed at the stub by tests, also by `gmail_profile.py`); one call within
    `CALL_SECONDS` (30) in all and at most `asking.AT_ONCE` (8) requests at a time
    (`asking.Asking`: a semaphore and a task group under one deadline, `mail.timeout`).
    Ids, cursors, search texts, `provider.page_limit` (1–`MAX_PAGE` 50) and budgets
    are judged before anything is asked. Google's failures become `mail.*` codes
    (`mapping.failure`: `google.timeout|blocked|tls|unreachable`, `origin_refused` →
    `mail.blocked`, a credential not to be had now `mail.unreachable`, `too_large`,
    5xx `mail.unreachable`, `google.account_refused` (a 403 of `ACCOUNT_WIDE`) the new
    `mail.account_refused`, else `mail.protocol`), `NotAuthorized` (401 after one
    renewal, a refused renewal), `Throttled(seconds)`; never Google's text.
  - Only reads and `messages.send`; never a label, a flag or a draft changed. `check`:
    `labels.get INBOX`. Lists and search: `messages.list` with `labelIds=INBOX`
    always, heads by `messages.get?format=metadata` with the five fields of
    `mapping.LISTED` rebuilt as header lines for `headers.read_head` (a head beyond
    `HEAD_BYTES` listed empty from `format=minimal`, a 404 left out); the search text
    as one quoted phrase (Gmail's operators stay text) and `after:` a year ago by the
    provider's `Clock`; cursors `p.<token>` (`remote_ids.gmail_page`), a token Gmail
    refuses (400) `mail.cursor_stale`. `fetch_text`: `format=raw` only when
    `sizeEstimate` fits the budget, else the head alone (`complete` False); a head
    beyond `FULL_HEAD_BYTES` takes the estimate from `format=minimal` and an empty
    head (review R10-6). `fetch_to`: `format=minimal` first (beyond `max_bytes`
    `mail.too_large` before the mail is asked), the raw answer held in memory up to
    `reading.raw_cap` (≈ 4/3 of the cap, JSON: about 33 MiB for 25 MiB, the one copy);
    `gmail/raw_answer.py` finds the `raw` value in its bytes (one key, base64url, the
    rest a JSON object whose `raw` is empty) and decodes it from a `memoryview` slice
    by slice, `span_of`, `decode` and `spool` always in `asyncio.to_thread`, never on
    the event loop (review R10-2).
  - `news`: `history.list` from the cursor `h.<historyId>` (`messageAdded` with
    INBOX, ≤ `HISTORY_PAGES` 4, records taken whole up to `NEWS_LIMIT` 50); without a
    cursor or on 404 (history expired) the reset: the profile's `historyId`, then the
    inbox walked by `messages.list q=after:` (the floor's day before, each mail by its
    `internalDate`), cursor `r.<historyId>.<page>` until the walk ends, then
    `h.<historyId>`; a walk's page refused (400) starts the walk anew. Gmail filters
    history after it pages (the stub too): when the 4 pages run out before the end,
    the cursor carries Gmail's next page, `h.<historyId>.<token>` (`GmailNews.onward`),
    and the next call reads on from it; a token refused (400) reads from the id again
    (review R10-3). `remote_ids.news_under_way(cursor)` (IMAP's three parts, `r.` or
    `h.<id>.<token>`) tells Task 15b to ask again at once, keeping the floor. A mail
    arriving during a walk may come twice (the intake's index takes it once).
  - `send` (`sending.py`): the checks of `mail/outgoing.py` (shared with SMTP: sender,
    recipients, 7-bit text, CRLF) plus the head's From the mailbox's address, To and
    Cc exactly the recipients, no Bcc, a `threadId` of Gmail's form (else
    `ValueError`, nothing asked); the head is read whole (`sending.head_fields`: every
    line before the blank one a field, ≤ `MAX_HEAD_LINES`, From/To/Cc/Bcc each at most
    once, To and Cc up to `MAX_LIST_FIELD`, review R10-1/R10-4); `messages.send`
    `{raw, threadId}` with `judge=False`: 2xx sent; 5xx, 408, 429, any status neither
    2xx nor 4xx (`mail.protocol`, review R10-5) and a transport failure that may have
    carried the body (`MAY_HAVE_GONE`) `SendUnknown`; 401 and 403
    `insufficientPermissions`/`authError` `SendRefused(mail.auth_failed)`, 403
    rate/quota `SendRefused(mail.throttled)`, any other 4xx
    `SendRefused(mail.send_refused)`; raised fresh, no library error as cause.
    `file_sent` asks nothing and is True (Gmail files the sent copy).
  - Mail apps: `POST /api/admin/mail/oauth-clients/google` (`gmail/preset.py`: name,
    client id, secret; `core/google_oauth.py`'s endpoints and issuer, `SCOPES`
    `gmail.readonly gmail.send`; the purpose adds `access_type=offline`,
    `prompt=consent`) and `GET|PATCH|DELETE /api/admin/mail/oauth-clients…` through
    `ClientService(session, Purpose.MAIL)` (`mail.manage`, audited `oauth_client.*`,
    no secret answered); `GET /api/mail/apps` (`mail.connect`, id and name, paged).
  - Tests: the stub `tests/support/gmail_stub.py` (+ `gmail_stub_state.py`: https
    `gmail.test`; `messages`, `history`, `expire_history`, `refused` tokens,
    `script(path, status, reason=, retry_after=, times=)`, `size_estimates`,
    `head_delay`, `most_in_flight`, `sent`, `log`/`requests()`), fixtures
    `tests/factories_gmail.py` (`gmail_stub`, `gmail_egress`, `gmail_access`,
    `reply`; import them, `__all__`), `test_mail_gmail.py` (the contract),
    `test_mail_gmail_sending.py`, `test_mail_gmail_mailboxes.py` (renewal needs
    `oauth_units`), `test_mail_apps.py`, `test_private_path_gmail.py`,
    `test_mail_gmail_fixes.py`, the review's `test_review_m11_task10.py`.
- Profiles and files (plan `2026-12-24-profile-und-wissensbereich.md`, spec
  `2026-12-24-profile-und-wissensbereich-design.md`; migration `a4c6e8b0d2f7`, no setting):
  - `app_user.position` (≤ 120) and `introduction` (≤ 2,000, plain text) with the name are
    the person's own: `PATCH /api/auth/me` (`COUNTED`, `users/profile.ProfileService`; a
    name that shows nothing 422, `core/plain_text.shows`). The audit keeps a name's old
    and new value, of the rest only that it changed. A changed name renames the personal
    space that still bears the old one (`SpaceService.renamed_person`, also from
    `UserService.update`).
  - Picture `PUT|DELETE /api/auth/me/photo` (`person_photo`): the browser cuts it to 256 px;
    the server takes only a JPEG ≤ 256 KiB and ≤ 512 px a side and drops every metadata
    segment (`users/photo.clean`, pure, never decodes).
  - `modules/people` (`/api/people`, `/{id}`, its photo): `directory.read`, a person always
    herself; never the e-mail address or role; of a deactivated one the name alone, one
    awaiting approval 404 `people.not_found`. No agents there, and no agent or `/mcp` tool
    reads profiles.
  - `GET /api/spaces/{id}/files` (`wiki/space_files.py`): attachments of the pages she sees
    (`page_seen`), newest first, `q` by name; `POST …/files/page` finds or makes the page
    „Ablage“/“Files” for loose files (remembered in `space_files_page`; a live published top-level page titled so
    is adopted). Files put down at once go through `wiki/files/dropping.ts` (state in the
    query cache, key `file-drops`, so it outlives the tab); every upload of an attachment
    waits out 429 `rate.limited` by `lib/rateLimit.onceAdmitted`. The personal space every person has is the own
    knowledge space: never a second one; the space list puts one's own first
    (`SpaceRepository.page_among`).
  - Frontend `features/people` (`/team`, `/team/$personId`, `PersonAvatar`, `PersonName`),
    `features/profile/presentation`, `features/wiki/files` (`/spaces/$spaceId/files`);
    `peopleKeys.all` is in live's resync. Demo `app/demo/people.py`; e2e `people.spec.mjs`.
- Teams (design and plan `2026-12-25-teams*.md`; migration `f3a5c7e9b1d4`, no setting): a
  team is a `user_group` with `is_team`, a space names its one team (`space.team_id`, never a
  personal space's). It gives no right: the group's membership in the space does, so a team
  holding a space is always its member (`spaces/teams.SpaceTeams`: placing adds the
  membership, removing it or the team ends the placing, each audited `space.updated`).
  `POST /api/teams` (`modules/teams`) makes group, people and space through their own services
  in one transaction. Lock order: rights (`require`, whose access audit is a lock) → the
  organisation's groups (`lock_writes`) → the space's row → memberships
  (`tests/test_team_races.py`). Who is in a plain group is never shown by `/api/people` or
  `/api/teams`. Frontend `features/teams`; `spaces/teams.spacesByTeam` is the one ordering
  of spaces; a change of a group, its people or a team goes through
  `teams/queries.invalidateTeams`. e2e `teams.spec.mjs`.
- AI chat (spec and plan `2026-12-25-ki-chat*.md`, documents `CHAT.md`; migration
  `e5a9c3f7b1d4`, no setting; `modules/assistant`, frontend `features/assistant`):
  - One built-in agent per organisation (`agent.assistant`) on the ordinary run loop, on
    without anybody setting it up (Jan, 30 Dec 2026: `assistant/setup.py` makes it with the
    defaults when first needed) until an admin switches it off (`/admin/assistant`); a stored
    choice stays. It runs on the asker's own
    `effective_assignment` and reads with her roles; it is in no directory, mention, agent
    list, membership, automation, token or `/mcp` (409 `agent.built_in` where one tries). A
    chat is a DM with `conversation.chat` (place `ALONE`, never in `GET /api/dms`), really
    deleted, 409 while a run is open. Whoever has no `ai.use` (any more) reads and deletes the
    chats she has, nothing else (`AssistantOut.has_model`/`has_chats`; posting there 403
    `assistant.no_model`). `AssistantOut.areas` names only what she can use now
    (`assistant/reach.py`): a new area that needs a switch or something to be there asks there.
  - What it may do is stored as `agent_tool` rows alone; `assistant/areas` maps areas and modes
    (off, read, ask, write) to tools: a new catalog tool goes into an area there, or is named
    as left out.
  - `ask_agent` (`agents/toolbox/asking_agents.py`, SQL `ask_repository.py`): the question is a
    message of hers in her DM with the agent; the chat's run waits (`run_ask`,
    `asks.settle_due`) and the call runs again when the answer is there
    (`ToolSpec.under_way`: a call that went out is never asked for a release again). An
    `autonomous` agent is asked only after her release, whose card says so (`ask_subjects`). The
    answer brings everything the asked run read into `ctx.reads` (spaces, pages, marks), so
    the leak rule, policy and marks hold as if the chat had read it. `closing.close` deletes
    a run's rows. `control_repository.due_waiting` leaves out runs with an unanswered `run_ask`.
  - What the chat had read travels with its question (`question_reads`, migration
    `a7c1e5d9f3b8`: ids, `released`; cascade with the message). A run given the question (its
    trigger, the history window, `read_conversation`, `search_past_runs`) notes it in
    `Reads.told` (journaled), judged by `agents/told.py` at every check, all questions
    together (`agents/whereabouts.find`, at most one statement a kind; never per question, never
    kept from one check to the next): policy, AI locks, trash
    and the outside mark hold whatever was released; a release lifts only who may read. The
    refused trigger ends the run `policy_blocked`, an earlier refused question is left out; an
    answer resting on one never leaves over `/mcp`. A new way to hand a run a message asks
    `told` too; a new kind of read goes into `step_records.reads_content` and
    `past_runs_repository.event_reads`, and into `whereabouts.ReadIds`, `Ids`, `Found`.
  - A chat is made with its first message: `ChatStart` (`/chat`) alone POSTs
    `/api/assistant/chats`. The field is `messaging/conversation/ComposerField` (role `textbox`
    in a chat). `messaging/dating.py` holds an untitled chat's row `FOR NO KEY UPDATE` from its
    first read; a row gone meanwhile is 404. A model without tools: `AssistantOut.without_tools`.
  - Files go to the person's own page for loose files; `FilesPageOut.no_ai` says when no AI
    reads there.
- Word and Excel files by AI (spec and plan `2027-01-01-word-und-excel-dateien*.md`, documents
  `CHAT.md`, `AI-AGENTS.md`; migration `b7d2f4a8c6e1`, data only: who forbade `create_page`
  forbids these; no setting):
  - `modules/office` (pure, no SQL, no network, no program): `document.docx` (Markdown through
    `markdown-it-py` into a DOCX of our own over `zipfile`),
    `spreadsheet.xlsx` (`XlsxWriter`; both packages are imported in this module alone); `formulas.py` admits named
    functions only, nothing that reaches outside the workbook. Bad input is a `*Problem` worded
    for the model.
  - Tools `create_document`, `create_spreadsheet` (level 2, WRITE, never over `/mcp`; area
    `wiki` of the AI chat): `file_making.py` makes and stores the file ahead
    (`ToolSpec.ahead`, its tombstone first), `file_target.py` says where it goes (a page only
    where agents write directly or in her own space, else the page for loose files), what may
    go there (`leaks_into`) and whether it is locked for AI (an AI reading there may not have
    what the run read), `file_writing.py` writes the row. The chat asks for a release anywhere
    but her own space unless it may write pages freely. An agent that keeps a wiki gets neither.
  - Files are made new only: nothing changes an existing one. No PowerPoint, no PDF.
- Whiteboards (spec and plan `2026-12-30-whiteboard*.md`, documents `WHITEBOARDS.md`;
  migration `e8c4a2f6d1b3`, no setting; `modules/boards`, frontend `features/boards`):
  - Tables `board`, `board_item` (note, text, frame, connection), `board_setting` (on by
    default). Off, or unseen: 404 `board.not_found`. A board's `revision` rises with each
    change and stamps the items it wrote; `GET …/items?since=` reads what is newer, `POST
    …/changes` writes up to 200 items atomically at their versions. Live `board.changed`
    carries ids only.
  - What an AI member sees goes through `boards/ai_reading.BoardReader` alone; a run notes a
    board it read in `Reads.boards`. AI only ever suggests (`suggest_board_notes`); nothing
    of a person's is changed or deleted by it.
  - Browser: `canvas/sync.ts` holds what is stored and what she did on top of it; nothing from
    outside takes an unsent edit away. A lost answer sends the very same request again (the
    ids are the browser's), after asking who is signed in; another's words never go under
    hers unseen (`store.settle`, `ConflictDialog`). `syncs.ts` keeps a board left with
    something unsent. The words are cleaned as the server does (`items.fitting`,
    `words.samples.json` holds both). `test/boardServer.ts` stands in for the server: change
    it with `boards/items.py`.
  - Votes, stickers, pictures and playing frames (spec `2027-01-01-whiteboard-ausbau-design.md`,
    migration `a3e7c1f9b5d2`): who reads a board votes (people only, `board_vote`); a vote
    raises the item's `revision`, never its `version`, and only counts leave the server, never
    who. The browser's signs are
    `canvas/signs.json`, held equal to the server's by `test_board_stickers.py`.
    A picture comes beside the edits (`canvas/extras.ts`: votes and uploads answer
    `BoardItemsOut`, taken by `sync.take`), as a JPEG the browser made (`canvas/picture.ts`);
    the server drops its metadata and never decodes it. AI gets a picture's description alone.
    `canvas/Presentation` shows `slides.scene` on a canvas of its own with `canEdit` off. The
    sidebar's list is `GET /api/boards`, spaces one is a member of. e2e
    `boards-votes.spec.mjs`.
  - A frame's place when played is `slide` (migration `a8d4f2c6b9e1`; 0: as it lies), reckoned by
    `canvas/slides.ts` alone, for the numbers too. A chosen arrow's ends are grips
    (`canvas/ArrowEnds`), led elsewhere by a change of `source_id`/`target_id`; `canvas/batch.ts`
    sends no change whose new end is not there yet. Nothing selected loses its corners: on a
    small thing they stand outside (`.outside` in `board.css`).
  - `@xyflow/react` is imported in `canvas/` alone, a chunk of its own; no HTML in words. All
    that the mouse does the keyboard does too. e2e `boards.spec.mjs`, `boards-care.spec.mjs`.
- Lock for AI down the tree: `ai_lock.AiLockService.set_branch`; whatever comes below a locked
  page (made, moved, imported: `siblings.locks`; restored: `trash.restore`) is locked with it.
  A new way to put a page somewhere asks the parent too; a restore asks up through trashed
  parents (`_locked_above`).
- Obsidian (spec and plan `2026-12-25-obsidian*.md`, documents `OBSIDIAN.md`; migration
  `c6e8a0b2d4f1`, no setting):
  - `modules/wiki/vault/`: what a page is as a note and back, shared by import, export and
    sync. `names.py` (page title → path; folded, NFC; " 2" for siblings), `tree.py` (a
    space's paths; a blank page with children is a folder alone), `notes.py` (front matter:
    only `tags`, `title`, `status: draft`, `no_ai` are the app's; every other property keeps
    its bytes in `page.properties`), `links.py`/`code.py` (`[[…]]`, `![[…]]`, never inside
    code), `marker.py` (`.obsidian/to-herd-cats.json`: locks and order). Import and sync only
    ever lock for AI. `attachment.vault_path` is a file's place in the vault.
  - `modules/obsidian`: connections (key `herd_obs_…`, SHA-256 only, shown once; ended with
    the switch, the guest role, deactivation: `ending.py`), `auth.resolve` (Bearer → an actor
    held to the one space; 600 calls a minute in place of the write limit), the vault's
    routes and the plugin's ZIP. A closed space is 403 `obsidian.space_closed`, never an empty
    list: the plugin deletes what a list no longer names.
  - The plugin `frontend/obsidian/` (built by `npm run build` into `dist/obsidian`, no
    dependency at run time): `engine.ts` holds the sync over the ports of `model.ts`
    and never imports `obsidian` (tests with `fakes.ts`, `stub.mjs`). Nothing is deleted after a failed or partial list; a
    conflict keeps both texts.
  - Files change their page only through `vault/tree_repository.hand_over`, whose one UPDATE keeps
    the AI lock of the page left; a draft takes no file; A trashed page's file goes only to a
    live PUBLISHED page that shows it, one open to AI first; `restore` takes back what the restored
    pages show from pages in the trash, never from a live one (`tree_repository.shown`, one query for
    all files); a file only locked pages show stays locked. The marker names each file's page and effective lock. Export →
    import → export gives the same archive (`tests/test_vault_round_trip.py`). `names.fitting`
    cleans a path handed out; the plugin (`paths.fitting`) and `features/wiki/obsidian/stem.ts`
    reckon the same: change them together, with a sample in `names.samples.json`. `follow.ts`
    alone moves `known.at`; no two `known` share one. `engine.fuzz.test.ts` plays random histories. Whatever the plugin writes here goes through
    `locally(…)`: its failure is that file's, never the run's end. Only a copy named like a
    conflict that neither `known` nor the app has is held back.
  - The page's view `features/wiki/obsidian/remarkObsidian.ts`; the editor keeps the notation
    as text (`collab/callout.mjs`). e2e `obsidian.spec.mjs`; private path
    `test_private_path_obsidian.py`.
- A space's three exports have names of their own: `<slug>.zip`, `-obsidian.zip`, `-okf.zip`.
- Open Knowledge Format (OKF 0.3; spec `2026-12-30-okf-und-ki-wikis-design.md`, part A;
  document `OKF.md`; no migration, no setting; `modules/wiki/okf/`): export
  `GET /api/spaces/{id}/export?format=okf`, import through the wiki's one import route
  (`transfer.py` asks `bundle_of`, then `is_vault`, else Markdown). `concept.py` page ↔ front
  matter: what the app leads (`_LED`) is read on its own, as text, line by line
  (`vault/front_yaml.load(texts=True)`), every other property keeps its bytes, properties no
  YAML reader takes travel in `x-to-herd-cats-ai-properties`; `links.py`, `paths.py` (paths in
  NFC, compared by `paths.key`), `index.py` (`index.md`, `log.md`, and
  `_attachments/to-herd-cats-ai.json`, which says of every file whether it is locked, never
  the front matter: that has a limit), `bundle.py`. An import only locks, in doubt too:
  `Bundle.locks`, `no_ai` as well as our own key. Front matters are read once, before the
  transaction. People and agents by id alone (`generated`). Any YAML above a wiki text goes
  through `front_yaml.load`. `tests/support/okf_check.py` holds an export to the format;
  `test_okf_hardening.py` and
  `test_okf_damaged.py` the two reviews. Nesting is judged by what the YAML parser meets
  (`front_yaml._check`), never by counting brackets: libyaml composes on the C stack.
- A wiki AI keeps (same spec, part B; documents `WIKI-CARE.md`/`WIKI-PFLEGE.md`; migration
  `f1b5d9a3c7e6` on `c9e3f7a1d5b2`, no setting; `modules/wiki_care`): `GET|POST
  /api/spaces/{id}/care` puts together what there is (agent, four pages, three automations in
  the caller's DM with the agent, for `write` the space's `agent_write_policy`) in one
  transaction through their own services; nothing works by itself here. `wiki_care` names a
  space's agent; only one not active is replaced. Own space: a personal agent; elsewhere
  `agent.manage` and `space.manage` as a member. All words are in `texts.py` (de, en): how the
  agent works stands in its instructions and the page of rules, never in code. It gets only
  the writing tools for pages (`WRITES`). Who keeps a space is `_owners` (active agent, member,
  a task of a person still acting); `SpaceOut.kept_by_ai` (`CareRepository.kept`, the same
  meaning) tells every reader that it is so, also without `ai.use`, never by whom. Obstacle
  `not_member`: an admin who reads the space by admin power alone. Frontend
  `features/wiki/care` (`access.caresFor` decides who is offered it). For it: a run an automation
  started sees no drafts when its agent is `autonomous` (`allowed_actor(by_itself=)`), a page
  the rule's own agent changed starts no `page.changed` rule, `attachment.uploaded` is
  `COLLECTED`, `read_page` comes in parts and names the page's files. Whatever its
  instructions: `guard.only_by_proposal` lets the carer's `update_page` write only the index and
  the log named in its instructions (`CareRepository.kept_page`) and pages it, or an agent that
  kept the wiki before it, wrote alone (`keepers_alone`); `makes_by_proposal` keeps `create_page`
  out of the sources and from a second page of rules;
  `CareRepository.lies_loose` keeps its rules from `space_files_page`; `space.imported` (outbox,
  `space_id` only) brings its weekly check forward (`handlers.py`). The care's own tasks are the
  agent's first `TASKS`, never told by their words.
- Setup wizard (plan `2026-12-18-einrichtungsassistent.md`, Tasks 1–2; migration
  `f9d5b3a7c1e4` on `e7c3a1f5b9d2`, expand only; setting `HERD_SETUP_ENABLED`, `true`,
  API; `modules/setup/{models,repository,state,code,schemas,service,router,notice,
  catch_up}.py`; docs `ANMELDUNG.md#die-erste-person`, `SICHERHEIT.md#einrichtung`,
  spec 12.8):
  - `installation_setup`: one row (`id` 1), no `org_id` (the installation's, before any
    organisation), `nonce` (16 random bytes), `completed_at`; retention `Keep`. The
    migration writes it, completed when a person exists already. `state.is_open`: the
    switch on, `HERD_SECRET_KEY` set, the row there and not completed, and no person;
    once closed it is remembered per process (`state.forget` in tests, autouse fixture
    `setup_forgotten`). `orgs/service.ensure_bootstrap` returns a `Standing`: people
    complete the mark; a mark set without people makes nobody; the `HERD_BOOTSTRAP_*`
    owner goes through `found_installation` (the one path that makes organisation, owner,
    personal space, „Allgemein“ and `#allgemein`, and sets the mark); without switch or
    key `UNAVAILABLE` (log `setup.unavailable`). A mark set without people while
    `HERD_BOOTSTRAP_*` are set logs `setup.closed_without_people` (review SB-5). A start
    before the migration (`SetupRepository.present(table)`, `to_regclass`) logs
    `setup.not_migrated` (review SB-4) and reaches, without a restart, what a start after
    it reaches (review SU-1): people there, the mark waits for the migration (closed in
    memory); `app_user` there and nobody, the `HERD_BOOTSTRAP_*` owner is made at once
    (`found_installation(..., marked=False)`, the migration sets the mark); else
    `Standing.WAITING` (`state.wait_for_migration`, closed meanwhile). `SetupService.
    is_open` (the setup routes), `AuthService.login` and the OIDC `FlowService.start`
    (review RS-1: an API-only sign-in finds the `HERD_BOOTSTRAP_*` owner) call
    `catch_up.when_waiting`, which reads only the in-process flag once not waiting (no
    other request ever asks), else runs `catch_up.catch_up`: under a per-loop lock and
    the advisory lock `bootstrap`, once `installation_setup` and `app_user` exist,
    `ensure_bootstrap` again, committed, log `setup.caught_up`, and while open
    `notice.announce_in` prints the two lines once; a refused `HERD_BOOTSTRAP_*`
    password there is rolled back, logged once per process as the error
    `bootstrap.refused` with its code (`state.first_refusal`), and the process keeps
    waiting, judged again by the next such call (review RS-2; `_found_from_env` logs
    nothing itself: `launch.bootstrap` and `catch_up` do) (`test_setup_unmigrated.py`,
    `test_recheck_setup.py`).
    `launch.serve` prints, while open, `notice.announce`'s two lines on stdout (never
    through logging): the address `<HERD_PUBLIC_URL>/setup` (without the URL the path in
    words, review SB-6) and the code (`setup: Einrichtungscode / setup code: …`, the line
    the smokes and e2e read).
  - The code (`code.setup_code`): Base32 of HMAC-SHA-256(HKDF(`HERD_SECRET_KEY`, info
    `to-herd-cats-ai setup code v1`), nonce), 100 bits as `XXXXX-XXXXX-XXXXX-XXXXX`;
    compared case-, space- and dash-blind in constant time. Only the nonce is stored.
  - Routes (`router.py`, exempt from the write limit: anonymous, held by the failure
    limiter): `GET /api/setup/status` (`public`, always 200 `{open}`), `POST
    /api/setup/code` (204; 403 `setup.code_invalid`, counted by a `FailureLimiter` per
    address `setup-code-fail-addr:<limit_key(address)>` at
    `login_ip_rate_limit_per_minute`, 429 `setup.limited`) and `POST /api/setup` (the
    code again, `SetupIn`: organisation and name stripped before their 1–120 is judged
    (blanks only 422, review SB-1), address, password by the app's rules,
    locale, zone; under the advisory lock `bootstrap` asked again, 409
    `setup.completed`; 201 `MeOut` with her session, audited `setup.completed`
    `{"via": "wizard"}`). Both POSTs carry the router dependency `setup_open`: closed,
    404 `setup.not_found` before the body is validated (FastAPI decodes the JSON first:
    text that is no JSON is 422, review SB-2; guard `setup` in `tests/route_table.py`).
    Wrong codes count per client address: without the proxy in
    `HERD_FORWARDED_ALLOW_IPS` that is the proxy's (`docs/BETRIEB.md`, review SB-3).
    Code and password never in a row, log or answer
    (`tests/test_private_path_setup.py`). Tests `tests/factories_setup.py` (`fresh`,
    `settings_with`, `setup_body`, `code_of`), `test_setup_{migration,state,code,routes,
    races,notice,unmigrated}.py`, the review's `test_review_setup_backend.py`.
- Setup wizard in the browser (plan `2026-12-18-einrichtungsassistent.md`, Tasks 3–4;
  no route, no migration; `frontend/src/features/setup/`, routes
  `app/router/setupRoutes.tsx`, texts `locales/{de,en}/setup.json`):
  - `/setup` (before the sign-in, `SetupPage`: `CodeStep` language at once through
    `setLocale` and the code checked by `POST /api/setup/code`; `AccountStep`
    organisation, name, address, password, zone through `ZoneOptions`, the browser's
    first, checked by `form.accountProblems` against `bodySchema('SetupIn')`, the
    password's length `form.PASSWORD_MIN` from `openapi.json`; `SummaryStep` then
    `POST /api/setup`): each step focuses its heading (`tabIndex=-1`), the steps an
    `<ol>` with `aria-current="step"`, every field with its help text. Code and password
    live in the page's state alone (`autocomplete="off"`, mutations `gcTime` 0, no
    storage); a 409 `setup.completed` or 404 `setup.not_found` shows „Die Einrichtung
    ist bereits abgeschlossen“ with the way to `/login`. A refused account step focuses
    its first wrong field (`form.FIELDS` order, review SU-2); the summary breaks only the
    address anywhere (`[overflow-wrap:anywhere]`), other values by words (`break-words`,
    SU-5).
  - `queries.setupQuery` (`['setup','status']`): any failure reads as closed
    (`answered: false`, asked again next visit); a closed answer is kept for good
    (`staleTime` Infinity). `loginRoute.beforeLoad` asks it (`fetchQuery`) once nobody
    is signed in and goes to `/setup` while open; `/setup` sends someone signed in to
    `/spaces` and a closed or unreadable status to `/login`. The tests' `mockApi`
    answers `GET /api/setup/status` `{open: false}` unless a test names its own.
    Every `setup.*` literal of `backend/app` is worded (`features/setup/errors.test.ts`,
    `NOT_ANSWERS` the log event `setup.unavailable`).
  - After it, `/welcome` „Erste Schritte“ (`setup/welcome/`, behind the sign-in,
    `backup.manage` only, else not found; also a card „Erste Schritte“ first in
    `AdminHome`): `cards.cardsFor(me, data)` (pure; a card per step whose page's right
    she holds: people `user.manage`, OIDC provider, second factor, AI connection
    `ai.manage`, backup, demo (absent on 404), documents) with the state `open`, `done`
    or `unavailable` read only from the existing lists (`welcome/queries.useWelcomeData`:
    a second person, a provider, `enabled_at`, a connection, an archive, a demo load
    `done`; no backend state, nothing stored), said in words beside an icon; each links
    its page and its document (`HelpLink`, `docs.ts` now also `dockerServer`,
    `benutzung`); the demo card opens the backup page's `DemoLoadDialog` in place.
- Stopping (audit AU7-1): `app/launch_servers.py` runs a process's servers
  (`HttpServer(config, last=)`, `run_servers`): the internal API server is `last`, it
  stops only once the public one and the collab child ended (the child saves its open
  pages through it) or `LAST_AFTER_SECONDS` (20) after the stop began. Proofs
  `tests/test_audit7_shutdown_order.py`, `collab/test/integration-restart.test.mjs` (the
  real `server.mjs`).
- Heap: `app/core/heap.freeze_startup_heap` (gc.collect + gc.freeze) runs in
  `app.launch.serve` once the servers are built (api, all, worker): full collections no
  longer walk the start-up heap (200–300 ms each before); `scripts/measure_calendar.py`
  does the same. Tests never freeze the pytest process: the autouse fixture
  `no_heap_freeze` (`tests/conftest.py`) replaces it; `test_launch.py` proves serving
  calls it.
- Calendar measurements (M10 Tasks 3c and 23, Steckbrief „Kalender (M10)“):
  `HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_calendar <command> --out
  run.json` (the URL never on the command line; a database whose name holds no
  `measure` is refused unless `--own-database`) with `window` (stock
  `measure_calendar_seed.py`), `freebusy`, `reminders` (worker processes), `sync` (the
  CalDAV stub as a process, `measure_calendar_caldav.py`, one worker) and `import`, each
  `measure_calendar_<command>.py`, in any order on one database (the stock and the
  import in the installation's organisation, the only one that signs in; other runs in
  organisations of their own, `measure_calendar_people.py`); options in
  `measure_calendar_cli.py`; worker processes and sampling (resident sets, a child's
  own `VmHWM`, never `RUSAGE_CHILDREN`) in `measure_calendar_procs.py`;
  `measure_calendar_report.py` judges the files (gates per command, checks in
  `measure_calendar_checks.py`; tests `test_measure_calendar_{report,checks,procs,
  people}.py`). The load test's calendar scenario: `deploy/compose/loadmix.py
  --scenario calendar` (`loadcalendar.py`, free/busy on every fifth turn to stay below
  its limit; `loadsetup.py --events N`).
- Conversion measurement (M5 rest Task 7, Steckbrief „Gemessen: Umwandlung von Anhängen
  (M5-Rest)“): `HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_conversion
  --out run.json` (the same database rule as below): `FILES` 200 attachments of 200 KiB
  (text, Markdown, CSV, HTML by turns, `file_of`) stored through
  `AttachmentService.add` into a data directory the worker process reads, made due at
  once and the outbox's channel notified; targets fixed in the file (`TARGETS`: ≤ 120 s,
  the worker's RSS growth ≤ 50 MiB, a child ≤ 300 MiB, none failed; `misses`, exit 1),
  the child's peak measured apart by `RUSAGE_CHILDREN` in a process whose only child it
  is (`child_peak_mib`). Measured 18.12.2026: 25.5–26.2 s, growth 2–3 MiB, child
  16.3 MiB, all met. Tests `test_measure_conversion.py`.
- Mail measurements (M11 Task 23, Steckbrief „E-Mail (M11)“, `docs/MAIL.md` „Grenzen“):
  `HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_mail <command> --out
  run.json` (the URL never on the command line; a database whose name holds no
  `measure` is refused unless `--own-database`; `child` needs no database) with `view`,
  `memory`, `hanging`, `child`, `intake`, `intake_slow` (`measure_mail_view.py`,
  `_child.py`, `_intake.py`; processes, people and mailboxes `measure_mail_app.py`,
  `measure_mail_seed.py`, the API and worker through `measure_calendar_procs`), against
  the IMAP stub as a process (`tests/support/imap_stub_process.py`: TLS with its own CA
  in `SSL_CERT_FILE`, `--delay-ms` before each greeting, `--mode silent`, mails made of
  a size, JSON `{port, ca}` on stdout). `measure_mail_report.py` judges the files
  against targets fixed in it beforehand (`STUB_DELAY_MS` 200, `LATENCY_GATES`,
  `MIN_CALLS`, `LIMITS`; exit 1 on a miss; tests `test_measure_mail_report.py`).
  Measured 17.12.2026 (4 vCPU, shared): child p95 113–114 ms, memory +28–35 MiB,
  intake 100 mailboxes 56–68 s (0.19–0.23 intervals) met; the view with 20 at once
  (list p95 539–717 ms, 8 of 200 `mail.busy`: the gate's 8 slots and 4 waiting) and 8
  hanging servers (they hold every slot for 15 s, 34 of 50 ordinary calls 429) missed,
  remedies in the Steckbrief, not built; MB-7 (a poll round waits for its slowest):
  8 slow servers stretch the pass to 524 s (1.75 intervals at 5 minutes). Gmail is not
  measured.
- Google REST (M11 Task 2, decisions 7–9, I5, I11; no migration, setting or route):
  - `core/google_transport.py` is the one transport to Google (the calendar's
    client and `core/google_api.py`): `send` through `core/egress.py` (`RULES`:
    https, no private host; the proxy `HERD_AI_EGRESS_PROXY`), no redirect followed,
    `Accept-Encoding: gzip, deflate` and the body inflated in bounded slices, counted
    after unpacking against `max_bytes` (`TooLarge` `google.too_large`; with `into=` a
    success's slices are handed on instead of held, its `Answer.body` empty),
    `User-Agent: to-herd-cats-ai/<version>`; failures `google.blocked|timeout|tls|unreachable|
    encoding`; `reason_of`, `waiting` (429 and 403 `THROTTLED` wait `Retry-After`,
    default 1 min, 1 s–1 h; `QUOTA` 1 h). Errors `GoogleError` (`code`),
    `NotAuthorized`, `Unavailable`, `TooLarge`, `Throttled(retry_after)`; codes only,
    never the answer's text or a header value.
  - `core/google_api.py`: `GoogleAccess(connector_id, purpose, headers, renew,
    origins)` holds plain values and two functions (`repr=False`), never an ORM row;
    `access_for(session, connector, purpose)` builds it in the caller's short
    transaction without any network call (purpose and OAuth kind checked,
    `oauth/tokens.plain_token`); `headers()` renews a token about to expire and
    `renew()` one Google refused (`oauth/tokens.renew`, its own unit), both with no
    transaction of the caller open. `call(access, method, url, *, params, max_bytes,
    seconds, allow)`: only to `access.origins` (`GOOGLE_ORIGINS`, else
    `google.origin_refused`, nothing sent), `seconds` in all (`google.timeout`), 401
    renewed once and sent again; 403 `insufficientPermissions`/`authError`
    `NotAuthorized`; `allow=` statuses come back, any other `google.http_<n>`;
    `content=` a JSON body (`repr=False`), `judge=False` hands every answer back
    unjudged (Gmail's send judges it itself, M11 Task 10); `params` take lists. A
    credential failure maps to `google.wrong_purpose|credential_unreadable|
    secret_key_missing|credential_unavailable`.
  - `modules/drive` (read only, scope `drive.readonly`): `client.DriveClient(access)`
    `get` (403 without a wait and 404 both None), `children`, `search` (≤
    `MAX_FOLDERS` 40 folders and `MAX_QUERY_CHARS` 4,000 a request, `ids.fits` packs
    them), `export` (`mimeType` alone), `download` (a stated size beyond `max_bytes`
    `TooLarge` before asking; 403/404 `FileUnavailable` `google.file_unavailable`);
    every call `supportsAllDrives=true`, every listing `includeItemsFromAllDrives=true`
    and `corpora=allDrives`; metadata and listings ≤ `META_BYTES` (1 MiB).
    `ids.py`: ids `[A-Za-z0-9_-]{1,128}`, page tokens, search texts (≤ 200) quoted
    (`\\`, `\'`), links built from the checked id alone (`web_link`); `InvalidId`,
    `InvalidQuery`. `remote.py`: `RemoteFile` (name `repr=False`), `Listing`; an
    answer that does not read is `google.invalid_answer`. A file's name never reaches
    an error or a log.
  - Tests: the stub `tests/support/google_drive_stub.py` (https `drive.test`,
    `elsewhere.test`; its q parser `google_drive_query.py`; modes `refused` tokens,
    `forbidden`, `all_drives`, `max_query`, `huge`, `packed`, `drip`, scripted answers
    and redirects by `fail(...)`, `log`, `searched`), fixtures `tests/factories_drive.py`
    (`drive_stub`, `drive_egress`, `fixed_access`, `drive_connected`, `connector_of`;
    import them), `test_google_api.py`, `test_drive_client.py`.
- Clocks: `WallClock` lives in `core/clock.py` (wall time for sessions, TOTP and rate
  limits; the e2e clock moves `SystemClock` alone); `auth/timing.py`, `totp/timing.py`
  and `calendars/freebusy.py` import it from there.
- HTML as text (M11 Task 8, decision 10): `core/html_text.py` is the only code that
  imports `html.parser` (`tests/test_mail_imports.py`): `to_text(html, limit=)` and
  `to_markdown(html, limit=)` → `Text(text, truncated)`, never raw HTML out; counted
  nodes (`MAX_NODES` 200,000) and depth (`MAX_DEPTH` 200), `DROPPED` elements (script,
  style, head, forms, media, frames, …) with their content, links only `https`,
  `http`, `mailto` (`html_writer.link_target`, cleaned like text: no C0/C1, bidi,
  U+2028/2029 or lone surrogate, review R8-11), an open `<head>` ended as browsers end it,
  by the first element it may not hold, by text or by `<body>` (`IN_HEAD`, `_end_head`,
  audit AU8-1), Markdown escaped and fenced (`<`,
  `>` and `&` as entities, so no autolink or HTML node arises, RC8-6; a line's leading
  list, setext or rule mark too, `Writer._marking_nothing`)
  (`core/html_writer.py`, the output side: a stack of containers, list items and
  quotes, whose prefix every line of a fence carries, R8-8, joined once while the
  containers stay, RC8-5; a table row's cells judged by a count of inked pieces,
  never by joining the row, R8-5); the escaping itself is `core/markdown_escape.py`
  (`clean`, `MARKDOWN`, `line_start`; `markdown_text(value)` escapes plain text as
  `Writer` does, M11 Task 6: a Drive file's text, a table's cell).
- Converters (plan M5 rest Task 1, decisions 1, 2, 7; no migration, no setting;
  `modules/conversion/{registry,texts,tables,bounded,child,transport}.py`, pure: no SQL,
  no network; `tests/test_conversion_imports.py` refuses SQLAlchemy, `app.core.db`,
  `app.core.config`, `drive`, `wiki` and FastAPI there):
  - `registry.py`: the one register `CONVERTERS` (MIME → `Converter`, bytes →
    `Markdown(text, truncated)`), `register`, `convertible_type(mime, *,
    is_folder=False)`; it holds `text/plain`, `text/markdown` (and `text/x-markdown`),
    `text/csv` and `text/html`, frozen as `IN_A_CHILD` (what the bounded child
    converts); `drive/takeover` adds Google's three types to the same dict, which run
    in process only; `register` refuses a built-in type (`ValueError`; review M5
    RA1-2). A type without a converter is never converted (no state, no error).
  - `texts.py` (moved from `drive`, unchanged but `MAX_CHARS` = 200,000 written out,
    a page's `MAX_CONTENT_CHARS`, checked by `test_conversion_registry.py`): Markdown
    kept (cleaned, `data:` reference definitions dropped), plain text escaped
    (`core/markdown_escape.markdown_text`, `line_start`) with its paragraphs and hard breaks, a line's
    leading `-`, `+` or `=` and a leading number's `.`/`)` escaped too (no list,
    heading or rule, review M11 R6-2; written paragraph by paragraph, stopping past
    `MAX_CHARS` with the same result), HTML only through `html_text.to_markdown`; all
    cut at 200,000 characters (`truncated`). `tables.py`: CSV as one table, ≤ 500 rows
    below its head, ≤ 50 columns, cells escaped (`|` too), a cell beyond 1,000
    characters cut and the table `truncated`; `from_csv` takes the delimiter (`,`,
    `;`, tab) its first line holds most often outside quotes (`delimiter_of`, ≤
    `SCAN_CHARS`; a tie the earlier), `from_sheet` (Google's export) always `,`
    (review M5 RA1-7).
  - `bounded.convert_bounded(path, mime, *, cpu_seconds, max_chars=texts.MAX_CHARS)`:
    the converter in a child (`child.py`, `python -E -s -m`, args `CPU MEMORY MAX_CHARS
    MIME PATH`, only `PATH` and `LC_ALL`, RLIMIT_CPU `cpu_seconds`, RLIMIT_AS 1 GiB,
    wall time `WALL_FACTOR` (2) times the CPU time; it reads the spooled file itself),
    the answer JSON `{text, truncated}` read up to `answer_bytes(max_chars)` (4 bytes a
    character + 1 MiB); `transport.load` takes exactly what `dump` writes: an answer
    not starting `{"text":` is refused before it is parsed, nesting beyond the JSON
    reader's stack (`RecursionError`), NUL and a lone surrogate are refused too
    (`TransportError`; review M5 RA1-1, RA1-3). Anything else, a kill, a non-zero
    exit, the wall time or a failing spawn (`OSError`) `TooCostly` (log
    `conversion.child_failed` with the exit status only): a missing spool file, a kill
    from outside and a failing interpreter read so too, though the file may be
    blameless (RA1-8); a type not in `IN_A_CHILD` (Drive's Google types too)
    `ValueError` before a child starts. `gate()` is a `SlotGate` per event loop
    (`SLOTS` 2, `QUEUE` 8, `WAIT_SECONDS` 10, else `Busy`); `TooCostly` and `Busy` are
    plain exceptions for the worker's loop (Task 3). Tests
    `test_conversion_{registry,bounded,hostile,imports,fixes}.py` (the import scan
    resolves relative imports, and a real child's `sys.modules` holds no SQLAlchemy,
    settings, database, Drive or wiki; wall time and address space end a stand-in
    child); `tests/support/conversion_hostile.SHAPES` (19 shapes of 5 MiB, each < 15
    million counted calls in process, `HERD_TEST_CONVERT_WALL=1` times them),
    `tests/support/conversion_children.py` (stand-ins that misbehave, chosen by the
    file's text).
- Attachments converted (plan M5 rest Task 3, decisions 4–7, 11; migration
  `b3d5f7a9c2e4` on `f9d5b3a7c1e4`, expand only; settings `HERD_CONVERT_MAX_BYTES`
  (5 MiB, 64 KiB–25 MiB) and `HERD_CONVERT_CPU_SECONDS` (20, 1–300), worker only,
  `core/config_convert.py`, chart `convert.maxBytes`/`convert.cpuSeconds` through
  `herd.convertEnv` in `herd.workerOwnEnv`, both Compose files' worker, never the
  Docker server stack; `wiki/{conversion_models,conversion_repository,conversions,
  conversion_outcome,conversion_metrics,conversion_gauges}.py`, `worker/conversion.py`):
  - `attachment_conversion` (one row per attachment, `attachment_id` PK, FK cascade,
    so it goes with its attachment and its page's purge; `org_id`; `state`
    queued|done|failed; `error_code` only when failed, `markdown` (deferred, never in
    a list) only when done, both by checks; `truncated`, `attempts`,
    `next_attempt_at`, `leased_until`, `converted_at` (when done or failed),
    `version`; a generated `search_tsv` over the text's first `search_chars`
    characters with its GIN index for Task 5 (review M5 RA3-1: PostgreSQL refuses a
    vector over 1 MiB of lexemes, which 200,000 characters of distinct short words
    pass; `conversion_outcome.done` writes in a savepoint and, refused with SQLSTATE
    54000, again with 3/4 of the characters, down to none, and so while the stored
    vector exceeds `conversion_outcome.SEARCH_BYTES`, 786,432 as PostgreSQL counts it,
    `ConversionRepository.search_bytes`: the column is generated, so a restore reckons
    it again, maybe under another stemmer, module review MA5-5;
    `test_conversion_search_fit.py`);
    `id` a synonym of `attachment_id` for `lease_repository.claim`, `due_order` by
    `next_attempt_at` then `attachment_id` (`claim` takes a tuple); retention `Keep`).
    `AttachmentService.add` calls `ConversionService.enqueue` in its transaction for a
    type of `lanes.CONVERTIBLE` (`IN_A_CHILD`, PDF and Office; bullet „Lanes“), the wiki
    import too; `AttachmentOut.conversion` (`ConversionOut`: state, code, truncated,
    converted_at, version; null without a row), read for a page's list in one
    statement (`AttachmentService.conversions`). `ConversionService.retry(actor, id,
    version)` (only from `failed`, `page.edit`, 404 `attachment.not_found` like an
    unseen attachment, 404 `attachment.not_convertible`, 409
    `attachment.conversion_version_conflict`/`attachment.conversion_state`) is Task 4's route.
  - PDF and Office files (Task 8, decisions 12, 13; migration `e9a1c3b5d7f2` on
    `d7f9b1c3e5a8`, expand only; `docs/WIKI.md` „PDF and Office files: the role
    `convert`“). Lanes: `attachment_conversion.lane` `text`|`docling`
    (`conversion/lanes.py`, pure: `Lane`, `DOCUMENT_TYPES`, `CONVERTIBLE`,
    `lane_of(mime, docling=)`; index `ix_attachment_conversion_lane_due`).
    `HERD_CONVERT_DOCLING` (`false`; API at the upload, the worker's cleanup) only chooses
    who reads PDF, DOCX, XLSX and PPTX: off the worker (lane `text`, next bullet), on the
    role `convert`. After a change of the switch `ConversionRepository.follow_the_switch`
    (the cleanup's backfill) moves them: on, those waiting, failed or read in part go to
    the role; off, those waiting go to the worker; never a leased row.
    - The worker's own readers (spec `2026-12-30-chat-und-dokumente-design.md`; no setting):
      `documents.DOCUMENTS` (type → reader), run by `child.py` alone, never in the register:
      `pdf_text` (`pypdf`, imported nowhere else), `docx_text` with `docx_numbering`,
      `xlsx_text` with `number_formats`, `pptx_text`, over `office_package` (ZIP under
      `office_limits`) and `office_xml` (the only other module with expat,
      `tests/test_caldav_xml.py`: a DTD refused, events only, never a whole tree).
      `document_text` gathers up to 200,000 characters. 25 MiB a file whatever
      `HERD_CONVERT_MAX_BYTES` says, `bounded.DOCUMENT_MEMORY_BYTES` 256 MiB: it must fit
      beside the worker in the chart's 512 MiB. What is not read (a scanned page, a chart,
      an uncomputed formula, a cut) marks the text `truncated`, never silently; a password is
      `conversion.protected`. A new shape of file joins `tests/support/document_hostile.py`
      (counted by `test_document_hostile.py`).
    - Role `convert` (`HERD_ROLE=convert`, `app/convert/main.py`; only in the convert
      image): one `ConversionLoop(lane=Lane.DOCLING, docling=…)` beside the internal
      port, no migration, no session or key. Without its interpreter or models it ends
      with exit 5 (`launch.CONVERT_EXIT_CODE`; `convert.docling_missing`,
      `convert.models_missing`). It spools to `/tmp/herd-convert` (its `/data` is
      read-only; `docling_bounded.spool`, emptied at the start by `clear_spool`, RA8-12).
      `main.hold_in(limits)` first makes the process undumpable (its `/proc` closed to the
      child; without Landlock tini and the health check still show the same environment,
      re-check RC8-3), lets it adopt what a child leaves (`conversion/leftovers.py`,
      subreaper; ended after each child, else `conversion.child_left`, RC8-5) and logs
      `convert.landlock_missing` where the kernel has no Landlock,
      `convert.landlock_refused` where a first child (`docling_bounded.held_in`) does not
      come up under the rules (RC8-9).
    - Attempts (both lanes, RA8-7): counted when they begin (`conversion_outcome.begun`,
      `MAX_ATTEMPTS` 5, then `GivenUp`: `conversion.error`), given back when the process
      stops in the middle or its slots are taken (`released`).
    - `conversion/docling_bounded.convert_docling`: `office_limits.check` (≤ 5,000
      entries, ≤ 200 MiB unpacked) before a child starts; one child per file
      (`docling_child.py`, `python -E -s -m`, the interpreter of Docling's own environment
      `HERD_CONVERT_DOCLING_PYTHON`, set by the image), its own process group, wall time,
      `RLIMIT_AS`, a cleared environment with Hugging Face's offline switches; whatever it
      started ends with it, however it ends (RA8-6). `conversion/confinement.confine`
      (Landlock by ctypes, standard library alone, RA8-4): the child reads `SYSTEM`, the
      programs, the models and its job, writes only its job directory, no TCP from Linux
      6.7; what Docling newly needs to read goes into `SYSTEM`. `TooLarge` (> 200 PDF
      pages, slides, sheets, counted by the libraries Docling reads them with; Word has
      no page limit, RA8-11) or `TooCostly`; pages that fail leave the rest, truncated
      (RA8-14). `docling_child.py` and what it
      imports of the app need the standard library alone (nothing of the app's packages is
      in that environment); the only file that imports `docling`
      (`tests/test_conversion_docling_child.py`).
    - PDF: layout heron and TableFormer V2 on the CPU (torch); pages without text by
      Tesseract (`deu`+`eng`, `HERD_CONVERT_OCR`, `true`), also a page of fewer than
      `docling_child.LITTLE_CHARS` (200) characters under one picture over `COVERED`
      (60 %) of it (a stamped scan, review M5 MB5-3): then written page by page, the text
      layer's text before OCR's unless every word of it, as spelled and as often, is in
      OCR's (`docling_child._words`, never a count of letters, audit AU1-1; `pdf_pages` →
      `Pages(runs, layers)`). Any other page with text never; no cloud, no plugin,
      nothing fetched.
    - Tables: Docling drops words its table model finds no cell for, whole rows too.
      `conversion/table_words.keep_all(result)` (review M5 MB5-1; standard library alone,
      before the export) puts each back into the empty cell its column and row name, a
      lost line between two placed rows whose words each fit one column into a row of its
      own (never inside a row span; a line within the height of a placed row's words,
      beside a text that wraps, belongs to that row, audit AU1-4), anything else as a
      paragraph behind the table (with
      the table's `prov`, else an export by page loses it); never writes over Docling's
      text; beyond `MAX_PAIRS`, or where Docling's classes are not as known, the text is
      marked truncated. Proof with Docling's own classes:
      `tests/support/docling_tables.py`; the rules `tests/test_table_words.py`.
    - Environment `backend/convert/` (`pyproject.toml`, `uv.lock` of its own, as its
      `tokenizers` conflicts with the extra `embedding`; `torch-cpu.txt`: PyTorch's CPU
      wheels by hash, `--no-deps`; `setuptools` left out, it bundles an LGPL package).
      Never PyPI's torch (NVIDIA), never PyPI's `lxml` wheel (GNU libiconv, LGPL): built
      from its source on a static libxslt built without crypto from the source package of
      the base image's Debian release (`apt-get source`; GNOME's newer ones refuse its
      libxml2; Debian's binary links libgcrypt, LGPL; RA8-2/3, RC8-1). libxslt, Tesseract,
      Leptonica and tini are named by no scanner: looked up by hand before each release
      (`docs/OPERATIONS.md`, RC8-4).
    - Licences: `check_licenses.ALLOWED_CONVERT` (`ALLOWED` plus `MIT-CMU`, `BSL-1.0`;
      Jan, 23.12.2026) and `READ_IN_SOURCE_CONVERT` (per release) hold for that image
      alone, judged in its build (`<convert python> scripts/check_licenses.py convert`);
      `scripts/convert_licenses.py` puts every licence text into
      `/app/licenses/convert/` (`INDEX.txt`), those missing in a wheel from
      `backend/licenses/convert/`, and stops for a package without one. A new package or
      release is read there first; `NOTICE` names them.
    - Models: `conversion/docling_models.MODELS` (commit, size, hash and card licence
      pinned; Apache-2.0), fetched by `python -m app.stack fetch-docling-models`
      (`stack/fetch_docling.py` on `stack/hub_files.py`; exit 3 for another licence) into
      `HERD_MODEL_DIR/docling`; never in the image.
    - Image `Dockerfile.convert` (Tesseract and Leptonica from source by hash, tessdata_fast);
      Compose `compose.convert.yml` (services `fetch-docling-models`, `convert`; sets the
      switch for `app`, with `compose.nodes.yml` `.env` must; network `convert`,
      `internal`, with `db`, RA8-5; beside `compose.s3.yml` or `compose.roles.yml` add
      `compose.convert.s3.yml` or `compose.convert.roles.yml`, RA8-9/10,
      `tests/test_compose_convert.py`); chart
      `convert.docling.*` (`deployment-convert.yaml`, `job-docling-models.yaml`, the only
      pod with a way to huggingface.co, its name a hash of its rendered pod template
      (RA8-8: nothing that changes with a release goes in there),
      `pvc-docling-models.yaml`, two NetworkPolicies;
      rules `chart-rules-convert.sh`; the memory limit ≥ `memoryMb` + 512Mi or the render
      fails). Never the Docker server stack. Settings of the role alone:
      `HERD_CONVERT_DOCLING_MAX_BYTES` (25 MiB), `_SECONDS` (300), `_MEMORY_MB` (4096),
      `HERD_CONVERT_OCR` (`tests/test_conversion_settings_deploy.py`).
    - Gauges `herd_conversion_docling_backlog`, `herd_conversion_docling_lag_seconds`,
      read by the ordinary worker (so a missing role shows; the lag 0 while
      `HERD_CONVERT_DOCLING` is off, the backlog still counts, MB5-2); alert
      `HerdDoclingLagging`.
    - Proof: `scripts/convert_samples.py` (made files, German text) and
      `scripts/convert_check.py` (`missing`: every row of a sample's table by its own
      pattern, `scan.pdf` by its words alone, MB5-5) in the composite action
      `.github/actions/convert-image`
      (image, card licences, real conversions without a network, pages per minute, memory,
      `SMOKE_CONVERT=1`, Trivy), run by the workflow Models (job `convert`) and by
      `release.yml` (`prove-convert`, may not publish; hands the image and its id to
      `publish-convert`, which compares the id and pushes that very image as
      `ghcr.io/<owner>/to-herd-cats-ai-convert`, RA8-15, RC8-8). A failed file prints its
      child's last words (`said_by_a_child`; the role throws them away). Here
      `tests/test_conversion_docling.py` runs with `HERD_TEST_DOCLING_PYTHON` and, for
      PDF, `HERD_TEST_DOCLING_MODELS`.
  - Preview, retry, page (Task 4, decision 8; no migration, no setting;
    `wiki/{conversion_router,conversion_schemas,conversion_pages}.py`, router
    `conversions` included with `COUNTED`, guard `session`): every route reaches the
    file through `conversions.reach` (as the download: the attachment in
    `visible_space_ids`, its page `PageReader.readable`; an admin outside the space by
    its id, `space.admin_access` audited; else 404 `attachment.not_found` like an
    unknown id, U2; `test_attachment_markdown_rights.py`, an agent actor too).
    `GET /api/attachments/{id}/markdown` → `AttachmentMarkdownOut` (state, code,
    truncated, `markdown` only when done, converted_at, version; `Cache-Control:
    private, no-cache`; `ConversionService.markdown`, the text loaded through
    `ConversionRepository.get(..., text=True)`); no row 404
    `attachment.not_convertible`. `POST …/conversion` `{version}` →
    `AttachmentOut` (`retry` returns the attachment with its row, review RA4-6;
    audited `attachment.conversion_retried` with the page's id). `POST …/page` `{space_id, parent_id?, title?}` → 201 `AttachmentPageOut
    {page, truncated}` (`AsPage.create`: `page.create` in the target, unseen 404
    `space.not_found`, judged before the row; only `done`, else 409
    `attachment.not_converted` with `details.state`; `PageService.create(...,
    source=VersionSource.IMPORT, no_ai=attachment.no_ai or page.no_ai)`, a draft, no
    page event, so no mention tells anyone; `no_ai` read after the target's tree lock
    (`Siblings` passed on, review RA4-5) by `ConversionRepository.source_locked`: the
    file or its page locked, or its space's AI policy `none` (fail closed, RA4-4);
    title `title` or `title_from(filename)` (the last extension dropped),
    `cleaned_title`: NFC, `BIDI_CONTROLS` dropped, C0/C1 controls and U+2028/2029 as
    spaces, folded, ≤ 200 (ZWJ, ZWNJ, variation selectors and unassigned code points
    stay, RA4-2), empty 422 `attachment.title_invalid`; each call a new page; audited
    `attachment.taken_over` with `page_id`, `space_id`, `no_ai`; the new page's own
    `page.created` names its path, as Drive's take-over's). Codes worded in
    `locales/*/wiki.json` `errors.attachment.*`; tests `test_attachment_markdown.py`,
    `test_attachment_as_page.py`, the private path's second case; factories
    `converted`, `failed`; the review's proof `test_review_m5_task4.py`.
  - A page's search vector always fits (review RA4-1, migration `c4e6a8b0d2f5` on
    `b3d5f7a9c2e4`, `contract_of` the release: only `DROP EXPRESSION`): `page.search_tsv`
    is no longer generated but written by the trigger `page_search_tsv` (function
    `herd_page_search_tsv`, both in `ops/dump_toc.FUNCTIONS`/`TRIGGERS`) before every
    insert and change of `title` or `content_md`: the same expression over as much of
    the content as PostgreSQL's 1 MiB vector takes (the whole, else 3/4 of the
    characters again on SQLSTATE 54000; the title always fits), so no page write
    (create, save, import, a file's or Drive file's take-over) answers 500 for its
    text's density. The model maps it as a plain deferred column with `FetchedValue`
    (never written by the ORM); `tests/test_page_search_bound.py`. Going below
    re-creates the generated column over `left(content_md, DOWN_CHARS)` (100,000; at
    most 8 lexeme bytes a character), so such a page never stops the downgrade (MA5-4).
  - Search and agents (Task 5, decision 10, U2, U3; no migration, no setting):
    `wiki/file_search.FileSearch(session).find(actor, q, *, space_id, after, limit,
    within=None, ai_location=None) -> list[FileHit]` (SQL `file_search_repository.py`:
    the text match in a `MATERIALIZED` CTE on `search_tsv` selecting ids only, so the
    GIN index serves it whatever the rights estimate,
    `test_file_search.test_the_search_uses_the_gin_index`; then `page_seen` as for
    pages, `ai_readable(Attachment, …)` for AI, and only then `ts_rank_cd` on the
    conversion joined again by its key (`_RANKED`): nothing she may not see is ranked,
    review M5 RA5-2; a query without a positive term, `querytree(q) = 'T'`, matches no
    file and reads no conversion, `test_file_search_fixes5.py`); the snippet
    `ts_headline` over the searched prefix only, `left(markdown, search_chars)`, never
    the name). `SearchService.search` adds kind `file` (`HitType`, `FileHitOut`: id,
    page, filename, space, snippet, score) in the one ranking and cursor, none with
    `tag`; `for_ai` returns `FileHit`s too, which `reading.search` names `- file
    id=<attachment id> …` and notes as its page plus `Reads.attachments` (names and
    titles of every hit through `agents/toolbox/shown.shown`, the lines stopped by
    `shown.within` with a count of the hits left out, only the hits shown noted;
    review M5 RA5-5). The tool
    `read_attachment(attachment_id, part)` (`agents/toolbox/file_tools.py`, level 1
    READ, `CallContext`, source `file`): `wiki/file_reading.for_ai` (the attachment
    under `ai_readable` and its conversion in one statement,
    `file_reading_repository.py`; then `PageReader.for_ai`; else 404 like an unknown
    id, the tool `NOT_FOUND`; not `done`: `NOT_FOUND` + `The file is not converted
    (<state>).`), ≤ 200,000 characters in `skill_tools.split` parts, `part` up to
    `MAX_PARTS = skill_tools.most_parts(MAX_CHARS)` (34: every part `split` can make,
    also `read_drive_file`'s, review M5 RA5-3), the header's names through `shown` so
    head and part fit `MAX_TOOL_CHARS` (RA5-4); notes the space, the page and the
    attachment as soon as `for_ai` found it, before its state or number of parts is
    told (a `restricted` space ends the run `policy_blocked`, RA5-1;
    `test_agent_file_tools_fixes5.py`, `test_review_m5_task5.py`). `Reads.attachments` is journaled `read.attachments`
    (`step_records.tool_content(..., drive=Files)`, `drive_seen`/`drive_new` carry the
    three sets), replayed (`journal.replay`), carried by `search_past_runs`
    (`RunReads.attachments`), and `ReadRepository.now` blocks a run once one is gone or
    locked for AI (`FileReadingRepository.open_count`; its page through `pages`).
    `mcp_tools/exposed.READ_TOOLS` holds it (the rules of `read_page`). Tests
    `test_file_search.py`, `test_agent_file_tools.py`,
    `test_private_path_attachment_agents.py`, `test_private_path_mcp_files.py`. The
    search UI asks `types=page,message,ticket` and drops file hits until Task 6.
  - The loop `ConversionLoop(RoundLoop)` (roles `worker` and `all`, `AT_ONCE` 1 and
    `conversion/bounded.SLOTS` 1: one child beside the worker, review M5 RA3-4; the
    lease `lease_for(settings)` = max(`LEASE` 5 min, `WALL_FACTOR` × CPU seconds +
    `LEASE_MARGIN` 60 s), so an outcome is written before another worker may take
    the row, RA3-3; `POLL_SECONDS` 15, woken by the outbox's NOTIFY through
    `Worker._woken` → `wake`, which `RoundLoop` waits on beside `stop`; paused in
    maintenance and asked again before each write): `to_convert` in a short
    transaction (only at the claimed lease and version), a file beyond
    `HERD_CONVERT_MAX_BYTES` failed by its size before it is read, else spooled from
    `Storage.open` into `core/spool` (`HERD_DATA_DIR/tmp`: the chart gives a worker
    without the files claim an emptyDir at `/data` of 2 × `convert.maxBytes` + 32 MiB,
    RA3-2; counted, beyond the limit `too_large`) and
    `convert_bounded` with no transaction or pooled connection; the outcome in one
    transaction through `conversion_outcome.held` (the row locked, its lease and
    version still the claim's and the lease not run out by the loop's clock, else
    nothing is written): `done` (blank text `conversion.empty`), `failed(row, code,
    *, now)` (`conversion.too_large|too_costly|empty|unavailable|error`), `again`
    (the storage failed: due after 1 min doubling to 1 h, the fifth `unavailable`;
    any other exception of a conversion or its write, logged `conversion.unexpected`
    with its class, the same way, the fifth `conversion.error`, RA3-1: no row is
    taken for ever, a failing one moves behind the others), `released`
    (`Busy`: due in a minute, nothing counted, version kept); each but `released`
    raises `version` and lets the lease go. Counted after the commit:
    `herd_conversions_total{outcome}` (`done`, `too_large`, `too_costly`, `empty`,
    `unavailable`, `error`, `retried`, all made at import). Woken tests
    `test_conversion_wake.py` (RA3-8). Races proved on `real_db`
    (`test_conversion_races.py`): a deletion meanwhile, „Neu umwandeln“ after a lease
    taken over, two loops, an expired lease.
  - Backfill: `DueCleanup.backfill_conversions` (part `conversion_backfill`, at most
    every `BACKFILL_EVERY_SECONDS` 600 one batch of `BACKFILL_BATCH` 200 by
    attachment id after the last one it queued, `INSERT … SELECT … FOR KEY SHARE OF
    attachment … ON CONFLICT DO NOTHING`: a deletion meanwhile is waited for and
    passed over, RA3-5), whatever the other parts did; once a pass finds fewer than a
    batch the walk ended (RA3-6) and the next pass begins a new one from the start,
    asked only every `BACKFILL_REWALK_SECONDS` (3,600); the first round after
    maintenance forgets cursor, flag and last pass (`DueCleanup.after_maintenance`), so
    a 1.1.0 API's uploads during the rollout and a restored archive's files get rows
    (module review MA5-1). Alert text and `AT_ONCE` agree
    (`test_conversion_metrics`, MA5-2).
  - Gauges (`conversion_gauges()`, lazily registered, livemax, in
    `scripts/check_alert_metrics.py`): `herd_conversion_backlog`,
    `herd_conversion_lag_seconds` (the oldest due row a claim could take; 0 in
    maintenance, `conversion_lag_held`), read by `DueLoop.update_metrics` in a step
    of their own (`conversion.metrics_failed`). Alert `HerdConversionLagging` (lag >
    15 min for 15 min, promtool cases in `tests/rules-test.yaml`). The system page
    lists both settings under `storage`, read by the worker. The chart's worker:
    request 320Mi, limit 512Mi; its memory limit must hold the worker and one child
    at `HERD_CONVERT_MAX_BYTES` (measured 151 MiB at 5 MiB, 701 MiB at 25 MiB;
    `docs/CONFIGURATION.md`, `chart-rules-scaling.sh`; `tests/test_doc_pointers.py`
    refuses the old name in code, values and the deploy READMEs, MA5-3).
    `docs/WIKI.md` „Anhänge als
    Markdown“.
  - Tests `tests/factories_conversion.py` (`uploaded`, `conversion_of`, `team_page`),
    `test_attachment_conversion{,_schema}.py`, `test_conversion_{loop,races,backfill,
    metrics,settings_deploy}.py`, `test_private_path_attachment_conversion.py` (a
    file's name and text in no log, outbox payload, metric label or audit but the
    upload's own). Loop tests on savepoints patch `conversion.AT_ONCE` to 1 (one
    connection takes one conversion at a time).
  - The UI (plan M5 rest Task 6, decisions 8–10; no route, no migration;
    `frontend/src/features/wiki/attachments/{conversion.ts,ConversionState,
    MarkdownPreviewDialog,AsPageDialog,errors.test.ts}`): each attachment row says its
    state in words beside an icon (`conversion.stateLabel`, a failure by
    `failureKey`: `errors.conversion.<word>`, an unknown word `other`); the list asks
    again while a row is `queued` (`conversion.pollingInterval`: `pollDelay`, `POLL_MS`
    3 s doubling per answer to `LONGEST_POLL_MS` 60 s, nothing after a failed request
    until an answer; no live event on a conversion's end; review RA6-5). „Vorschau“
    (done only) mounts its body, and so `useAttachmentMarkdown` (`gcTime` 0), only
    while open (nothing kept once closed, RA6-4) and shows it through
    `MarkdownContent` with `localImagesOnly` (an image whose address is not of this
    site is its alt text, `[Bild von außen]` without one, never loaded; never
    rehype-raw; no wiki-link lookup, so `[[…]]`, mentions and ticket keys stay text)
    and `headingIds={false}` (no ids that repeat the page's, RA6-9). „Neu umwandeln“
    (failed, the page's edit right) posts the conversion's `version`; any answer
    re-reads the list, a refusal worded by its own code (`RetryError`, never
    `WikiError`'s page conflict, RA6-3). „Als Seite anlegen“ (done, offered for the
    wiki's own space, `useWiki().space`, first, then the listed spaces, where she
    makes pages: `features/shared/pageRights.makesPages`, which `drive/abilities`
    re-exports; RA6-7): space, parent (`PageParentSelect`, the page in its own space;
    the parent sent is the one shown, submit waits for the tree, a failed tree is said
    and the top level sent, RA6-2), title (`titleFrom`, the last extension dropped),
    whether the page will be locked, then a link to the page made; the mutation is
    the dialog's (`useAttachmentAsPage(attachment, onMade)`), which cannot close
    while it runs (RA6-6). Dialogs return the focus through
    `features/shared/dialogFocus.useDialogFocus`. Every `attachment.*`/`conversion.*`
    literal of `backend/app` is worded or on `NOT_ANSWERS` (`errors.test.ts`). Search:
    the palette shows `file` hits (`SearchHitRow`: filename, „an „<page>““, space,
    snippet), offers „Nur Dateien“ (`types=file`), and opens a hit's page through
    `/go/page/$pageId?file=true` (`router/search.pageTargetSearch`: no discussion
    opened). Tests `conversion.test.ts`, `Conversion.test.tsx`,
    `MarkdownPreview.test.tsx`, `MarkdownPreview.review.test.tsx`, `AsPage.test.tsx`,
    `AsPage.choice.test.tsx`, `CommandPalette.test.tsx`, `CommandPalette.files.test.tsx`,
    the review's `review-ra6.test.tsx`.
- The semantic index (plan M5 rest Task 11, decisions 14–17, review RA11-1..16; Jan's
  model choice of 19.12.2026, no reranker; migration `d7f9b1c3e5a8` on `c4e6a8b0d2f5`;
  settings `HERD_MODEL_DIR` (API and worker; empty: only a model installed from the administration) and `HERD_INDEX_BATCH` (8,
  1–256, worker), `core/config_search.py`; `modules/search/{chunks,model,embedder,
  vector_type,chunk_models,generation_repository,source_repository,index_repository,
  indexer,index_metrics,gauges,index_schemas,index_service,index_router}.py`,
  `worker/indexing.py`, `stack/fetch_model.py`, `core/vector_extension.py`; docs
  `AI.md#the-semantic-index`):
  - pgvector lives in its own schema `herd_vector` (`vector_extension.STATEMENTS`:
    the schema, `CREATE EXTENSION vector SCHEMA herd_vector`, USAGE to PUBLIC), never in
    `public` (the swap drops `public`); every use is schema-qualified
    (`herd_vector.vector(768)`, `herd_vector.vector_cosine_ops`). `python -m app.stack
    db-owner` creates or moves it as the superuser; the migration only requires it
    (`vector_extension.require`: `migrate.vector_missing` with the statements,
    `migrate.vector_schema` when elsewhere; skipped offline); `restore_checks` refuses a
    target without it (`restore.vector_missing`); `dump_toc` takes and leaves out SCHEMA
    `herd_vector`, EXTENSION `vector` and its COMMENT, and admits the index's functions
    and triggers by name and, for functions with arguments, `dump_toc.ARGUMENTS`
    (compared with `oidvectortypes(proargtypes)`): a new trigger function goes there. No
    `pgvector` Python package: the column type is `vector_type.Vector` (text I/O).
    Scratch databases get the extension from `tests/support/vector_ext.py`
    (`create_database` from `HERD_TEST_DATABASE_TEMPLATE` when set; `ensure` as a
    superuser), e2e's `global-setup.mjs`, collab's `integration-backend.mjs` and
    `restore-rehearsal.sh` (`with_vector`).
  - The model is fixed (`model.py`): `Snowflake/snowflake-arctic-embed-m-v2.0` at
    `REVISION` `95c27414…`, `DIMENSION` 768, CLS pooling, normalised, queries prefixed
    `query: `, ≤ 1,024 tokens, its weights the publisher's 8-bit file `onnx/model_int8.onnx` (Jan, 25
    Dec 2026); `NAME` is repository@revision/int8, as the vectors of two forms of the
    weights differ. `EARLIER` names what former releases built (1.2.0: full weights, file
    `FORMER`): `indexer.replace` begins a new generation by itself, the search goes by words
    until it is ready, the lag gauge counts an earlier ready generation unless it is being
    replaced. Another form or revision: a new `NAME`, the old one into `EARLIER`. It runs
    through ONNX Runtime
    (`embedder.OnnxEmbedder`, `onnx/model_int8.onnx`, tokenizers), the backend's optional
    extra `embedding` (onnxruntime, tokenizers, numpy), imported lazily; the image
    carries it, with tokenizers' licence text at `/app/licenses/tokenizers-Apache-2.0.txt`
    (`backend/licenses/`). `embedder.problem(dir)` judges the directory by manifest
    (`herd-model.json`) and files only (`search.model_missing|model_unknown|
    model_incomplete`); `loaded(settings)` loads once per process under a lock, logs
    `search.runtime_missing`/`model_unreadable`, answers None and tries again after
    `RETRY_SECONDS` (300). Cores: `threads(role, cores)`, half of the process's cores for
    indexing (cgroup limit counted), up to 4 for a query; no CPU memory arena; one
    text at a time, however many `embed` is given (less memory, faster, and with 8 bits a
    batch would move each text's vector: never batch it). Memory (workflow `models.yml`,
    `scripts/embedding_eval/variants.py` at commit `de7d88e` for the forms, `query_times.py`): 997 MiB peak
    while indexing, 770 MiB the model alone; worker limit 2 GiB, API 2 GiB;
    the chart refuses `embedding.existingClaim` with a worker limit below 1.5Gi
    (`herd.bytes`).
  - Installed from the administration (`modules/search/model_install.py`, Jan 25 Dec 2026):
    `POST|DELETE /api/ai/embedding-index/model`, `POST …/model/cancel` (`ai.manage`; audited
    `embedding_model.*`), only in role `all` without `HERD_MODEL_DIR`: into
    `HERD_DATA_DIR/embedding-model` (`embedder.directory`), in a thread of the process, by
    `fetch_model.download` with every check of the command, through `HERD_AI_EGRESS_PROXY`.
    Never fetched without the press; a cancel that comes too late changes nothing, `DELETE` is 409 while one runs. `obstacle` refuses first (`embedding_model.disk_low`,
    `.memory_low`, …); a cancel, a failure and a killed process (`tidy` at the start) leave
    nothing with a manifest. Such a model is loaded only while `embedder.LOAD_MEMORY` is
    free (`core/memory.available`, host and cgroup; `embedder.why_not` words it), looked at
    again after `RETRY_SECONDS`. `load_mark.py`: a mark beside it over the load and one
    longest text (`TRIAL`); found at a later start (the process was killed), the model is not
    loaded (`search.load_interrupted`) until `POST …/model/load` (`try_again`); an orderly
    stop leaves none. `install.loading`: not decided yet, the page polls. No new setting or
    volume in any stack. Frontend
    `features/ai/index/ModelCard.tsx`; tests `test_model_install.py`.
  - `python -m app.stack fetch-embedding-model [--into /models] [--optional]
    [--print-hashes]` fetches the revision's files from huggingface.co, each checked
    against the commit tree's LFS SHA-256 or git blob id and `fetch_model.PINNED`, into a
    `.part` of this process (`hub_files._part`, gone after any failure, the manifest's
    too, RC11-7), then renamed, the manifest last and by rename; failures are
    one line, exit 1, with `--optional` exit 0 (the chart's init container: the worker
    starts, the index waits). Compose service `fetch-embedding-model` (profile
    `embedding`, volume `models`, read-only elsewhere), chart `embedding.existingClaim`
    (mounted at `/models`) and `embedding.fetch` (the worker's init container, only the
    worker's proxy variables). Tests use `tests/support/fake_embedder.FakeEmbedder` (no
    network); `test_embedder_runtime.py` runs the installed ONNX Runtime on a tiny file,
    `test_embedder_model.py` the real model only with `HERD_TEST_EMBEDDING_MODEL_DIR`.
  - Tables: `embedding_index` (per org a generation, `model`, `state`
    building|ready|retired, at most one building and one ready per org (partial unique
    index), `jobs_total`/`jobs_done`), `search_chunk` (`index_id` cascade, `source_type`
    page|ticket|file, `source_id`, `source_version`, `ordinal`, `text` ≤ 2,000,
    `embedding`, `STORAGE PLAIN`: in the row, or the exact search takes 2 to 3 times as
    long, RC11-6; HNSW cosine index over every org and generation), `index_job` (unique
    per index and source, `queued_at`, `due_at`, `leased_until`, `attempts`, `version`;
    retention `Cleans`). `source_version` is the version of the **text**
    (`page.text_version`, `work_item.text_version`, raised by the database alone when
    title or text changes; a file's `attachment_conversion.version`), never the row's
    `version`: a status, lock or publishing makes no chunk stale. A new indexed column
    goes into those triggers. `chunks.split` (2,000 characters, 200 overlap, the measured
    cut of `scripts/embedding_eval/dataset.split`) over `chunks.source_text` (`#
    title\n\nbody`; a file its body alone, never its name).
  - Jobs come from database triggers (`herd_index_*` functions; content changes emit no
    outbox event), in the changing transaction, only for an org with a generation. Text
    is quiet: due when it rested a minute, at most 10 after `queued_at` (past those a
    change leaves `due_at`); `due_at <= queued_at` is urgent (`IndexJob.urgent()`; every
    seeded job); a lock, trash, a
    move, a conversion, a space's `ai_policy`/`allowed_locations` (all its sources, ~1.4 s
    for 50,000 pages) are due at once. A page's lock or trash deletes its chunks and its
    files' at once (`herd_index_forget`). Eligible as AI may read with data location
    `local` (`SourceRepository`: page not trashed and `ai_readable`, drafts included,
    sight is the query's; ticket in `ai_space_ids`; file converted, `ai_readable`, its
    page live).
  - One lock order; keep it on every new path (`tests/test_index_races.py`). A writer:
    its source row → the org's generations `FOR KEY SHARE` in order (`herd_index_open`, a
    statement of its own; without one the advisory lock `herd.index.first:<org>` shared,
    looked at again) → chunks → jobs by source id. The loop's write: its generation `FOR
    NO KEY UPDATE` → the source (page → attachment → conversion) `FOR SHARE SKIP LOCKED`
    and `eligible` read again → the job `SKIP LOCKED`; anything busy is `changed`, due
    again. Beginning and switching generations: all of the org's `FOR UPDATE` and nothing
    else, `start` after the same advisory lock, exclusive (`lock_to_start`, RC11-4); both
    give way after 500 ms, below `deadlock_timeout`, so a save is never a circle's victim
    (`index.settle_waits`; 409 `embedding_index.busy`, RC11-5). `SpaceRepository.
    get_for_update` is `FOR NO KEY UPDATE`.
  - `IndexLoop` (`RoundLoop`, a round ≤ `AT_ONCE` 16 jobs, claimed one at a time, `LEASE`
    10 min, only jobs of generations whose `model` is the loaded embedder's, the ready
    one's first): `indexer.sweep` (retired generations' chunks in batches of 500, model
    or not), the first generation (`indexer.first`), `settle` of every building one
    without an urgent or leased job (`generation_repository.OPEN`, given-up jobs not
    counted; texts at rest are worked in it once ready, RC11-1), then per job: read, chunks that stand at the text's
    version left (`unchanged`), embed one by one, `HERD_INDEX_BATCH` a batch, in
    `asyncio.to_thread` with the lease and the job's version looked at before each batch
    (an old text is embedded no further) and the lease renewed at half, write in one
    transaction. `IndexRepository.release(text_changed=)`: a changed text rests a minute,
    an urgent job too, `queued_at` kept; busy or made urgent meanwhile: 5 s (RC11-2).
    Every lease loop claims through `calendars/lease_repository.claim`, whose rows are
    picked once in a materialised CTE (`locked_batch`): never an `IN (subquery)` with
    LIMIT, which leases every due row where the table seems empty (RC11-3).
    An attempt counts with its claim (`worker/index_claims.claimed`, `IndexRepository.
    begun`, audit AU1-5: a source that takes the process down is given up too), given back
    by `release` and by an orderly stop (`give_back`); a leased job is never `given_up`,
    one whose worker died in its last attempt is claimed once more only to be given up.
    A failing model or write uses it up (`index.embedding_failed`, `index.write_failed`, codes
    only) and never ends the round (`IndexRepository.failed`, review MC5-1): in the ready
    generation tried after 1, 2 minutes, then hourly, dropped at `TRIES_IN_USE` 24 (log
    `index.source_dropped`, kind and id); in a building one kept as given up at
    `MAX_ATTEMPTS` 3 (`IndexJob.given_up`; never claimed again there). `settle` switches
    only a `BUILT` generation: none given up, or at most `max(1, 1 %)` of those given up
    and those with chunks (`GOT_IN`: never what AI may not read) and not all; those are
    due anew in it once ready. Else it stays `building` in the table
    and reads `failed` in the API (derived, `GenerationRepository.failures`,
    `jobs_failed`), the old one in use; never retried by itself: `start` replaces it, and
    a change of a given-up source tries it anew (`herd_index_enqueue` resets attempts at
    3, migration `f2b4d6a8c1e3`: a change of `MAX_ATTEMPTS` changes that function too).
    `indexer.start` begins a generation beside the ready one (409
    `embedding_index.building` while one is truly building; one building with another
    model, or failed, is retired first).
  - Routes `GET|POST /api/ai/embedding-index` (`ai.manage`, else 404 `ai.not_found`;
    guard `ai`; POST exempt from the write limit, an admin's switch; 409
    `embedding_index.model_missing` without the model here; audited
    `embedding_index.started` {generation, jobs}); `EmbeddingIndexOut` names model,
    presence, problem, `semantic` (a ready generation of the present model, MC5-3),
    generations with progress, never a chunk. No route
    drops an index. No `usage_record` (the local model has no connection). Metrics
    `herd_index_jobs_total{outcome}` (indexed, unchanged, removed, changed, lost, retried,
    failed), gauges `herd_index_backlog`, `herd_index_lag_seconds` (`index_gauges()`, the
    due loop, 0 in maintenance; the lag only of the ready generation of the served model,
    0 without `HERD_MODEL_DIR`), alert `HerdIndexLagging` (> 30 min for 15 min).
    Frontend `features/ai/index/` (`/admin/ai/index`, tab „Semantischer Index“: model and
    presence, generations with a progress bar polled while building, „Neu indexieren“
    after a question; `errors.test.ts` words every `embedding_index.*` and `search.*`
    code). Tests `test_search_chunks.py`, `test_indexing.py`, `test_index_rounds.py`,
    `test_index_policy.py`, `test_index_races.py` (`real_db`), `test_index_routes.py`,
    `test_index_metrics.py`, `test_index_settings_deploy.py`, `test_vector_extension.py`,
    `test_embedder*.py`, `test_fetch_model.py`, `test_private_path_embeddings.py`,
    `test_dump_toc.py`, `test_index_resting.py`, `test_lease_claim.py`, the reviews'
    `test_review_m5_task11*.py` and `test_recheck_m5_task11*.py`; fixtures
    `tests/factories_index.py` (`indexing`, `model_dir`).
- Search by words and by meaning (M5 rest Task 12, decisions 14–18; no migration, no
  setting, no alert; `modules/search/{near,near_metrics,kinds,hybrid,hybrid_repository,
  fusion,cursor,page_search}.py`; docs `AI.md` „Searching by words and by meaning“):
  - `near.prepare(units, org_id, q)` → `Near(index_id, vector)` or None (then exactly the
    full text search). Called **before** the transaction one searches in, with nothing
    open while the model works: the route (`SearchService`, `between`), an agent's step
    (`ToolSpec.ahead`, run by `step_host` before the tool's transaction; its result is
    `CallContext.ahead`, never journaled) and `/mcp` (`mcp_tools/service`). In a thread,
    `SLOTS` 2 a process (`core/slot_gate.py`; 8 more wait in order, one person holds at
    most `PER_PERSON` 3 places, `asker`: the route's person, a token's principal, a run's
    asking person, never None there, MC5-2; a request that goes away gives up a place not
    begun, RA12-9), `WAIT` 0.2 s, `PAGE_WAIT` 5 s for a combined list's further page, a
    load still going on included (RA12-1). The model loads in the background, begun by
    the API's start (`near.warm` in `web/public._lifespan`, where any org has a ready
    generation) or the first search. A failed lookup is outcome `failed`, in a savepoint,
    so the caller's transaction stays usable (RA12-8). A ticket key, a
    quoted phrase or `-word` stays full text (`exact_input`). Agents' queries are embedded
    in the worker, by the model it holds for the index (no further copy); the API holds
    one of its own, about 770 MiB (the chart refuses `embedding.existingClaim` with an
    API memory limit below 1.5Gi; 2Gi recommended, RA12-3).
  - Rights are never restated: `kinds.Kind.seen` is the statement each kind's full text
    search uses (ids and `text_version`), inside the one statement that ranks. Messages
    have words only; AI-locked content has no chunk and is found by words alone.
  - `HybridRepository.nearest`: visible chunks counted to `EXACT_MAX` + 1 (10,001); up to
    10,000 exact, rights first; at most `PER_SOURCE` 3 chunks of a source among the 200
    (MC5-4: exact by `row_number()` over distances in a materialised CTE, never sorting
    the vectors; by index 600 rows read, then `spread`); beyond, the HNSW index leads with the rights as `EXISTS
    … OFFSET 0`, `hnsw.ef_search` 1,000, the iterative scan from pgvector 0.8; fewer than
    200 left after `spread` (audit AU1-2): exact up to `EXACT_LIMIT` 50,000 visible chunks, beyond what the index gave
    (`hnsw_short`, RA12-7). `quotes` asks `seen` and the text's version again (RA12-6).
    The planner never takes the index by itself (it underestimates what
    is seen): `enable_sort` and `jit` are off for that one statement and restored after.
    The vector is bound once in an uncorrelated subquery. Never compare a chunk with the
    row's `version`.
  - `fusion.fused`: RRF (`1/(60 + rank)`), ranks over all kinds at once, ≤ 200 candidates
    a kind and list; below `hybrid.MIN_SIMILARITY` 0.24 (agents: `AGENT_SIMILARITY` 0.3;
    measured with 8 bits on 25.12.2026: 4.8 % of the answers lost and 19.1 % noise let through,
    11.4 % and 4.9 %; the workflow prints and judges both, RA12-4) a chunk is no hit. A combined
    cursor (`cursor.Shown`) names its generation and
    a 4-byte mark of every hit shown, ≤ 800: the next page is the best of what was not
    shown, never a place in the ranking (RA12-2). It never goes on as full text nor in
    another generation (409 `search.list_expired`; malformed 422); the palette keeps its
    hits and offers to search again. A list begun as full text goes on so.
  - Metrics `herd_search_total{outcome}`, `herd_search_nearest_total{path}`,
    `herd_search_embedding_seconds`; the query is in no log, metric or error.
  - Measuring: `scripts/measure_search.py` (+ `_report`, made-up vectors
    `search_stock.py`; own database whose name holds `measure`; targets fixed in the
    report), the real model's part `scripts/embedding_eval/query_times.py` in
    `models.yml`. Tests: `tests/factories_near.py` (`hybrid`, `model_loaded`;
    `both_modes` runs a search test module as full text and combined: a new search test
    joins one of those), `test_near.py`, `test_fusion.py`, `test_hybrid_search.py`,
    `test_hybrid_plans.py`, `test_agent_hybrid_search.py`, `test_measure_search_report.py`,
    `test_query_times.py`.
- Mail as pure functions (M11 Task 8, decisions 12, 13, 15; `modules/mail/mime/`, no
  network, no database): only `mime/` imports `email` (`scripts/check_licenses.py`
  excepted, with its reason), only `mail/wire/` will import `imaplib`/`smtplib`
  (`tests/test_mail_imports.py` scans `app` and `scripts`; `tests/test_mail_library.py`
  pins what we rely on in Python 3.13's `email`). `prepass.check(raw)` runs before any
  `email` call and reads the mail exactly as `email.feedparser` does (review
  R8-1..R8-3; `tests/test_mail_prepass.py` compares `prepass.measure` with the
  parser's tree on 5,000 generated mails of a fixed seed): fields per block and in
  all, a field's characters (10,000; To, Cc, Reply-To, From, References, In-Reply-To
  100,000), messages begun (400), nesting 12, and the parser's calls (`READ_CALLS`,
  `NEXT_CALLS`, `BLOCK_CALLS`, `MESSAGE_CALLS`: per line read one by one and per end
  it is held against, per block, per message; `ADDRESS_WORK` a character of an
  address field) at most `WORK_BASE` (3 million) or `WORK_PER_BYTE` (0.1) of the
  mail's size; lines alone are not capped (R8-6; `TooCostly`); a part's type and
  boundary are read under the parser's own policy `mime/raw.RAW`. The parser is
  `mime/parser.parse` (re-check RC8-3/RC8-4): `email`'s own `_parsegen` over
  `_Text`, a line source read by position, which holds a line against the ends only
  when it starts as one would (`_starts_of` reads the parser's matchers) and hands a
  body on in one string up to the next such line, so a body line costs no call and
  no object; `tests/test_mail_parser.py` compares its tree with `email`'s (also fed
  byte by byte) and the prepass's work bounds its calls on every hostile shape and
  random mail; the prepass passes such lines by searches in C (`prepass_lines.py`;
  its loop and the work it charges in `prepass_reader.py`): `_Text` reckons a piece's
  complete lines once when it is pushed (re-check RC2-8-1), and each set of open
  boundaries' pattern is compiled once per read, never cached across mails, and
  charged `COMPILE_WORK` per pattern character for the prepass and the parser
  together (`prepass_lines.pattern_chars`); a boundary beyond `MAX_BOUNDARY` (200
  characters) is `TooCostly` (RC2-8-2);
  address fields are cut at top-level commas by a linear scanner
  (`mime/address_chunks.py`, ≤ 500 chunks of ≤ 1,000 characters, each parsed
  alone, RC8-2); one that does not parse strictly gives its address only from the last
  single `<addr-spec>` at its end, itself strictly valid, the text before it the name
  (`mime/loose_address.py`, audit AU8-3); two angle addresses, a bracket that is no
  strict address and a group (`Chunks.grouped`) stay refused (`mail.header_invalid`);
  `headers.read_head(raw)` (subject, sender, date, Message-ID, content type,
  attachments; scans ≤ 256 KiB, its own RFC 2047 word finder, addresses parsed
  strictly before names are decoded) is cheap enough in-process for lists;
  `reading.read(raw, text_limit=, complete=)` → `ReadMail` never raises for the mail's
  sake (an iterative walk, ≤ 200 parts, 100 attachments, nesting 10; a refused or
  broken mail is its head only, `mail.unreadable`/`mail.too_costly`), every text
  through `text.clean` (controls out, header bidi marks out, a lone surrogate
  U+FFFD; a refused or unknown charset, utf-7 too, read with replacement characters
  and `mail.charset_unknown`; `iso-8859-1` and `us-ascii` as declared are read as
  windows-1252, as browsers do, its gaps U+FFFD, `us-ascii` first as UTF-8 where its
  bytes read so, audit AU8-4), every text part joined in the mail's order, one branch
  of each `multipart/alternative` (`mime/bodies.shown`, audit AU7-3), HTML through
  `html_text.to_text` under one `Budget` for all parts, the first 500
  addresses of a field and the last 20 references (more: `mail.header_limit`), ids
  of at most `headers.MAX_ID` (250) characters, an attached message measured and
  written as it was sent (`parts.pieces`, never serialised to measure), codes from
  `problems.CODES` (I1, I9: never a byte of the mail in a code or log). `writing.compose(Outgoing, sender=, message_id=, now=)` writes
  plain text only (UTF-8 quoted-printable, no Bcc, References the last 20; a line
  break or control in a header `mail.header_invalid`, a non-ASCII local part
  `mail.address_unsupported`, IDN domains by UTS-46 non-transitional through `idna`
  (one it refuses, or an ASCII `xn--` label it cannot decode,
  `mail.address_unsupported`; an address holding `=?` `mail.address_unsupported`,
  RC2-8-3; a text UTF-8 cannot write, a lone surrogate too, `mail.header_invalid`,
  RC2-8-4); a subject or name that holds `=?` goes out as encoded
  words of its own (`mime/header_words.py`, stored raw under `refold_source="none"`,
  RC8-7), so the wire decodes to exactly what was typed; a reply's id beyond 250 characters
  left out, no line beyond 998 octets; `InvalidOutgoing` is a
  `ValueError`: map it to 422 at the route); `reply_subject`, `reply_recipients`,
  `new_message_id`. `mime_bounded.read_bounded`/`attachment_bounded` run them in a
  child (`mime_child.py`, `python -E -s -m`, only `PATH` and `LC_ALL`, RLIMIT_CPU
  `HERD_MAIL_PARSE_CPU_SECONDS` (10), RLIMIT_AS 1 GiB; JSON through
  `mime/transport.py`); an attachment is written by the child into a new file
  (`O_EXCL`, 0600, ≤ `HERD_MAIL_MAX_BYTES`, 25 MiB, at most 30 MiB: 30 MiB of
  2-byte lines nested three deep, ASCII or not, fit the child's CPU limit by counted
  calls and its 1 GiB in a real run, `tests/test_mail_size.py`;
  RLIMIT_FSIZE), never through
  JSON; 2 children per process and event loop, 8 waiting ≤ 10 s, else 429
  `mail.busy`; any child failure 422 `mail.too_costly`. Settings in
  `core/config_mail.py` (in Compose and the chart since M11 Task 21, see „Drive and
  mail operation“).
  `tests/test_mail_hostile.py` holds every shape of `tests/support/mail_hostile.py`
  (2 MiB) within 5 million counted Python calls (`HERD_TEST_MAIL_WALL=1` also times
  them); samples in `tests/data/mail/*.eml` (made up, no real people).
- Mail wire (M11 Task 9a, decisions 11, 13, 14; no migration, no route):
  - `core/egress_tcp.py`: `resolve_checked(host, port, rules, network, seconds)` on the
    event loop (`egress.checked_addresses`; `EgressBlocked` reasons `host`/`port`/the
    address's, `TcpTimeout`, `TcpUnreachable`; every answer judged, the first
    `MAX_ADDRESSES` (4) kept), `dial(checked, seconds, *, until=, hold=)` in a thread
    to exactly the checked addresses (never resolving again; all connects before one
    end, each socket handed to `hold` before it connects, so a cut ends a connect, R9a-1),
    `tls(sock, host, network)` (names always checked; a loose context is a
    `ValueError`; the handshake is the caller's, `do_handshake()` after holding it,
    R9a-2), `network(resolver=)` (the system's resolver swapped for mail's own). Ports `MAIL_PORTS`
    (993, 143, 465, 587) unless `HERD_MAIL_ALLOWED_HOSTS` (`core/config_mail.py`, API
    and worker) lists the host by name or network; never `HERD_AI_EGRESS_PROXY`.
  - `modules/mail/wire/` is the only code that imports `imaplib`/`smtplib`:
    `bounded.CountingSocket` (a call reads `max_bytes` + `OVERHEAD` 64 KiB, beyond
    `mail.protocol`; notes a timeout or a cut as `mail.timeout`; TLS beneath it,
    `secure`, the handshake inside the cut's reach), `imap_session.BoundedIMAP4`
    (`_create_socket`, `read` refusing a literal over `literal_limit` before reading
    it, our `starttls`; `AUTHENTICATE PLAIN`, never `LOGIN`; a PREAUTH before STARTTLS
    is `mail.tls_required`), `smtp_session.BoundedSMTP` (`_get_socket`, our
    `starttls`, `AUTH PLAIN` built here); a refused sign-in by its type and code alone
    (R9a-5): IMAP `NO`/`[AUTHENTICATIONFAILED]` and SMTP 535 `NotAuthorized`, no PLAIN
    offered (the password not sent), IMAP `BAD` and SMTP 504 `mail.auth_unsupported`,
    IMAP `NO [UNAVAILABLE]` and SMTP 454 `mail.unreachable`. `connection.reach` (loop;
    names looked up in the pool, `pool.lookup`, R9a-4) and `connection.imap`/`smtp`
    (thread, signed in; `COMMAND_SECONDS` 15 per socket command), `pool.run(fn,
    deadline=)` (own 8 threads `herd-mail*`, never the default pool; `QUEUE` 8 more
    waiting, beyond `mail.busy`; a call whose deadline passed while it waited never
    starts, R9a-3; the call's `Line` carries its end, `until`; at the deadline the
    loop cuts every socket of the `Line` with `shutdown(SHUT_RDWR)`; what leaves is a
    fresh `MailFailed`, no library error as cause or context), `codes.py` (library errors to
    codes; the counting socket's failure wins). The overridden points are pinned in
    `tests/test_mail_library.py`.
  - `mail/provider.py`: `MailProvider` (`check` now; 9b/9c add the rest), `Access`
    (`secret` and, for Gmail, `google` `repr=False`; `address` the mailbox's own),
    `page_limit` (1–`MAX_PAGE` 50), `Endpoint(host, port, security)` (`tls`|`starttls`,
    always given, never from the port), `MailFailed(code, part=)` with `CODES` (any
    other word is `mail.protocol`; `mail.auth_unsupported` since review 9a), `NotAuthorized`, `Throttled(retry_after)`;
    `wire/imap_provider.ImapProvider(network=, call_seconds=, command_seconds=)`: one
    deadline, `call_seconds` (30), for its lookups and its thread's work together.
    `mail/gate.calling(mailbox_id, person_id)`: 8 per process and loop, 2 per mailbox
    and 2 per person (refused at once), 4 waiting ≤ 10 s, else 429 `mail.busy`.
    `mail/remote_ids` (`imap`, `imap_id`, `gmail`, `attachment`): fixed forms, else
    404 `InvalidRemoteId`.
  - Tests: `tests/support/{imap_stub,smtp_stub,mail_line_stub}.py` (TLS from the start
    or STARTTLS, every line logged, modes `silent`, `flood`, `endless_line`,
    `literal`, `no_starttls`, `preauth`, `marker`, `no_plain`, `auth_bad`,
    `auth_unavailable`, `auth_504`, `auth_454`), fixtures `mail_stubs`,
    `mail_egress`, `mail_access` in `tests/factories_mail.py`; deadlines injected in
    tenths of a second, tests assert `pool.running() == 0` (`pool.idle()` for lookups
    too) and the stub's ended connection, never the clock.
- Reading the inbox over IMAP (M11 Task 9b, decisions 11, 13; no migration, no route,
  no setting): `MailProvider.list_inbox(access, before, limit)`, `search(access, text,
  before, limit)` (`Listing(items: [Listed], next)`, newest first, ≤ 50), `fetch_text(
  access, remote_id, max_bytes)` (`Fetched(raw, complete, size)`), `fetch_to(access,
  remote_id, file, max_bytes)` (spooled in slices through `BoundedIMAP4.spooling`, never
  whole in memory; beyond the cap `mail.too_large` before the body is asked for),
  `news(access, since, floor)` (`News(items, cursor, reset)`, ≤ 50, oldest first
  within a call; a reset gives the newest pages first). A `Cursor` is the provider's
  own form (IMAP `<uidvalidity>-<uid>`, `remote_ids.imap_cursor`; news also
  `<validity>-<next>-<below>` while a reset walks down, `imap_news_cursor`,
  `NewsCursor`, 2 ≤ below ≤ next; 422 `mail.cursor_invalid`); the search text
  `remote_ids.search_text` (1–200 characters, no control character, 422
  `mail.search_invalid`); both, every id, a page's `limit`
  (`imap_listing.page_limit`) and `max_bytes` ≥ 1 are read before anything is dialled
  (review R9b-8). `Listed.date` is `datetime | None` (INTERNALDATE in UTC; outside
  1970–2399 or not convertible None, R9b-3). New codes `mail.not_found` (`Missing`),
  `mail.too_large`, `mail.search_too_broad`, `mail.cursor_stale` (a list cursor of
  another UIDVALIDITY).
  - Only `EXAMINE` and `UID SEARCH`/`UID FETCH` with `BODY.PEEK` (`tests/test_mail_imap.py
    ::test_nothing_changes_the_mailbox`). Lists: UID windows downward from `UIDNEXT`
    (`imap_listing`: 200 doubled, ≤ 8 a request; `UID SEARCH UID a:b`, never `SEARCH
    ALL` or a `FETCH` without bounds), then one `UID FETCH` of the page for UID, FLAGS,
    RFC822.SIZE, INTERNALDATE and `BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE
    MESSAGE-ID CONTENT-TYPE)]<0.16384>`, read by `headers.read_head` (no `ENVELOPE`,
    no `BODYSTRUCTURE`). Search: `UID SEARCH [CHARSET UTF-8] [UID 1:n] SINCE <a year
    ago by the provider's Clock> TEXT {n}` with the text as a literal. News
    (`imap_news`): windows upward from the cursor; without one or after a UIDVALIDITY
    change (`reset`) `UID SEARCH UID <low>:<high> SINCE <floor's day before>` over
    windows downward from the reset's first `UIDNEXT − 1` (`reset_widths`: 200
    doubled to `RESET_WIDTH` 51,200, ≤ `RESET_WINDOWS` 12 a call, each answer bounded
    by its window, `NEWS_BYTES` the call's sum; never a bound by the mailbox), the
    highest `NEWS_LIMIT` found kept and filtered by their own INTERNALDATE (unknown:
    taken); no halving (R9b-2/5/6). What a call leaves goes on from the three-part
    cursor; once UID 1 is reached the cursor is the plain `<validity>-<next>` of the
    reset's first `UIDNEXT`, so a mail arriving meanwhile comes once, after it. Task
    15b calls `news` again at once while the cursor has three parts, and keeps the
    reset's floor until it ends.
  - Each command's answer has its own bound (`BoundedIMAP4.bounded(max_bytes,
    literal=, code=)` over `CountingSocket.phase`; the connection itself only
    `SETUP_BYTES`): a page of heads `LISTING_BYTES` (1 MiB, each head ≤ 16 KiB), a
    window 11 bytes per UID, a search `SEARCH_BYTES` (1,000,000, just below `imaplib`'s
    line cap; beyond `mail.search_too_broad`). A literal is judged against
    `CountingSocket.unread()` (the bound less what the buffered reader handed on,
    `consumed`, review R9b-1), so a mail of exactly the budget reads whole;
    `fetch_text` is `complete` when fewer bytes than asked came or RFC822.SIZE says
    no more (R9b-4). An entry carrying only FLAGS (a flag change meanwhile) is ignored
    (`imap_fetch._flags_only`).
  - The answer's words are read only by `wire/imap_lines.py` (pure, fixed bounds,
    else `mail.protocol`): `fetch_prefix`/`entries` (a FETCH line around its literal),
    `imap_folders.special_use` (`wire/imap_folders.py`, on `imap_lines`' reader: the
    `\Sent` folder for Task 9c; a line it cannot read is skipped,
    beyond 500 lines or 1,000 characters the answer is refused), `number`,
    `search_uids`,
    `imap_date`.
  - Tests: the stub's inbox `tests/support/imap_stub_box.py` (`Box.put`, `counted` for a
    million made-up mails, `validity`, `uidnext`; `ImapState.fetch_reply`, `auth_reply`,
    modes `head_oversize`, `search_huge`, `fetch_no`, bytes sent counted,
    `commands()`); the provider contract `tests/mail_provider_contract.py` (`CONTRACTS`,
    `ContractInbox`; Task 10 runs it for Gmail), `test_mail_imap.py`,
    `test_mail_imap_news.py`, `test_mail_imap_lines.py`.
- Sending over SMTP and the sent copy (M11 Task 9c, decision 15, I7, I9; no
  migration, no route, no setting): `MailProvider.send(access, raw, recipients, *,
  thread)` and `file_sent(access, raw) -> bool`; `Access.address` is the mailbox's
  own address, the one sender. New codes `mail.recipient_refused`,
  `mail.send_refused`, `mail.sent_copy_failed`; `SendRefused` (surely nothing went
  out) and `SendUnknown` (it may have) are `MailFailed`s.
  - `wire/smtp_send.py`: `envelope` checks before anything is dialled (`ValueError`),
    by `mail/outgoing.py` (shared with Gmail, Task 10): the sender and 1 to
    `MAX_RECIPIENTS` (50) recipients plain ASCII addresses (`ADDRESS`, never `=?`,
    none twice by casefold, `recipients_of`), the mail 7-bit text of at most
    `MAX_SEND_BYTES` (4 MiB) without NUL (`checked_raw`, `crlf`). `transmit` speaks `MAIL`,
    `RCPT` per recipient (250/251 taken) and `DATA` (354) step by step, never
    `sendmail`; any refusal before the server confirmed the end of the text is noted
    in `Progress` (never raised: `RSET`, then the usual `QUIT`), one refused recipient
    `mail.recipient_refused`, any other `mail.send_refused`. The text goes with CRLF
    line ends and leading dots doubled (`text_of`). `outcome(progress, failure)`:
    accepted is sent whatever the goodbye; a refusal `SendRefused`; a failure after
    the text began to go out (`Progress.text`, set before the first byte)
    `SendUnknown` with the failure's code (`mail.timeout`, `mail.unreachable`,
    `mail.protocol`); before that `SendRefused` with it (a refused sign-in
    `mail.auth_failed`). After the text only a well-formed 4xx/5xx reply is a refusal;
    no reply, 1xx, 3xx or 6xx is `SendUnknown(mail.protocol)` (review R9c-2). The wire
    busy before anything is dialled is `SendRefused(mail.busy)` (R9c-3); `send` raises
    only `SendRefused` or `SendUnknown`. `SendRefused` also carries passing causes
    (`mail.timeout`, `mail.unreachable`, `mail.throttled`, `mail.busy`); Task 13 makes
    each a `failed` draft, sent again only by hand. A send reads at most `SEND_BYTES`.
    Nothing is sent again on its own (Task 13 keeps `sending`).
  - `wire/imap_append.py`: only a server offering `SPECIAL-USE` after the sign-in is
    asked (the capabilities read again after AUTHENTICATE: by `imaplib` from 3.13.18,
    by `imap_session._capabilities_after_sign_in` before, review R9c-1; `LIST
    (SPECIAL-USE) "" "*"` with `LIST-EXTENDED`, else `LIST "" "*"`, within
    `FOLDER_BYTES`), the folder by `imap_folders.special_use` alone (a name says
    nothing; none: `False`); `APPEND {n}` with the name as a literal of the bytes the
    server listed, ` (\Seen) {m}` and the mail with CRLF line ends as the second
    literal (a bound method `_Literals.next`, as `imaplib` wants a literator); NO or
    BAD `mail.sent_copy_failed`. Nothing is selected, stored or expunged.
  - `tests/test_mail_library.py` pins `putcmd`/`docmd` and `imaplib`'s literator
    (`test_what_sending_and_the_sent_copy_rely_on`). Stubs: `smtp_stub.SmtpState`
    (`refuse`, `replies` per verb, `messages`; modes `silent_after_data`,
    `drop_after_data`, `drop_in_data`, `silent_quit`), `imap_stub` (`folders`,
    `appended`; modes `no_special_use`, `no_list_extended`, `append_no`); tests
    `test_mail_smtp.py`.
- MCP (M8): `app/mcp/` is the only code that imports the MCP SDK (`mcp`, `mcp_types`;
  `tests/test_mcp_imports.py`): the endpoint (`endpoint.py`: Origin, token, POST only;
  `server.py`: one stateless SDK server per request, JSON answers), the client
  (`client.py`) and the shipped catalogue files (`catalog/*.yaml`). Modules: `tokens`
  (hash, resolve to an actor per call, reach in SQL, `mcp.use`), `mcp_tools` (what
  `/mcp` offers per token, one call, `mcp_call`), `connectors` (stored access; plaintext
  only in `credentials.headers_for`), `oauth` (clients, flow, renewal under a row
  lock), `mcp_servers` (servers, tools, fingerprints, `calls.py`), `mcp_catalog`.
  Egress allow-list for private hosts: `core/egress_allowance.py`. Stubs:
  `tests/support/mcp_stub.py`, `oauth_stub.py`. Frontend `features/{tokens,mcp}` and
  the agents' external tools.
- Runtime (`app/runtime/`): the only code that imports Pydantic AI (`loop.py` drives one
  step, `tools.py`, `models.py`, `context.py`; `untrusted.py` frames tool results);
  `tests/test_runtime_imports.py` enforces it.
- Proposals (`modules/proposals`): page proposals by agents, three-way merge on accept,
  visible with `page.edit` in the space. Skills (`modules/skills`): SKILL.md skills
  (org-wide or per space, versions, import/export as SKILL.md or ZIP), assignment to
  agents, skill proposals (`sight.py` is the one visibility rule for routes and
  activity). Frontend `features/{ai,agents,runs,approvals,proposals,skills}`.
- Skill library (final package Task 5, decisions 11, 13; S5): `backend/app/skill_library/`
  holds 40 SKILL.md skills (`skills/<name>/SKILL.md`, ≤ 40, ≤ 6 per category of
  `check_skill_library.CATEGORIES`) adapted from knowledge-work-plugins (Anthropic,
  Apache-2.0) at the commit `manifest.yaml` pins (`source`; per skill `name` = folder =
  head name, `category`, `path` in the source, `upstream_sha256`, `sha256`, `title` and
  `summary` in de and en, written by hand), with `LICENSE` (the plugin folders'
  `product-management/LICENSE` at that commit, without the root file's stray tail,
  review RW1-6) and `NOTICE` (every file with its source path, „modified“); the root `NOTICE` names source and
  commit. Never edit a SKILL.md by hand: `scripts/skill_library_adapt.py --from <clone>
  --commit <sha> [--check]` derives every file, the hashes, the library's NOTICE and LICENSE
  from a clone outside the repository (read as text only, `python -I`; its
  `.git/HEAD` must name the commit): head reduced to name, description, `license`,
  `metadata` (source, commit, path); the CONNECTORS.md note and `## Usage` dropped;
  `~~` placeholders as neutral words (`REPLACEMENTS`); a „How It Works“ box's
  STANDALONE and SUPERCHARGED parts dropped (`_BANNER`); the few sentences of `EDITS`
  reworded (each must occur once; also web search and things done „automatically“,
  review RW1-7); a closing origin comment naming `backend/app/skill_library/LICENSE`
  and `NOTICE` by their place, so it holds once adopted or exported (RW1-5). Its content is untrusted
  like any skill. `scripts/check_skill_library.py` (CI job `licenses`;
  `tests/test_skill_library_files.py`) refuses an unlisted, missing or changed file, a
  head beyond name/description/license/metadata, leftover `~~`, side-file links,
  command arguments, slash commands, „Claude“, local settings, a connected-tools banner
  or „Via web search“, a head `metadata` other than the manifest's source, commit and
  path (RW1-4), a LICENSE whose whitespace-collapsed text is not `LICENSE_SHA256`
  (RW1-2), a file without its origin comment, a NOTICE line missing and a source path outside the allowed plugin
  folders (never `partner-built/`). Ruff never formats `app/skill_library/skills`
  (`extend-exclude`: the hashes are the source's text). Every skill also has a German
  `SKILL.de.md` beside it (spec `2026-12-30-beispieldaten-und-deutsche-skills-design.md`),
  translated by hand, heading for heading, for a German company (law, examples):
  `scripts/skill_library_german.py --structure` compares the outlines, `--seal NAME` writes
  head and closing comment and notes `german.sha256` and `german.translated_from` (the
  English file's hash) in the manifest; a changed English text makes the check ask for its
  translation anew.
- Help and the system page (final package Task 8, A2; review
  `docs/superpowers/reviews/2026-12-17-konfiguration-und-hilfe.md`, its rows ticked):
  - `GET /api/admin/system` (`modules/system_info`, `audit.read`, else 404
    `system.not_found`; guard `system` in `tests/route_table.py`, a read, not counted):
    the version and the operator's settings in groups. `listing.py` names how each is
    shown (`Show.VALUE` the value, `SET_ONLY` only whether it is set (every secret,
    password, token, file-bound or URL-bound setting, S6), `ORIGIN` a URL's origin
    alone, `PLACE` for `HERD_BACKUP_DIR`: `present`/`absent` by
    `backups/place.backup_possible`); `SHOWN` and `EXEMPT` (with its reason) together
    cover every `Settings` field (`tests/test_system_info.py`). A new setting goes into
    one of them. Each row names its `reader` (`listing.READERS`: `worker`, `backup` (the
    offsite pair), `migrate`; else `api`); the answering process gives a value only for
    what it reads (`service._reads_here`: the API always, worker and migrate in role
    `all` only, the backup service never), else `shown` `elsewhere` with no value and no
    default (review RM-1, `tests/test_system_info_readers.py`); a URL whose port does
    not read shows as `set`, never a 500 (RM-6). `tests/test_review_module_system.py`
    holds every stack to it: what the page shows as an API value, the API service gets.
  - Frontend: `/admin` is an overview (`features/admin/AdminHome.tsx`, a card per page
    the person may open) and `/admin/system` (`features/admin/system/`, `audit.read`;
    `BackupPlan` in the backup page reads it). Help components in
    `features/shared/help/`: `FieldHelp`, `HelpSwitch`, `HelpCheck`, `HelpRadio` (a
    control with its sentence through `aria-describedby`), `HelpLink`/`docs.ts` (a
    document's place), `SwitchedOff` (Drive, mail or calendar sync off: who switches it
    on, a link with the right); `features/shared/zones/` (`ZoneOptions`: the browser's
    zone, common zones, all by region; profile and automations). A dialog closing gives the focus
    back by itself (the shared `DialogContent`, `dialogFocus.useFocusBack`; a dialog that
    places it on its own calls `preventDefault` in its `onCloseAutoFocus`) through
    `features/shared/focus.returnFocus` (its opener, else, once the opener
    is gone with what it deleted, the page's heading `pageStart`, never scrolling;
    whole-app review G4-2, re-check RC-G2).
    `features/admin/help.test.tsx` opens every `/admin` route and fails for a form
    control without a description (`NO_HELP_NEEDED` lists the exempt with a reason).
  - Locales `help.json`, `system.json`, `audit.json` (action names and areas). The
    audit filter groups actions by area (`features/admin/audit/actions.ts`,
    `AUDIT_ACTIONS`); `tests/test_audit_action_names.py` scans the backend's
    `record`/`record_system` calls and fails when the written actions and that list
    differ. One word for a Google app's secret: „Client-Secret“. Automations are
    „automatische Aufgaben“/“automatic tasks” everywhere in the interface, the heartbeat kind
    „Regelmäßige Kontrolle“/“Regular check” (technical names stay). Also: Tags (never
    „Schlagwörter“), Demo-Daten, roles Autoren/Moderatoren.
  - Asking first: removing a space member, giving „Verwalter“ and lowering one's own
    role (`spaces/memberQuestions.ts`), locking a page for AI. Every space shows its
    AI policy, agent write policy and review interval to its members (`SpaceRules`).
    A connection's prices are set in its form (`ai/connections/form.ts`, `prices`).
- Skill library API and UI (final package Task 6; no migration, no setting;
  `modules/skills/{library,library_adoption,library_schemas,library_router}.py`):
  `library.library()` reads the manifest and every SKILL.md once per process
  (`functools.cache`; `Library.entries()` by name, `get`; `Entry` with its `Source`).
  `library_adoption.LibraryService` answers each entry's state for the scope asked
  (`space_id` or org-wide): `available`, `adopted` (a skill of that name whose
  description and content equal the library's), `differs` (any other of that name)
  or `archived`. Routes (`COUNTED`, guard `skill` in `route_table.py`; without
  `ai.use` 404 `skill.not_found` like the skill routes, judged by the router's
  dependency `skills/gates.SKILL_GATE` before path, query and body, as on the skill,
  transfer and proposal routers (proposals by id `PROPOSAL_GATE`,
  `skill_proposal.not_found`; review RM-11, `tests/test_skill_gate_first.py`); rights
  `base.require_manage`):
  `GET /api/skill-library` (`space_id`, `category`, paged by name), `GET …/{name}`
  (content, source repository, commit, path, licence; `language` `en`|`de`, English unless
  named, on every route; `adopted` holds in either language, `skill_language` names it; unknown 404
  `skill_library.not_found`), `POST …/adopt` (`names` 1–40, `space_id`): each an
  ordinary skill through `SkillService` in a savepoint of its own, never over an
  existing one (`skipped` with `exists`, `archived` or `unknown`), not assigned to any
  agent, audited once `skill.library_adopted` (names, count skipped); `POST
  …/{name}/refresh` (`skill_id`, `version`) writes the library's text as a new version
  (409 `skill.version_conflict`, 422 `skill_library.name_mismatch`). Frontend
  `features/skills/library/` („Aus Bibliothek …“ beside the import in a space's skills
  and the admin page: grouped by category, a preview with source and
  licence, adopt several, refresh one that differs; the language is the interface's until
  another is chosen). Tests
  `test_skill_library.py`, `test_skill_library_sight.py`, `Library.test.tsx`,
  `library/errors.test.ts`, e2e in `proposals-skills.spec.mjs`. The demo's
  agents adopt theirs in the demo's language (`app/demo/idle_agents.py`).
- Collab (`collab/`, Node 22, ESM): Hocuspocus server, talks only to the API's
  `/internal/collab/*` (internal token plus, per connection, a grant `herd_cg_…` bound
  to one page and generation, `wiki/collab_grants.py`; the session cookie never leaves
  the API); `collab/schema.mjs` is the one editor schema shared with the frontend.
  Several instances (M9b Task 15, `wiki/collab_instances.py`,
  `collab_owner_repository.py`): each process announces itself every 5 s
  (`collab/instance.mjs`, `HERD_COLLAB_ADVERTISE_URL`, required; role all:
  `ws://127.0.0.1:<collab port>`; the chart: the pod IP) and counts as alive for 15 s
  (judged by the database's `clock_timestamp()`, never a node's clock);
  the relay binds each page to one live, non-draining instance (`collab_page_owner`,
  epoch rising with each new binding; least busy = fewest unexpired bindings) and dials
  it, with none 4502. Auth/load return the epoch; save and check name instance and
  epoch (409 `collab.not_owner` → 4409; the save locks the binding after the page).
  SIGTERM drains: draining, save, close 1012, release (`DELETE
  /internal/collab/instances/{id}`). There is no `HERD_COLLAB_URL` any more.
  Unsaved grants (`collab/unsaved.mjs`): `state.dirty` maps a grant to its login
  session; of connections that left one grant per session stays, and the API is asked
  in batches of 200 (`MAX_EDITORS`), before a save beyond that too.
- Operations (M9, `app/ops/`): `python -m app.ops backup create|verify|list|run|schedule`
  and `restore check|apply [--replace --confirm NAME [--allow-superuser]]`, `maintenance status|off`
  (dispatcher `ops/cli.py`, `run(argv, settings, clock)`);
  archive format 1 (`archive.py`, `manifest.py`), `pg_dump`/`pg_restore` only through
  `pgtools.py` (password in `PGPASSWORD` of a built environment; `pg_restore` reads
  the archive's dump as a stream, no scratch file), retention and restic (`retention.py`,
  `offsite.py`, `restic unlock` first, stale locks only, never `--remove-all`, its
  failure only logged; `forget --group-by host,tags`), advisory locks `herd.backup` and
  `herd.schema` (session locks: commit right after taking one, never hold a
  transaction open; a restore holds both and marks only runs started by the archive's
  `created_at`). A backup writes only into the backup directory (`.part` files, removed
  under the lock by the next run; a killed run counts as failed). State
  in `modules/backups` (`backup_run`, gauges read by the worker). Settings in
  `core/config_ops.py` (`HERD_BACKUP_*`). Deleted files keep a tombstone for 48 h
  (`core/storage_tombstones.py`). Every attachment's file is stored ahead of its row
  (audit AU3-3/AU3-6, `wiki/attachments.py`): its tombstone committed, `storage.put` with
  no transaction open, then the row in `add_stored`; the tombstone goes with a cleanup, so
  an upload that fails leaves its file to the cleanup; downloads commit before they open
  the file. Rehearsal `deploy/scripts/restore-rehearsal.sh` with
  `scripts/compare_databases.py` (on S3 with `HERD_STORAGE=s3` in its environment; it
  runs as a LOGIN-only owner role it makes, and also backs up a replaced installation
  and restores and replaces with that).
  Replacing a running installation (M9b, `replace.py`): safety archive (`pre_restore`),
  maintenance on, the archive's files into the configured storage, one `psql`
  transaction (`swap.py`: explicit `BEGIN`/`COMMIT`, COMMIT only after `pg_restore`
  ended well), migrate (in one transaction, `conn.begin()` before `upgrade_head`, so
  maintenance stays on if it fails; `restore apply` too, review R16-1),
  `finish_restore`, maintenance off. What the old state held is read after the drain
  (`replace_steps.old_files`: attachment and tombstone keys, buried again after the swap
  unless the archive has them), and `put_back` stores a file of the archive that went
  missing during the swap (audit AU3-1/AU3-4); one failed file never stops the others
  (`GIVE_UP_AFTER` 5 failures in a row do), what is still missing is said: log
  `backup.restore_files_missing` (count, ≤ `KEYS_LOGGED` keys), audit detail
  `files_missing`, a warning of the command. Archives are read in threads, never on the
  event loop (`verify_archive`, AU3-5). A dump runs only the entries
  of its table of contents that `ops/dump_toc.py` judges ours (a check still `NOT
  VALID` is its own `CHECK CONSTRAINT` entry and ours, R15a-1; `archive.dump_foreign`
  otherwise; checked in every check and before every restore, restored with
  `--use-list` from a memfd; SCHEMA public and its COMMENT, whatever their owner,
  EXTENSION plpgsql, and SCHEMA herd_vector with EXTENSION vector and its COMMENT are
  taken and left out: the swap makes `public` owned by `CURRENT_ROLE`, `vector` must be
  there before, `restore.vector_missing`), a replace needs pg_restore/psql 16.10+/17.6+ and runs
  under a random `--restrict-key` (`restore.tools_too_old`). After any failure or
  cancel the database says what it holds (`swap_outcome.py`): rolled back keeps the old
  state and audits `backup.restore_failed`; `restore.swap_broken`/`restore.swap_unknown`
  keep maintenance on (the old state may be gone). A dump runs as the restoring role,
  so a replace as a superuser is refused (`core/db_roles.superuser_problem`): the
  administration 409 `restore.superuser_refused`, the CLI the same code unless
  `--allow-superuser`. `backup.manage` is owner-only (`OWNER_ONLY_ACTIONS`;
  `modules/backups/guard.py` answers 404 `backup.not_found`).
- Backups in the administration (M9b Task 13, `modules/backups`: `router.py`,
  `service.py`, `archives.py`, `checking.py`, `jobs.py`, `replacing.py`, `live.py`):
  One request or replace starts at a time (transaction try-lock `herd.backup.admin`,
  else 409 `backup.busy`).
  "Jetzt sichern" is a `backup_run` row (`trigger=admin`, `running`) that the worker's
  `BackupJobLoop` takes up with `run_backup(..., run_id=)`; `REQUEST_GRACE` (10 min)
  spares a young request from upkeep and other backups (`spare_requests_since`), a
  restore spares none. Replacing from the UI runs in the API process that took the
  request (`ReplaceRunner`, `replace_running(via="admin", wait=False)`), at most once;
  never queue it (an archive would bring the request back). `backup.changed` goes as a
  direct `pg_notify` to each active owner (ops act as system, maybe without a worker),
  payload ids only. Archive names must match `archives.NAME`, regular files only;
  uploads stream to a `.part` (0600), are verified and refused on any problem, and are
  never touched by retention. The API and worker need `HERD_BACKUP_DIR` mounted (the
  chart only on a shareable claim: ReadWriteMany or `backup.persistence.existingClaim`,
  `chart-rules-admin.sh`); `HERD_BACKUP_UPLOAD_MAX_BYTES` (`backup.uploadMaxBytes`, API
  only). The backup plan the page shows (`HERD_BACKUP_SCHEDULE`, `HERD_BACKUP_KEEP_*`)
  goes to the API too (both Compose files, the Docker server stack's `app`, the chart's
  `herd.backupPlanEnv` from `backup.schedule`/`backup.keep*` in `herd.apiOwnEnv`; review
  RM-1); offsite is the backup service's alone and the plan says so. Whether a backup
  can be made is `backups/place.backup_possible(settings)` (the directory there and
  writable in this process; an empty `HERD_BACKUP_DIR` is `/backups`, review RM-3).
  Frontend `features/backup`; a 503 `maintenance.active` on any request shows
  `features/shared/MaintenancePage.tsx` (`onMaintenance` in `lib/api.ts`), which polls
  `GET /api/maintenance` and reloads `/` once a fresh answer says it ended.
- Backup copies in Google Drive (plan `2026-12-25-backup-nach-google-drive.md`; migration
  `c8d2f4a6b9e1` on `c6e8a0b2d4f1`, only widens; no setting, so the root
  `docker-compose.yml` needs no variable; docs `BACKUP.md` „Copies in Google Drive“,
  `GOOGLE.md`), beside the local archives and restic, never instead of them:
  - `ops/sealing.py` (`HERDBAK1`: AES-256-GCM in 1 MiB chunks, HKDF of the recovery key
    and a salt; any changed or missing byte `Damaged`): every copy is sealed before it
    leaves. The recovery key (`backup_drive.key_ref`, `enc:`) stays after a disconnect
    and is never replaced by itself; showing it is audited. Without the installation:
    `python -m app.ops backup decrypt FILE --out ARCHIVE` (key from stdin, no database).
  - `modules/backup_drive`: one row, one app and one connection per org; connector
    purpose `backup` (`Rule`: `backup.manage`, scope `drive.file`: the app sees only
    files it made, so a new server needs the same client id and secret). Routes
    `/api/backups/drive…` (404 `backup.not_found` before a body is read, `COUNTED`).
    `apps.py`: the app's secret is entered anew in place (`PATCH …/app`; the same row, as
    its id is in the redirect address), one nobody can read is the `problem`
    `backup_drive.app_secret_unreadable`. Lock order: connector → `backup_drive`.
    `client.BASE`/`UPLOAD_BASE`/`ORIGINS` are read
    at call time (tests patch them).
  - Worker loop `worker/backup_drive.py` (roles worker and all): one due row, no
    transaction while Google answers, every write fenced (`working.Work`, else `Lost`):
    a copy asked back first (`fetching.py`), else the newest good archive (`copying.py`:
    resumable, `pieces.PIECE` 8 MiB; marked a copy only once Google's SHA-256 is ours),
    then `clear`, only after a recorded success and only this installation's own
    (`source_id`, key). A restore into another installation gets a `source_id` of its own
    and copies nothing until an owner connects; a replace that takes the connection away
    tells the owners (`Running`, read before the swap) (`restored.py`, from
    `ops/restore_after.py`). Backoff 5 min to 6 h; owners told once (reason
    `backup_drive`) at a refused access or the fifth failure. Gauges in `gauges.py`,
    alert `HerdBackupDriveFailing`. A `next_at` beyond `models.LONGEST_WAIT` counts as due (a
    clock that ran ahead: a longer wait raises that constant), a copy dated beyond
    `copying.AHEAD` takes no place of the `keep`.
  - No key, token, file id, archive name or address in a log, audit, outbox or metric
    (`tests/test_private_path_backup_drive.py`). Tests `test_backup_drive_*.py`, fixture
    `bench` in `tests/factories_backup_drive.py`, stub `tests/support/google_upload_stub.py`
    (also a process for e2e, public port + 15, `HERD_E2E_BACKUP_DRIVE`,
    `tests/support/e2e_backup_drive.py`; `e2e/tests/backup-drive.spec.mjs`). Real Google
    is not proven yet.
  - Frontend `features/backup/drive/` (`DriveSection` on the backup page; `?status=` the
    consent's end; mutations with a secret `gcTime` 0; the key only in the dialog's state).
- Maintenance (M9b, `modules/maintenance`): one row per org (`maintenance`); each
  process holds the state in `cache.py` (`maintenance_cache()`, `in_maintenance()`;
  NOTIFY `herd_maintenance` and a 5 s poll; a failed read keeps the last state, and a
  starting process counts as in maintenance until its first read succeeds), started
  by the public app's lifespan and the worker. Never ask the database whether it is in
  maintenance on a request path (tables are locked during the swap). While active:
  `/api/*` and `/mcp` answer 503 `maintenance.active` with `Retry-After: 30` except
  `GET /api/maintenance` (`middleware.py`), the relay and the internal collab API
  close/refuse (4503; instance heartbeats and releases too), live streams end, the
  worker's dispatcher, run loop and due loop pause (a new loop takes
  `paused=in_maintenance`).
- Storage (M9b): `core/storage.py` is the one `Storage` protocol (`put` with size and
  SHA-256, checked: `StoredContentMismatch`; `stat`, `entries`); `get_storage()` picks
  `LocalStorage` or `S3Storage` (`core/storage_s3.py`) from `HERD_STORAGE`; backup,
  restore and replace go through it. S3 is our own client, no SDK:
  `core/s3_signing.py` (SigV4, AWS test vectors in `tests/test_s3_signing.py`),
  `core/s3_client.py` (path-style, `x-amz-content-sha256`, fixed `s3.*` codes); requests
  go through `core/egress.py` with the endpoint's host as the one private allowance.
  Settings `core/config_storage.py` (`HERD_STORAGE`, `HERD_S3_*`; the secret key as a
  value or `HERD_S3_SECRET_ACCESS_KEY_FILE`, read like every secret file by
  `core/config_files.py`, never in a repr, log, error or URL). A failing store answers
  503 `storage.unavailable`. The worker's `files_loop` removes tombstoned files, so the
  worker mounts the files where they are local (`compose.nodes.yml`; the chart beside an
  API pod on ReadWriteOnce). `python -m app.ops storage copy --to s3|local`
  (idempotent, `ops/storage_copy.py`) and `storage check`. Tests run against
  `tests/support/s3_stub.py` (checks signatures itself; fixtures in
  `tests/factories_s3.py`); `tests/test_s3_compatible_store.py` runs against a real
  store when `HERD_TEST_S3_ENDPOINT`, `HERD_TEST_S3_ACCESS_KEY_ID` and
  `HERD_TEST_S3_SECRET_ACCESS_KEY` are set (SeaweedFS, Apache-2.0, a test binary only).
- Docker server stack (M9b Task 19, Jan's rules `vorgaben/hostinger-docker.md`): the root
  `docker-compose.yml` with `.env.example` (every variable empty, English comments) for
  a hosting provider's Docker manager ("Compose from URL") or `docker compose` on any
  server; user documents, help texts, comments in those two files and the diagram
  `docker-server.svg` name no provider (Jan, 24 Dec 2026; guide `docs/DOCKER-SERVER.md`,
  test `tests/test_docker_server_compose.py`, smoke `deploy/scripts/docker-server-smoke.sh`): GHCR image `${HERD_IMAGE_TAG:-latest}` (a
  release pushes `X.Y.Z`, `X.Y` and, only when it is the highest version tag,
  `latest`, so a redeploy pulls the newest; a tag pins), no build, no ports by default (the optional profiles `caddy`, its own https
  on `HTTP_PORT`/`HTTPS_PORT` for `DOMAIN`, and `port`, a Caddy keeping the
  proxy's `X-Forwarded-For` and adding its peer, the app on
  `APP_BIND`:`APP_PORT`, chosen with `COMPOSE_PROFILES`, for a server without Traefik), no bind
  mounts, default network `${TRAEFIK_NETWORK:-herd-web}` (never `external`), Traefik
  labels (router/service `herd-app`), no anchors, tabs, nested variables or `$$`.
  `python -m app.stack init` (`app/stack/init.py`) generates the secrets once into the
  volumes `secrets`/`db-secret`, checks `DOMAIN` (bare lower-case host name with a dot,
  no IP address; exit 2, never corrected) and the one-time admin with the app's password
  rules, skips missing values (exit 0; without `ADMIN_PASSWORD` it names the setup
  wizard at `https://DOMAIN/setup` „if nobody has been set up yet“, never a code, which
  only the app derives; review SU-4) (the
  secrets: `secret_key`, `internal_token`,
  `db_owner_password`, and `db_password` in `db-secret`); `python -m app.stack set-secret-key`
  (`app/stack/secret_key.py`) puts a saved key back from stdin. The app reads every
  secret through `HERD_*_FILE` (`core/config_files.py`); the image's services pull on
  every deploy (`pull_policy: always`) and none but init disables its check. Rules are
  enforced by `tests/test_docker_server_compose.py` (final package Task 11: every rule of
  Jan's list has its test, also one compose file in the root (no `compose.yml` or
  override file), Hostinger's entrypoint and resolver with the image's public port, no
  shell in an entrypoint or command, and the app's `HERD_BACKUP_SCHEDULE`/`KEEP_*` the
  backup service's own variable and default; the service `port` adds NET_BIND_SERVICE
  alone, as the image's caddy binary carries that capability and does not start without
  it, audit AU5-1, and the smoke asks the app through it; the setup wizard needs no variable,
  service or volume, `test_the_wizard_needs_no_variable`); CI runs
  `deploy/scripts/docker-server-smoke.sh`, which sets `DOMAIN` alone and makes the owner
  through the setup wizard (status open, a wrong code 403, the code read from the log
  of `app` and never printed, 201, then closed: 404, no code after a restart, admin
  values set later make nobody), then loads the demo as
  `docs/DOCKER-SERVER.md` „Ausprobieren mit Demo-Daten“ walks the owner through it (fresh,
  a backup first, `done` without agents, a demo person signs in). `deploy/compose/`
  stays the build/reference variant. `tests/test_image_contents.py` reads the build
  context as Docker reads `.dockerignore` (`app/demo`, `app/skill_library` with
  `LICENSE`/`NOTICE` in, `scripts` and `tests` out); every smoke asks the image for them.
  The image also carries the root `LICENSE` and `NOTICE` in `/app/` and Inter's OFL-1.1
  text as `/app/licenses/inter-OFL-1.1.txt` (review G5-9).
  `deploy/helm/scripts/check-chart-version.sh` also holds the root `docker-compose.yml`
  image default and `.env.example` to `latest` (plan zweisprachige Doku; before it the
  version's `X.Y`, review G5-1).
- The app's database role is never a superuser (review M9b F2-1): every shipped stack
  with its own PostgreSQL runs `python -m app.stack db-owner` (`app/stack/db_owner.py`)
  as the superuser before the app, on every start: role `herd_owner` (LOGIN only, an
  existing one taken back to that), its password from a file written once and set as a
  SCRAM verifier, and the database, schema `public` and every object in it handed to it;
  then the extension `vector` in schema `herd_vector` (`core/vector_extension.py`,
  created or moved there; a server without pgvector: "use a pgvector image").
  Compose: service `db-owner`, volume `secrets` (`compose.yml`, overlays nodes, s3,
  roles; `POSTGRES_PASSWORD` only for db-owner); the Docker server stack: service `db-owner`
  (`ONE_SHOT` in `tests/test_docker_server_compose.py`), password from `init`; chart with
  `postgresql.enabled`: the migrate Job's init container, Secret key `owner-password`
  (`herd.databasePasswordKey`). An empty `HERD_DATABASE_PASSWORD_FILE` counts as unset.
  Tests that need the roles: `tests/factories_roles.py` (`database_roles`).
- Retention (M9): `core/retention.py` holds a rule for every table (`Keep`, `Upkeep`,
  `Cleans`; `tests/test_retention.py` fails for a table without one); the due loop's
  `worker/upkeep.py` deletes expired rows, each table on its own (a failure logged
  `due.cleanup_part_failed` with the table, raised after the rest; an `OSError` or a pool
  timeout ends the pass, audit AU3-8), maintenance asked before each batch.
  Rate-limit hits stay 10 minutes (`ratelimit.LONGEST_WINDOW`): a limiter counts over
  `WINDOW` (a minute) or, for keys starting with `ratelimit.LONG`, up to 10 minutes;
  `prune_stale(session, now)` drops each by its own window in two statements sharing
  one batch (`stale_batches`: older than 10 minutes by the `hit_at` index; short keys
  older than a minute by the partial index `ix_rate_limit_hit_short_hit_at`, whose
  predicate `SHORT_KEYS` is a literal so a generic plan still uses it); each batch takes
  the oldest first (`ORDER BY hit_at`, so neither plan scans the table) and deletes by
  `id = ANY(ARRAY(…))` (`tests/test_rate_limit_window.py` checks both plans on an
  analysed busy table).
- Sign-in (M9): `modules/oidc` (providers, flow with PKCE/state/nonce and a binding
  cookie, ID token check with PyJWT, `admission.py` decides login/link/signup/refuse,
  Google preset in `providers.py`); settings in `core/config_auth.py`
  (`HERD_OIDC_*`). Self-registration (Google, or a generic provider with
  `trust_email`) creates an inactive account waiting for approval
  (`app_user.awaiting_approval_since`; `users` approve/reject, audit, admin
  notification); rejecting deletes the never-active account and what signup created
  (`users/removal_repository.py`; the audit keeps ids only); deleting a provider ends
  its people's sessions. Nothing else creates accounts without an admin; the first
  owner's `HERD_BOOTSTRAP_ADMIN_PASSWORD` passes the password checks (exit 4 if not). Stub
  `tests/support/oidc_stub.py`.
- Second factor (M9b Task 16, `modules/totp`): RFC 6238 on `hmac` only (`codes.py`),
  the secret `enc:` under `HERD_SECRET_KEY` (rotated by `rotate_secrets`), recovery
  codes as SHA-256 (`recovery.py`); a used time step or recovery code is spent in one
  statement (`repository.py`). Checking (`factor.py`) counts wrong codes per person
  (`second-factor-fail:<id>`, the login limit); ten wrong codes within 24 h lock the
  factor for 1 h (`user_totp.locked_until`, one atomic UPDATE; 429
  `auth.second_factor_locked` even for a right code, audit `user.totp_locked`,
  notification `totp_locked`; a right code resets the count); `begin` commits, so call
  it before any lock. A password or OIDC sign-in of a person with TOTP opens no session: login
  answers 202 and leaves a `sign_in_challenge` (hash only, 5 min, 5 wrong codes) bound
  to the cookie `herd_sign_in` (`cookies.py`); `sign_in.py` is the second step.
  Whatever ends a person's sessions ends her waiting sign-ins too. Every path that opens
  a session (password, second step, OIDC) or ends them (`SessionRepository.
  delete_for_users`: reset, deactivate, everywhere, reject, role, a deleted provider)
  holds the person's row first (`UserRepository.hold`/`hold_all` by id, `FOR NO KEY
  UPDATE`, read fresh) and judges state, hash and factor on the held row; a rehash is
  written only there (audit AU2-2). `factor.verify` (feeds, access tokens, turning the
  factor off or renewing its codes) holds the person's row too, after `begin` and before a
  code is spent (audit AU9-4). A first OIDC sign-in looks its identity up again once the
  person is held (`oidc/accounts.py`, audit AU9-5); while another sign-in makes a
  provider's first key fetch it waits for the keys, at most `keys.FIRST_FETCH`, no
  transaction open. Order: OIDC provider (`ProviderRepository.held`) →
  person → sessions, challenges, identities, TOTP; the setup's owner is made in the
  session's own transaction (`tests/test_sign_in_races.py`). Codes are judged at
  the wall time (`timing.TOTP_CLOCK`, not the e2e clock; tests swap in a
  `SettableClock` through the fixture `totp_time`). New access tokens of a person with
  TOTP need a code (`gate.py`). Frontend `features/profile/totp`, the QR code with
  `uqr`; e2e `tests/totp.spec.mjs` with an authenticator in `totp-helpers.mjs`.
- Security (M9b Task 18, ASVS J7–J14; rows in `docs/SICHERHEIT.md`):
  - Sessions are judged at the wall time (`auth/timing.SESSION_CLOCK`, not the e2e
    clock). A session unused for `HERD_SESSION_IDLE_HOURS` (24, 0 = off) ends, and the
    end is recorded on its row (expiry = the idle moment: by the request that finds it,
    a logout, the worker's upkeep), so raising the setting later revives nothing. Only
    the person's own requests count as use: the SPA marks requests after more than 60 s
    without input in the tab `X-Herd-Unattended: 1` (`lib/attention.ts`), which
    `current_auth` does not count, and while she works with no counted request for
    5 min it sends `POST /api/auth/me/touch` (204, no write; typing only in the live
    editor keeps the session). The touch in `current_auth` commits at once and never
    waits (`SKIP LOCKED`); `/api/stream` and collab's checks do not touch.
    `/api/auth/me` names `session_limits` (`idle_hours`, null when off; `ttl_hours`).
    `user_session.device` ("Browser · System", never a version, `auth/device.py`) and
    `signed_in_at` are noted by the one hand-over helper `auth/handover.py` (password,
    OIDC, second factor). `/api/auth/me/sessions` (`sessions_router.py`,
    `own_sessions.py`): list, end one, end all others (the audit counts only sessions
    still running).
  - Linking a provider account needs the password, or a fresh login at a provider the
    person already uses, at most 10 min ago (`auth/reauth.py`, 403
    `auth.reauth_required`; frontend `profile/identities/ReauthDialog.tsx`). Only a
    sign-in started for it (`?reauth=true`: `prompt=login`, `max_age=600`, an
    `auth_time` within 10 min or `oidc.reauth_stale`; `oidc/fresh.py`, column `reauth`
    on `oidc_flow` and `sign_in_challenge`) counts; an ordinary provider sign-in, maybe
    silent, does not.
  - Writes count per person/agent and minute in PostgreSQL (`core/write_limit.py`,
    `HERD_WRITE_RATE_PER_MINUTE` 120, uploads apart `HERD_UPLOAD_RATE_PER_MINUTE` 30;
    429 `rate.limited`): content routers include `auth/write_limits.COUNTED`, single
    content routes of other routers carry it at the route, upload routes carry `UPLOAD`
    besides (decided at the route, never by path); agent and `/mcp` writes count in
    `writing.effect` inside the step's transaction. `tests/test_write_limit_routes.py`
    fails for any unsafe `/api` route that is neither counted nor on its commented
    exemption list: a new write route adds `COUNTED` or an exemption with its reason.
    Bulk scripts wait out a 429 (`Retry-After`).
  - `HERD_CLAMAV_ADDRESS` (optional clamd, `core/virus_scan.py`): attachments, imports
    and skill imports are scanned before storing, never while a transaction or pooled
    connection waits; a find is 422 `attachment.rejected_by_scan`, a failed scan 503
    `attachment.scan_unavailable` (fail closed). Uploaded backup archives are not
    scanned (owner-only, a database dump; `docs/SICHERHEIT.md`). Stub
    `tests/support/clamd_stub.py`.
  - `HERD_DATABASE_SSLMODE`/`HERD_DATABASE_SSLROOTCERT` (`core/config_database.py`,
    `core/db_tls.py`) reach every engine (`make_engine` sets `connect_args`), the LISTEN
    connection and `pgtools.child_env` (`PGSSLMODE`, `PGSSLROOTCERT`; for verify-full
    without a file `PGSSLROOTCERT=system`, as asyncpg uses the system's CAs; verify-ca
    without `HERD_DATABASE_SSLROOTCERT` is a settings error at start, the chart refuses
    it without `database.caSecret`); the setting wins over the URL's. A failing `pg_dump`/`pg_restore`/`psql` logs only its
    connection-level error line, masked; an SQL error only as `query failed`
    (`ops/tool_errors.py`).
    `HERD_INTERNAL_TOKEN_PREVIOUS` is accepted besides the current token during a
    rotation (API only; collab sends the current one).
  - OAuth apps have their own callback `/api/ai/oauth/{oauth_client.id}/callback`
    (`oauth/callbacks.py`); a response at another callback uses the flow up (`invalid`);
    `iss` is compared with `oauth_client.issuer` when sent or promised
    (`issuer_in_response`, `issuer_mismatch`). The old shared callback only finishes
    flows whose stored `redirect_uri` is the shared one.
  - Optional separate roles: `HERD_MIGRATE_DATABASE_URL` (+ `_PASSWORD`) owns the
    schema and is used by Alembic and every `python -m app.ops` command and pg tool;
    `HERD_DATABASE_RUNTIME_ROLE` gets data rights after every migration run
    (`core/db_roles.py`, also `ALTER DEFAULT PRIVILEGES`; `alembic_version` stays
    read-only for it). With them, restoring from the administration is refused
    (`restore.not_schema_owner`: the role must hold schema `public`'s owner, CREATE on it
    and every table in it). Overlay `deploy/compose/compose.roles.yml` (role all:
    the container still holds the owner's password, so the split stops SQL injection,
    not code in the container); chart `database.migrate`.
- Browser tests (`e2e/`, Node 22, ESM): Playwright (`@playwright/test`), live editing,
  messaging, tickets, agents, automations, MCP, backups and TOTP in the real app (role all, worker
  included) on a throwaway database, with the OpenAI stub
  (`backend/tests/support/openai_stub.py`) and the MCP and OAuth stubs (over https)
  started by `global-setup.mjs`; a CI job of its own. Helpers per area
  (`tests/helpers.mjs`, `messaging-helpers.mjs`, `live-typing-helpers.mjs`,
  `tickets-helpers.mjs`, `ai-helpers.mjs`, `agents-helpers.mjs`,
  `automations-helpers.mjs`, `mcp-helpers.mjs`, `calendar-helpers.mjs`,
  `drive-helpers.mjs`, `mail-helpers.mjs`); `narrow.spec.mjs` holds pages to 390 px
  (nothing cut off, no sideways scrolling; add a page there); wait on concrete
  elements or responses (`openLive()` waits for the page's `/api/stream`), never fixed
  sleeps. The calendar (M10 Task 22): `calendar.spec.mjs` (a series with an invitation,
  the invitee's week and activity, an outsider and an admin outside the space, the
  month from the keyboard, moving in the dialog, a reminder after `POST /clock`),
  `calendar-sync.spec.mjs` (CalDAV), `calendar-google.spec.mjs` (helpers
  `calendar-google-helpers.mjs`; against `tests.support.google_calendar_stub_process`
  at public port + 10, one Google account per person: `POST /_stub/expect` names whose
  consent comes next, the next unseen bearer token is that account's, `/_stub/events`
  and `/_stub/edit` read and change its events; the consent through the OAuth stub with
  a calendar app of the spec's, tokens without expiry; the launcher points the app's
  Google provider, origin and egress at the stub only with `HERD_E2E_GOOGLE_BASE`,
  `tests/support/e2e_google.py`); both conflict tests change the two sides while the
  account is paused (`holdAccount`), so one round meets both, and a conflict card holds
  no control but „Erledigt“ and „Termin öffnen“ (`expectReadOnlyConflict`),
  `calendar-agent.spec.mjs` (`find_free_time` and `propose_event` scripted through the
  OpenAI stub, the whole stub log and the page searched for the private titles). A
  spec's wall times are written with `inBerlin(day, "HH:MM")` (the offset that day has,
  never a fixed `+01:00`); `npm run check` (`node --test tests/*.check.mjs`, part of
  `npm test` and a CI step) holds the agent spec to it in winter and summer. Drive and
  mail (M11 Task 22, against stubs until J1): `drive.spec.mjs` (her own and the space's
  connection through the OAuth stub's consent, a reader without access sees only the
  title, a Google document as a page, a file copied to it as an attachment,
  `list_drive_links` through the OpenAI stub and
  nothing once the space's policy is `none`) against
  `tests.support.google_drive_stub_process` at public port + 11 (fixed files; the
  launcher points Drive's client, identity and egress at it only with
  `HERD_E2E_DRIVE_BASE`, `tests/support/e2e_drive.py`); `mail.spec.mjs` (a team
  mailbox and its intake, a mail becoming a ticket, an HTML mail as text, one reply at
  the SMTP stub) and `mail-agent.spec.mjs` (`draft_mail`, then `send_mail` waiting for
  the release card, exactly one mail after it) against `tests.support.mail_stub_process`
  (IMAP + 12, SMTP + 13, both TLS, one fixed user; plain-http control + 14:
  `/_stub/mail`, `/_stub/sent`, `/_stub/reset`; INTERNALDATE rounded up to the next
  second, so a mail never seems older than `intake_since`), the app with
  `HERD_MAIL_ALLOWED_HOSTS=localhost` and `HERD_MAIL_POLL_MINUTES=1`. No Gmail in the
  browser (the backend's Gmail stub proves it). `tests/test_e2e_mail_drive_stubs.py`
  holds the two processes. The search (M5 rest Task 13): `search-hybrid.spec.mjs` (helpers
  `search-helpers.mjs`: `modelPresent`, `indexReady`, `searchPalette`) asks one question in
  other words than its page and file: without a model nothing, with one both, never for an
  outsider. The model is a stand-in (`tests/support/e2e_embedder.py`: `FakeEmbedder` with
  the word groups of `MEANINGS`), installed by the launcher only with `HERD_E2E_EMBEDDER`,
  a file whose presence means the model is there; the control port's `POST /model
  {"present": bool}` makes and removes it. A process that loaded it keeps it: the spec
  removes the model and restarts the app at its end, so the other specs search by words.
  `HERD_E2E_DATABASE_TEMPLATE` names a database with the extension `vector` where the role
  may not make it. How well the real model finds is `test_embedder_model.py`'s and the
  workflow Models'. Attachment conversion (M5 rest Task 7):
  `attachments-convert.spec.mjs` (fixtures `e2e/fixtures/files/`: CSV, HTML with a
  script, style and `javascript:` link, a whitespace-only text, a text for the search;
  `helpers.uploadFixture` reads the upload's answer through `page.route` and
  `route.fetch`, as Chromium may evict an upload's body, and `attachmentRow`): states,
  previews (no script ran, no style), „Als Seite anlegen“, a viewer's sight and the
  file search, an outsider finding nothing. The walk and the tour show the preview of
  the demo's table (`team-nord-anhang-vorschau`, tour `40-attachment-preview`, taken
  last so earlier numbers stay). The walk (final package Task 12, `e2e/walk/`, `npm run walk`
  with its own `walk.config.mjs` on the same `global-setup.mjs`): the owner loads the
  demo through the UI, then Anna, Ben and Clara walk every view (also English, dark,
  390 px) and each station is a full-page picture `NN-<area>-<view>.png` in
  `HERD_WALK_SCREENS` (default `e2e/walk-screens/`, ignored) beside
  `walk-findings.json` (console errors, failed requests, a „not found“ where a view
  should be: any fails the run); the people's password only from `HERD_WALK_PASSWORD`.
  Chromium gets `LANG=de_DE.UTF-8` in its environment (date fields follow it, not
  `--lang`); English is set through `PATCH /api/auth/me` `locale` (the profile wins
  over localStorage). The setup wizard (plan Einrichtungsassistent Task 6, `e2e/setup/`,
  `npm run setup-wizard`, a CI step after the suite): `setup.config.mjs` sets
  `HERD_E2E_NO_OWNER=1`, so `global-setup.mjs` starts the app without
  `HERD_BOOTSTRAP_ADMIN_*` and writes its stdout to `HERD_E2E_APP_LOG` (default
  `app.log` in the scratch data directory), where `setup-helpers.codeFromLog` reads the
  code; `setup-wizard.spec.mjs` walks a wrong code, English, the account, „First
  steps“, the demo dialog (not loaded), the closed wizard and the old code's 404, with
  no failed request but the expected ones (`setup-helpers.watch`).
- Dependencies (runtime): only MIT, MIT-0, BSD-2-Clause, BSD-3-Clause, 0BSD, Apache-2.0,
  ISC, PostgreSQL, PSF-2.0, Python-2.0, MPL-2.0 (unmodified use), Unlicense, CC0-1.0, Zlib,
  BlueOak-1.0.0 or OFL-1.1 (fonts). CI checks it (`backend/scripts/check_licenses.py`).
  The convert image alone has a list of its own (`ALLOWED_CONVERT`, M5 rest Task 8).

## Hard rules

1. Postgres only. No SQLite code paths. Tests run against a real Postgres (`herd_test`).
2. `org_id` on every domain table; every query is scoped by the actor's org.
   `installation_setup` (the installation's, before any organisation) has none, like
   `rate_limit_hit`.
3. Layers: `router → service → repository`. Routers validate and translate; services
   own rules; repositories own SQL. No SQL in services, no rules in routers, no
   business logic in React components.
4. Files ≤ 300 lines; split by responsibility (`tests/test_file_lengths.py`: every
   `.py`, `.ts`, `.tsx` and `.mjs` under `backend/app`, `frontend/src` and `collab`,
   the generated `src/lib/api-types.ts` excepted; `backend/tests`, `backend/scripts`
   and `e2e` are not held, final package decision 17).
5. Every persisted field is read by a code path covered by a test. No fields "for later".
6. Every list endpoint is paginated (`limit` ≤ 100, `cursor`); every write that can
   race uses a `version` column and answers 409 on conflict.
7. Error shape: `{"error": {"code": "<area.reason>", "message": "...", "trace_id": "<32 hex>"}}`.
8. Service id `to-herd-cats-ai` (log field `service`, `OTEL_SERVICE_NAME`, image, chart).
   Env vars use the `HERD_` prefix; ports `HERD_PUBLIC_PORT=8080`, `HERD_INTERNAL_PORT=9090`.
9. Logs never contain header values, cookies, passwords or request bodies.
10. Secrets never in plaintext columns, URLs or logs.
11. Every user-facing string goes through i18n (`de` default, `en` complete), semantic
    keys (`spaces.create.title`).
12. The frontend decides what to show only from `/auth/me` `permissions` and a space's
    `my_role`, never from a role name. API calls live in feature `queries.ts` hooks.

## Commands

```bash
cd backend && uv sync
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy app scripts \
  && uv run python -m scripts.check_migrations
cd backend && uv sync --extra embedding && uv export --frozen --no-dev --extra embedding --no-hashes --no-emit-project > /tmp/runtime.txt \
  && uv run python scripts/check_licenses.py python /tmp/runtime.txt \
  && uv run python scripts/check_licenses.py npm ../frontend/package-lock.json \
  && uv run python scripts/check_licenses.py npm ../collab/package-lock.json \
  && uv run python scripts/check_licenses.py npm ../e2e/package-lock.json
```

```bash
cd frontend && npm ci
cd frontend && npm run lint && npm run typecheck && npm test && npm run build && node scripts/check-i18n.mjs
cd frontend && npm run generate:api   # after API changes: openapi.json + src/lib/api-types.ts
cd frontend && npm run check:api      # fails if those files are stale
cd frontend && npm run dev            # proxies /api and /collab to http://localhost:8080
```

```bash
cd collab && npm ci && npm run lint && npm test   # live-editing process (Hocuspocus, node 22)
cd collab && npm run test:integration             # real API on a throwaway database (psql, uv),
                                                  # one instance, two (integration-instances),
                                                  # a stop under edits (integration-restart)
```

```bash
# Browser tests of live editing and messaging (Playwright; own package, `@playwright/test`
# only): the built SPA and the real app in role all (worker included) on a throwaway
# database (psql, uv). HERD_E2E_PORT moves the ports; `--output <dir>` keeps results apart.
cd frontend && npm run build
cd e2e && npm ci && npx playwright install chromium && npx playwright test
# With a Chromium already installed: PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chrome
# The app runs under the e2e clock (`python -m tests.support.e2e_clock` in place of
# `app.launch`; a test moves time with `POST /clock` on the control port); never in production.
```

```bash
docker build -t to-herd-cats-ai:local .                 # the image (SPA + API + collab, uid 10001)
bash deploy/compose/smoke.sh                            # compose reference: build, start, check, tear down
SMOKE_NODES=1 bash deploy/compose/smoke.sh              # compose.nodes.yml: api-a, api-b, worker, collab-a, collab-b;
                                                        # message A → SSE B; two collab instances, a page bound
                                                        # (both modes also: a ticket's system entries from the worker
                                                        # and a one-off automation fired exactly once by the due loop);
                                                        # nodes last: the demo loaded on A (not fresh: the typed word,
                                                        # a backup first), its backup.changed and its end read on B
SMOKE_S3=1 bash deploy/compose/smoke.sh                 # compose.s3.yml (SeaweedFS): attachments in S3, restore, copy back
SMOKE_CONVERT=1 bash deploy/compose/smoke.sh            # compose.convert.yml: a PDF, a scan and a DOCX become text (fetches
                                                        # the models from huggingface.co); docker build -f Dockerfile.convert
SMOKE_CONVERT=1 SMOKE_EMBEDDING=1 bash deploy/compose/smoke.sh  # also the embedding model (330 MB): a question in other
                                                        # words finds the PDF; workflow Models only. Every mode finds a
                                                        # text file by its word and holds the index off without a model
bash deploy/compose/load.sh                             # docker stats idle/warm/load + latency (Steckbrief)
# 200-person load test without Docker: deploy/compose/{loadsetup,loadmix,loadreport}.py,
# deploy/scripts/measure-processes.sh (RSS/CPU per role from /proc); README of compose
# Calendar expansion (M10 Task 3c gate; own database, never a shared one):
#   cd backend && HERD_MEASURE_DATABASE_URL=URL uv run python -m scripts.measure_calendar window --out run.json
#   cd backend && uv run python -m scripts.measure_calendar_report run1.json [run2.json …]
# Live editing under load (Steckbrief, M9b): collab/scripts/live-load.mjs BASE STATE [SECONDS] [TYPE_MS] [STOP_PID]
bash deploy/scripts/restore-rehearsal.sh                # backup A → restore into empty B → compare → replace
                                                        # running B (--replace) (PGHOST/PGPORT, REHEARSAL_PORT)
bash deploy/scripts/docker-server-smoke.sh                  # root docker-compose.yml: config, empty first deploy,
                                                        # DOMAIN alone, host-network Traefik, the owner made in the
                                                        # setup wizard with the logged code (then closed for good),
                                                        # the demo loaded and a demo person signed in
                                                        # (image ghcr.io/…:$DOCKER_SERVER_SMOKE_TAG)
```

```bash
bash deploy/helm/scripts/check-chart-version.sh         # chart version = appVersion = pyproject version
bash deploy/helm/scripts/check-chart-rules.sh           # chart behaviour (HELM="docker run ... alpine/helm" works too;
                                                        # sources chart-rules-scaling.sh, chart-rules-placement.sh,
                                                        # chart-rules-storage.sh and chart-rules-admin.sh)
cd backend && uv run python ../deploy/helm/scripts/check_values.py   # values files vs schema, @param vs schema
helm lint --strict deploy/helm/to-herd-cats-ai          # also with -f deploy/helm/to-herd-cats-ai/ci/*-values.yaml
                                                        # (ci/full-values.yaml switches everything on)
helm template t deploy/helm/to-herd-cats-ai | kubeconform -strict -summary
promtool test rules deploy/helm/to-herd-cats-ai/tests/rules-test.yaml
```

CI (`.github/workflows/ci.yml`, pull requests and pushes to `main`; tags through
`release.yml`) runs all of the above plus `pip-audit`, `npm audit --audit-level=high`,
the image build, `smoke.sh` (single, `SMOKE_NODES=1` and `SMOKE_S3=1`) and Trivy. A tag `vX.Y.Z`
(`release.yml`) publishes `ghcr.io/<owner>/to-herd-cats-ai:X.Y.Z`/`:X.Y` and the chart
as OCI under `ghcr.io/<owner>/charts`; tag, pyproject and chart versions must match.

The backend serves the built SPA when `HERD_STATIC_DIR` points at `frontend/dist`
(`backend/app/web/spa.py`: CSP, cache headers, index.html fallback outside `/api`).

Tests need Postgres; `HERD_TEST_DATABASE_URL` defaults to
`postgresql+asyncpg://herd:herd@localhost:5433/herd_test`. Backend tests create a
fresh schema per session and roll back per test. The two-node live test
(`tests/test_live_two_nodes.py`) creates a scratch database with the test URL's role:
locally the role `herd` needs CREATEDB (`ALTER ROLE herd CREATEDB` as a superuser; in
CI it is the superuser).

```bash
# Demo data on a fresh test installation (worker must run; passwords from the env only)
cd backend && HERD_DEMO_ADMIN_PASSWORD=… HERD_DEMO_PASSWORD=… \
  uv run python -m scripts.demo_seed --base http://127.0.0.1:8080 --admin admin@example.com
```

## Conventions

- Identifiers, comments, docstrings, commit messages in English.
- Commit messages: `<area>: <imperative summary>`; ported code adds a trailer
  `Ported-from: to-herd-cats-ai@<sha>:<path>`.
- Alembic: one migration per slice, never edited after merge.
- Alembic: migrations must stay backward compatible with the previous release (expand
  first, contract in a later release). `backend/alembic/RELEASED` names the last
  released revision (set by hand to the head when tagging; `release.yml` refuses a tag
  where it is not, `check_migrations.py --require-released-head`); `scripts/check_migrations.py`
  refuses drops, renames and type changes after it unless `contract_of` names a
  released revision, and demands one head. `/ready` stays ready when the database is at a
  revision this code does not know (a newer release migrated before its pods rolled
  out); it is not ready only with no revision or a known older one.
- Outbox handlers: register with `@handler(...)` from `app.worker.registry` in the
  module's `handlers.py`, and import that module in `backend/app/worker/handlers.py` —
  the worker knows only handlers whose module it imported. Handlers run at least once
  per event, in the delivery's transaction: idempotent, never commit themselves.
- Message content never goes into logs, outbox payloads, `NOTIFY` payloads (< 4,000
  bytes) or metric labels; live events carry ids only. The same holds for ticket titles
  and descriptions: ticket events carry ids, field names and old/new ids or enum values.
- Drive and mail (M11): nothing of a provider is mirrored; lists, reads and searches ask
  it each time, with no transaction or pooled connection open while it answers (I5),
  plain values across that phase (secrets `repr=False`). Imports: only `mail/mime/`
  imports `email`, only `mail/wire/` `imaplib`/`smtplib`, only `core/html_text.py`
  `html.parser` (`tests/test_mail_imports.py`); Google's APIs (Drive, Gmail, Calendar)
  go only through `core/google_transport.py`, IMAP and SMTP only through
  `core/egress_tcp.py`. Mail and
  file content (subject, text, address, attachment, file or folder name, a link's title)
  never goes into logs, audit, outbox, `NOTIFY`, metric labels or error texts: ids and
  codes only; each new output path proves it in its own `tests/test_private_path_*.py`
  (mail against `tests/factories_mail.private_mail`). A mailbox's access comes only from
  `mail/access.for_use` (Drive: `attaching.usable`, `details.candidates`,
  `search_plan.connections`, a run's `drive/agent_access`; never another person's
  connection); a run reaches a
  provider only through `ToolSpec.outside` (`OutsideTool`, `agents/outside_step.py`).
  Lock order (plan M11): switch `FOR SHARE` → the advisory count lock → `drive_account`
  or `mailbox` → connector; `mailbox` → `mail_draft`; `mailbox` → ticket → `mail_ref`;
  target → `drive_link`.
- Tickets: logic reads a status's category, never its name. A ticket one may not see
  answers exactly like a free number (404 `ticket.not_found`, same shape and time
  class); lists, board, counts and search filter visible spaces in SQL. Nothing about a
  ticket is ever written into a channel or DM (acceptance M4; `e2e/tests/tickets-quiet`).
  A ticket's sprint belongs to its space (foreign key `(sprint_id, space_id)`); lock
  sprints before tickets.
- Calendar events (M10 Task 3a, `modules/calendars`): `calendar_event` (foreign key
  `(calendar_id, space_id)`; a series is its rule, RDATEs and EXDATEs as wall times
  of `tzid`, expanded when read; `recurs_until` = when the last occurrence ends, a
  single event's end, NULL endless; overrides are rows with `series_id` and
  `recurrence_id`; tombstones `deleted_at`; one live master per UID and calendar,
  `NULLS NOT DISTINCT`). The API calls every zone `time_zone` (calendar, event, the
  window's viewer zone); the column stays `tzid`. Times are checked in
  `event_times.check` (every write path: aware instants in 1900–2399, at most 366 days,
  no series that overlaps itself, `recurrence_gaps`; 422 with the series' code); a
  stored event is a `Series` through `event_times.series_of`; readers (expansion,
  export, feeds) take `event_times.placed_series`, which reads a single row (an
  override too) whose wall time reads back as another instant (a doubled hour's
  second pass) as its stored instant in `UTC` (review M10a B-5; series keep the first
  pass; comparisons with a file keep `series_of`). `calendars/sight.py` is
  the one rule of who sees an event and how much (`of(actor, event, *, reads, attends,
  named)` → `FULL`/`BUSY`/`NONE`; its organiser always, inside a run's read scope;
  private content otherwise only for admins on the named way), and holds the SQL forms
  services use; do not restate it. A `FULL` from admin power alone
  (`sight.by_admin_power`, member admins and open spaces included) writes
  `calendar.private_read` (one per admin, event and day). Lists (window, search, mine)
  use `sight.listed_events_sql` (member spaces and one's own, never admin power);
  another space only by naming it (`space_id`, an event by id: `access.require`,
  audited). An event one may not see answers like an unknown id (404
  `event.not_found`, one statement, `EventRepository.find`). A private event is
  `redacted` for every other reader on every output path; each new path (export,
  feed, notification, tool, `/mcp`, …) proves it in its own
  `tests/test_private_path_<area>.py` with the fixture
  `tests/factories_calendar.private_event`. Expanding stored events goes through
  `expansion.effective` (rows in, effective occurrences out: overrides, EXDATEs,
  all-day days in the viewer's zone; bounded by `Budget`: 2,000 occurrences and
  counted work, a row 40, a rule candidate 1, `MAX_WORK` 500,000); never copy it. The
  window (`window.list_window`) loads in one statement (without `description`), pages
  by (start, id) with a cursor bound to its `time_zone` and refuses beyond the budget
  (422 `calendar.window_too_dense`, counted). Outbox `calendar_event.*` with ids only;
  live one `calendar.changed` (`space_id`, `calendar_id`) for the space's members alone
  (`calendars/live.py`, `space_readers` without admin power); a calendar itself made,
  changed (name, tone, zone, kind on release with events kept, a link's mode) or
  archived emits one `calendar.created`/`.updated`/`.archived` too (`live.announce`,
  ids only, in `live.TYPES`, review M10c-C-4). Live delivery is
  `messaging/live_events.py` (shape), `live_publish.py` (outbox → NOTIFY) and
  `live_decode.py` (payload → `LiveEvent`).
- Markdown export and import (audit AU2-1, AU3-3; `modules/wiki/{export,transfer,
  import_files,import_layout,attachment_links}.py`): the AI lock travels as `no_ai: true`
  in the front matter and as ids under `no_ai` in `_attachments/manifest.json`
  (`attachment_links.Manifest`); a space with the policy `none` exports everything locked
  (`PageRepository.closed_to_ai`). An import only locks, never unlocks, and locks in doubt
  (any value but `false`, an unreadable manifest, a file a manifest with locks does not
  list); `ImportResult.locked` counts. A page file that is skipped still says its lock
  (`import_page.read_page`): the empty parent page and the attachments standing at its path
  arrive locked, in doubt too. Only a file the archive cannot give is skipped as
  `unreadable` (`import_files._Unreadable`); a storage or spool that cannot write fails the
  import (audit AU8-2). An export commits after each batch's rows and reads
  the files with no transaction open; an import stores all files ahead (`store_files`),
  then writes pages and rows in one transaction, reading only its local spool.
- Claiming a ticket (`tickets/claiming.py`) takes the space's status lock
  (`statuses.lock_space`) before the ticket row, as deleting a status does (audit AU3-7).
- Demo data: `backend/scripts/demo_seed.py` is the command only; the builders live in
  the image, `backend/app/demo/` (final package Task 2; `app` never imports `scripts`,
  and nothing in `app/demo` imports `app.modules`, `app.core.db` or SQLAlchemy but the
  files `tests/test_demo_imports.MAY_REACH_THE_DATABASE` names): `build.py` (`seed`,
  `Seeded`, `DemoExists`; `seed(..., admin=` a client signed in already, `parts=` a
  subset of `PARTS`, `built_parts` drops a part whose `NEEDS` are left out, `automations`
  needing `tickets` for its tag, review RW1-1; a lookup of what another part makes is
  `api.first(..., missing)`, `DemoFailed` `demo.missing.<what>`, never a bare `next`
  (`test_demo_parts.py`); the people
  and „Team Nord“ always) (+ `tickets.py`, `sprints.py`,
  `messaging.py`, `ai.py`, `ai_model.py`, `automations.py`,
  `mcp.py`, `oidc.py` (only with `--oidc-stub`), `totp.py` (only with
  `--totp-file PATH`: Ben with TOTP, key and recovery codes in a new 0600 file),
  `calendar.py` (the team calendar „Team Nord“ with a series and its answers, a
  reminder, a day out, a private appointment; with `--calendar-stub URL` only Anna's
  CalDAV account on that stub, its calendar „Arbeit“ linked both ways),
  `drive.py` (only with `--drive-stub URL`, the OAuth stub: Drive on, an app from
  the template pointed at the stub, „Team Nord“ connected, a folder at the space and a
  document at the epic; the installation needs `HERD_E2E_DRIVE_BASE` and the stub's host
  in `HERD_MCP_ALLOWED_HOSTS`), `mail.py` (only with `--mail-stub URL`, the mail
  stub's control: mail on, the team mailbox „Team Nord Post“ with its intake, a
  customer's mail delivered, an offer left as a draft; `HERD_MAIL_ALLOWED_HOSTS`),
  `summary.py` (the seed's last line), `pages.py` (also `attach_files`: Anna hangs a
  CSV table and a text file at „Urlaub“/„Leave“, by the raw upload route, queued for
  conversion; `Seeded.files`, the summary counts them and names `PageTexts.word`, which
  finds the text file, and `PageTexts.question`, which only the search by meaning answers
  (M5 rest Task 13; neither stands on a page; the real model must find both,
  `test_embedder_model.py`, in the workflow Models); `tests/test_demo_files.py`),
  `roster.py` (`PEOPLE` always, `COLLEAGUES` with the part `company`), the package
  `company/` (part `company`, spec `2026-12-30-beispieldaten-und-deutsche-skills-design.md`:
  the second team „Kundenservice“ (David, Eva, Anna reads; nobody else sees it), pages as
  `pages/<locale>/<key>.md`, tickets, conversations, events; texts carry the marks
  `{d+2}`, `{@anna}`, `{#plans}` of `words.py`, both languages alike,
  `tests/test_demo_company.py`; the other parts never need it),
  shared API helpers in
  `api.py`) goes through the public API only; extend it and its test with each
  milestone. Tests import the builders as `from app.demo import tickets as
  demo_tickets` and the command's `main` from `scripts.demo_seed`.
- Loading the demo from the administration (final package Task 3; migration
  `e7c3a1f5b9d2`; setting `HERD_DEMO_ENABLED`, `true`, API only, chart `demo.enabled`,
  never in the Docker server stack; `docs/SICHERUNG.md` „Demo-Daten“): routes `GET|POST
  /api/admin/demo`, `POST …/lock-people` (`app/demo/router.py`, guard `backup`, exempt
  from the write limit: an owner's action, one at a time); `backup.manage` only, anyone
  else and the switch off 404 `backup.not_found`, judged by the router's dependency
  `demo_guard` before a body is read (review RW2-1). `demo_load` (one row per org, unique
  `uq_demo_load_org` decides two loads at once across API nodes: 409 `demo.running`;
  `state` running|done|failed, `step`, `error_code`, `archive` of the backup before,
  `agents` made|skipped; `Keep`). `service.DemoService.load`: guard, demo there (a
  `done` row or one of the `@demo.example` people: 409 `demo.exists`; a failed or
  interrupted row alone does not block), the people's password by the app's rules
  (422 `demo.password_invalid` with `details.reason`), `standing.standing` (fresh: no
  ticket, no person's message, no team/open space but „Allgemein“, no page outside
  personal spaces, no person but the first owner, no agent; review RW2-6); not fresh needs `confirm == "demo.example"` (422
  `demo.confirm_required`) and `backups/place.backup_possible` (409
  `demo.backup_required`); wherever it holds a `BackupAdmin.request` always comes first
  (review RM-3: never `backup_dir is not None`). Shown states derived from a `running`
  row: `restored` (a `backup.restored` audit since it began while the row reads step
  `backup`: the archive before was restored, nothing is left; review RM-9), else
  `interrupted` (`demo.interrupted`: a restore since it began, or started over `STALE`
  (60 min, beyond the backup's wait and the build; review RW2-3) ago). The runner writes
  its row only while it is
  `running` at the `started_at` its task began with, in its org
  (`DemoRepository.change(org_id, load_id, started_at, …)`, a fenced UPDATE; else it
  stops, log `demo.load_superseded`, no audit), and never once a restore happened since
  it began (`DemoRepository.restored_since`, asked by `runner._change` before every
  write: `note` raises `_Lost`, `_end` writes neither row nor audit; the page then reads
  `restored`/`interrupted`; review G3-5). The archive before the load is the way back:
  backup retention spares every archive a `demo_load` row names
  (`demo/repository.demo_archives`, the one statement across organisations, read by
  `ops/cli_run.run_backup` into `apply_retention(..., spared)`; at most one per
  organisation, as each new load writes `archive` anew; review G3-1); a failing read
  of it deletes nothing that run and still pushes offsite (`cli_run._spared` None, log
  `backup.retention_skipped`, re-check RC-G3). `DemoView.archive` names it only while
  the file is in `HERD_BACKUP_DIR` (`service._way_back`, an `OSError` counts as gone),
  else `DemoNotice` offers no way back. `runner.DemoRunner` (on
  `app.state.demo`, stopped in the lifespan; pattern `ReplaceRunner`, one per process)
  runs in the API process: waits for the backup (`demo.backup_failed`; past
  `TAKE_UP_SECONDS` (60) with the request still `running` and nobody holding the
  backup lock at two looks in a row, `BackupRunRepository.backup_running` on
  `pg_locks`, `demo.worker_missing`, review RM-5), opens the owner's own session
  (`task_session.py`: device „Demo-Daten“, the owner through `DemoRepository.person`,
  ended in `finally`; the people's sessions the build signs in with end at its end,
  `api.sign_in`/`api.sign_out`, so no profile lists a device she never used; only
  repositories of `app/demo` speak SQL,
  `test_demo_imports.test_only_repositories_of_the_demo_speak_sql`, RM-10), calls `build.seed(...,
  admin=, parts=UI_PARTS, on_part=)` (no stub, model, TOTP file or `from_env`:
  `tests/test_demo_load_reach.py`, review RW1-10) through `httpx.ASGITransport` on the same app
  (`https://demo-data`), then `idle_agents.build` (`agents(locale)`: Hilda, Otto and Selma, without a run, when a
  default model is assigned, else `agents=skipped`; each carries the library skills of its
  work, adopted org-wide in the demo's language through `/api/skill-library/adopt`,
  one of that name already there taken as it is; RW2-4); codes `demo.worker_missing`
  (`api.WorkerMissing`, the timelines not written in 60 s), `demo.step_failed`,
  `demo.exists`; audits `demo.load_requested`, `demo.loaded`/`demo.load_failed`
  (system), `demo.people_locked`; each change tells the owners through
  `backups/live.tell_managers` (`backup.changed` with no run id).
  The password lives only in the task's memory (`repr=False`) and as the people's
  hashes (`tests/test_private_path_demo.py`). Tests `tests/factories_demo.py`
  (`demo_bench` on `real_db` with an in-process worker, the installation fresh),
  `test_demo_load*.py`, `test_review_wave2.py`. The UI (Task 4,
  `frontend/src/features/backup/demo/`): `DemoSection` below the archives in
  `BackupPage` (absent on 404), `useDemo` (key `['backups','demo']`, under
  `backupKeys.all`, so `backup.changed` reloads it; polled while running),
  `useLoadDemo` (`gcTime` 0; a 409 `demo.running` reloads and closes), `useLockDemoPeople`;
  `afterLoad.useReloadAfterLoad` invalidates every query once a load the page watched
  ends (the sidebar's spaces were read before „Team Nord“ existed);
  `DemoLoadDialog` says what is made, what counts as fresh, the backup first or no way
  back, the typed word only where not fresh; `DemoProgress` (`role="status"`, the step
  by `steps.stepLabel`), `DemoNotice` (done, failed, interrupted, the way back through
  `ReplaceDialog`; `restored` a neutral note without alert or way back), `DemoPeople`;
  texts `backup.demo.*`, every backend `demo.*` code and every `_invalid(...)` reason
  worded, the password's length named from `core/password_rule.PASSWORD_MIN_LENGTH`
  (`demo/errors.test.ts`, `NOT_ANSWERS`). e2e `tests/demo-data.spec.mjs`
  (`demo-helpers.mjs`).
- Calendar event writes (M10 Task 3b, `modules/calendars`): `PATCH`/`DELETE
  /api/events/{id}` with `scope=all|this|following`, `occurrence` (the wall time in the
  series' zone, ISO without offset) and `version` (409 `event.version_conflict`). The
  path (`event_change.py`) finds by id, locks (a series before its override, retried
  when a split re-homed it) and judges sight on the locked row; the one write check is
  `event_writes.require_writable` (sight FULL else 403 `event.private`, then
  `calendar.write`, then visibility only organiser/admin, then the version), inside
  `refusals_roll_back` (a savepoint). Services never commit: the caller owns the
  transaction; the audit of a refused admin-power access outlives its rollback through
  `audit/kept.py` (`get_session` writes it after the rollback, `after_rollback`; it is
  the only caller, as no other path that rolls back acts with admin power: a new one
  that may must call `kept.write` after its rollback, M10a-A-8). Every override a series operation writes
  (`Edited.reached`) needs full sight too (`series_reach.require_full_sight`, also in a
  dry run); `scope=all` content reaches each override field that kept the series' old
  value (private and cancelled reach all), fail-closed: an override private or
  cancelled stays so when the series opens or takes place again (M10a-A-3); content
  compared by value reaches only overrides the writer sees in FULL
  (`series_reach.full_sight`, `spreading`): the others keep theirs and are neither
  written nor refused for it, so no answer depends on what they hold (M10a-A-4; times,
  rules, private and cancelled reach them as before). Splits go through `series_cut.cut` (the new
  part starts at the first rule occurrence that is no gap time, its rule written out;
  RDATEs and gap occurrences before it stay with the old part as overrides);
  a change that moves a series' start and names no rule moves the rule along
  (`rule_move.moved_rule` in `series_rebase.rebase`, for `scope=all` and the part
  `following` splits off, across timed ↔ all-day too: daily and weekly rules shift
  every occurrence (plain weekdays by the days, WKST where a weekly INTERVAL > 1
  would change weeks, the start counted among the days); monthly and yearly forms are
  re-read from the new start (a form from the month's end stays so only while the new
  start is in its month's last 7 days, else the positive form; a fifth weekday is
  `-1XX`, never `±5XX`), so an UNTIL-bounded series may gain or lose occurrences;
  other month days by the days; UNTIL by the wall-time move (in a clock gap before
  the new start's time: the last second before the gap), written in the new kind on a
  change of kind (the last start day as a date, or that day's end in the new zone);
  what cannot move keeps its days), so a counted part keeps its rest (I5; properties
  in `tests/test_rule_move.py` and `tests/test_rule_move_months.py`); a series
  with no live occurrence left is a tombstone; "the first" is the first live
  occurrence. A write that needs the admin role audits `calendar.admin_write` once
  (column names; none for a change that changes nothing). Hooks: `series.ON_OVERRIDE`
  (a new override) and `series_split.CARRY` (the part split off) are where later tasks
  copy what hangs on a series (attendees, reminders). Deleted rows are tombstones
  (`deleted_at`, 30 days, `core/retention.py`); the series' outbox event names the
  overrides it wrote (`overrides`). The in-session test client shares one session:
  test what must survive a rollback on `real_db`.
- Calendar invitations (M10 Task 4, `modules/calendars`): `calendar_event_attendee`
  (a principal `user`/`agent` or an `email` with a display `name`; `role`, `response`;
  ≤ 100 per event, `attendee_models.MAX_ATTENDEES`; unique per principal and per
  lower-cased address). Attending (organiser or an attendee row of that row) is SQL
  only, `sight.attends_sql(actor)`, read per row as a column (`EventRepository.find`
  returns `(event, attends)`, `in_window` `(event, reads, attends)` triples,
  `attended(events, …)`; `Seen.attends`); an attendee sees the row in FULL, private
  included, and nothing else of the calendar or space. `InvitationService`
  (`invitations.py`): `set_attendees` (the event write check, version + 1, a series'
  added/removed reach its overrides, each override whose list changes version + 1 too
  (M10a-A-2), `calendar_event.updated` fields `["attendees"]`),
  `attendees` (FULL else 403 `event.private`), `respond` (403 `event.not_invited`,
  version checked not bumped; a series' answer follows overrides that held the same
  answer). Inviting checks `attendee_repository.known` (`directory.read`: any active
  person, else readers of the space; agents need `ai.use`; which agents is the
  directory's one rule, `directory/repository.nameable`/`DirectoryRepository.nameable_agents`,
  shared with the picker and free/busy: `calendars` never imports `agents`,
  `tests/test_calendar_imports.py`, M10a-A-7). Agents are `accepted` at
  once and are never told; addresses are `delivery` `not_sent`, or `provider`/`pending`
  where `sync/delivery_repository.DeliveryRepository.delivery` says so (Task 16, M10b-C-2).
  `invitation_effects.py`: the hooks `copy_attendees` on
  `series.ON_OVERRIDE` and `series_split.CARRY` (registered when it is imported, by
  `events.py`; `calendars/__init__.py` stays empty: `core.access` imports
  `calendars.standing`), a time change of the named row resets the other attendees'
  answers and tells them, cancel/delete tells them (deleting one occurrence or the
  following ones too: an overridden occurrence's people, else the series'); the people
  of each override a series write makes a tombstone or cancels with the series are
  told too, each person once per write (`invitation_effects.tell`, the series first).
  Deleting an agent deletes its attendee rows (`AgentRepository.delete`, like its
  memberships). Outbox `calendar_event.invited`
  (one per person, `calendar_id` + `user_id`) and `.responded` (`response`); live
  `event.invited` (`{"event_id"}`, for that person alone). Notifications
  (`calendars/notifications.py`): `invitation`, `invite_reply` (organiser, a person,
  on declined/tentative, never her own) in the activity view only, one per (person,
  event, reason), renewed by `NotificationRepository.renew_about_event` only when the
  stored one is older than the cause's outbox event (a redelivery leaves a read one
  read; a new one is dated no earlier than its cause); the activity
  shows one only while the person attends the row and its calendar is not archived
  (`messaging/activity_calendar.py`, table stubs: messaging never imports calendars),
  and lists only reasons it knows (`activity_repository.KNOWN`; the reason check
  admits all five calendar reasons since migration `e2c7a9f4b6d1`).
  Without `space_id` the window's rule carries `sight.listed_calendars_sql` (a guard on
  the joined `calendar`: member spaces, or a calendar holding an event one organises or
  is invited to, each by its own index), so the window walks only calendars it can list
  from. Make SQLAlchemy aliases once at module level, never per call (an alias is a
  reference cycle of a few thousand objects).
- Calendar reminders (M10 Task 6, `modules/calendars`): `calendar_event_reminder` (an
  event row, a person, `minutes` 0–40,320, ≤ 3 per person and row; `next_at`, when
  due, and `occurs_at`, the occurrence it is due for (`next_at` = `occurs_at` −
  minutes unless set aside); `reminded_for`, the occurrence last fired or skipped;
  `fire_errors`). `reminder_schedule.reschedule` reckons over `expansion.effective` in
  doubling windows from now (all-day: midnight in the calendar's zone), each row once
  per instant (`Reckoning`), locking the reminder rows (a firing finishes first); a
  `reminded_for` still to come that the row no longer has where it was is forgotten
  (`forget_moved`: a moved occurrence reminds once at its new time, an unchanged one
  never twice) and its notification withdrawn unless the row is cancelled or deleted
  (`withdraw`, `activity.changed` to the person; re-check RC6-2); `copy_reminders`
  hands a future reminded occurrence's notification to the override or split part
  that took it (`NotificationRepository.hand_over_reminder`, after locking the
  source's reminders: writers lock reminders before notifications, as the firing
  does). A calendar's new `time_zone` reckons its all-day rows' reminders
  (`reminder_effects.rezone`, from `CalendarService.update`), moving `reminded_for` to
  the same day's new midnight (RC6-1); reckoning reads the rows after locking their
  reminders, as stored (`ReminderRepository.events`, `populate_existing`, M10a-A-5). Writes reckon through the hook `event_writes.ON_ANNOUNCE`
  (`reminder_effects.reckon`, also the series of an override) only when
  `Announced.places` (a new or deleted row, or a field of `PLACING_FIELDS`: never a
  title or the attendees); `copy_reminders` sits on `series.ON_OVERRIDE` and
  `series_split.CARRY` (`reminder_effects` registers when `events.py` imports it).
  Defaults: a new non-all-day event reminds its organiser (a person) 10 min before;
  a person's accepting gives the default where she has none; declining removes her
  reminders (`after_response`, people only). `ReminderService` (`reminders.py`,
  `GET`/`PUT /api/events/{id}/reminders`, COUNTED): the event by the lists' rule
  (`sight.listed_events_sql`, never admin power; else 404), the event's version read
  (409, not bumped), people only (403 `event.reminders_people_only`); kept minutes keep
  their row (`ReminderRepository.replace`); a series' change reaches overrides that
  held the same minutes. Firing (`reminder_firing.fire_next`,
  `worker/calendar_due.CalendarDue`, one transaction each, claim `FOR UPDATE SKIP
  LOCKED` by `next_at` alone, no network, paused in maintenance): right after the claim
  it takes the event row and the person `FOR KEY SHARE SKIP LOCKED` (`hold_keys`;
  `held`: left due for a later round); event rows are locked `FOR NO KEY UPDATE`
  everywhere (`EventRepository.lock`, `overrides_of`, `override_at`), so a write and a
  firing never wait in a circle; keep both. Then `gone` (the person no longer passes
  `sight.person_lists_sql`: deleted), `past` (ended and begun > 5 min ago: skipped),
  `sent` (`NotificationRepository.add_reminder`: `notification.occurs_at`, all-day its
  day at 00:00 UTC; one per occurrence, unique `(user_id, calendar_event_id, reason,
  occurs_at) NULLS NOT DISTINCT`, a further reminder of it replaces the row, new id on
  top, announced with `notifications.announce_as`); counted after the commit
  (`herd_calendar_reminders_total{outcome}`); the due loop's cleanup deletes
  `event_reminder` notifications 30 days after `occurs_at`, in batches over the partial
  index `uq_notification_calendar_event_occurrence` (`core/retention.py` rule
  `notification`, `calendars/reminder_upkeep.py`, M10a-A-6; at most every
  `due_cleanup.REMINDER_CLEANUP_EVERY_SECONDS`, an hour: an empty pass walks the calendar
  notifications). A firing that raises sets the reminder
  aside in its own transaction (`reminder_firing.set_aside`: 1 min doubling to 1 h by
  `fire_errors`, outcome `set_aside`; a successful firing resets it); a round that
  fired none (all held or set aside) asks for no next round at once. The activity
  lists `event_reminder` while the person attends the row or is a member of its space
  (`activity_calendar.seen`, `member_spaces`), `redacted` (no title) for a private
  event she does not attend; entries carry `occurs_at` (the frontend words an all-day
  one by its date, `formatDay`). Write paths reckon with `reminder_schedule.CLOCK`
  (tests monkeypatch it, fixture `clock` in `tests/factories_reminders.py`).
- AI and agents:
  - Only `app/runtime/` imports Pydantic AI (and DBOS, should it ever come); nothing
    else does.
  - A write tool's effect and its `run_event` commit in one transaction; replay after a
    lost worker reads the journal and never calls the provider or a tool again for a
    committed step.
  - Tool results, skills, memory pages and anything an agent reads are untrusted data,
    framed `<untrusted …>`; they never grant a tool, a level or an approval. The host
    checks grants, rights, policy and `no_ai` before every model and tool call.
  - Content (prompts, answers, tool arguments and results, skill and memory text) never
    goes into logs, outbox payloads, `NOTIFY` or metric labels: ids, counts and codes
    only. It lives in `run_event` and the messages.
  - The read scope of a run is the asker's rights ∩ the agent's memberships and open
    spaces ∩ the audience of the place; the write scope is the place's space (in a DM
    alone with the agent, no limit beyond rights). `core/access.py` applies both to any
    actor without knowing agents. The one exception (M10 decision 20), with two uses:
    `calendars/agent_sight.py` reads, only at the place `ALONE`, with the asker's actor
    without the run's scope (`_unscoped`), so another agent reaches her own events (her
    personal calendars, events she only attends), and applies the run's scope itself to
    everything that is not hers; and it writes (Task 19, `AgentSight.writer(space_id,
    released=)`) a calendar of her personal space, only at `ALONE` and released, with
    her actor narrowed to exactly that space (`_narrowed`: her principal, read and
    write scope that one space), never an unscoped actor for writing. Nothing else
    builds either actor (`tests/test_agent_calendar_sight_only.py`, also
    `test_a_writing_tool_writes_as_her_only_alone_and_released`); never repeat it. What a run reads as
    hers there is noted in `Reads.own_spaces`: `step_checks.policy_allows` (model calls,
    external servers, `search_past_runs`) counts those spaces like `Reads.spaces`;
    `allowed_actor.still_visible` and the leak rule do not. What a run read follows
    its agent messages (`message.run_id`, re-checks RC18-1, RC2-18-1..4): what its
    take-up gives a run (the place's space, a page thread's page, memory, the history's
    share) is journaled once on its `mark` event (`agents/take_up.py`: `spaces`,
    `read.pages|drafts|own_spaces|personal`, `left_out`; a take-up again that adds
    nothing writes nothing), so its journal equals its `Reads`. `agents/carried.py`
    judges every agent answer a run is given (history window, `read_conversation`;
    `search_past_runs` judges every hit, words or tool result, by its whole run's
    `spaces` ∪ `own_spaces` and asks its whole run's pages and tickets, re-check
    RC3-18-1/2, and a hit found brings those spaces into `own_spaces`; its statement
    judges words by the run's tool calls and its take-up's `mark`, `[]` a JSON array,
    review M10c-A-3) by the run's policy check against the
    current policies of the spaces its run journaled (`PastRunRepository.reads`, which
    loads only `content['spaces']` and `content['read']`; two statements for all):
    refused, the answer is left out (never reaches the model, never ends the run; only
    the count of those the window would have held is journaled, `left_out`; a resumed
    run still ends `policy_blocked` when something it was already given is refused); kept, its spaces join `Reads.own_spaces`. A
    deleted message carries nothing; people's messages are unchanged; page state
    (`no_ai`, trash, a move) is not carried (known limit). A `mark` without
    `read.personal` marks nothing (`RunRepository.marked`; the run view shows others
    only `source` and `read.personal`, the timeline no row). Tests:
    `test_history_carries_policy.py`, `test_history_policy_recheck2.py`,
    `test_history_take_up.py`. Nothing read in a run goes into a space whose
    audience may not see it.
  - Hiding: whatever a caller may not see answers exactly like an unknown id (404 with
    the area's `not_found` code); people without `ai.use` see no agents, runs, skills or
    proposals; run results from spaces a reader cannot read come redacted.
  - New settings with the `HERD_AI_` prefix are refused as `env:` key references
    automatically (`RESERVED_NAMES`); add every new AI setting to Compose, the chart and
    `docs/AGENTEN.md`.
- MCP (M8):
  - Giving AI members work over `/mcp` (design `2026-12-25-agenten-ueber-mcp-design.md`;
    migration `c8d2f6a1e4b9`: `mcp_setting.agents_enabled`, off, and `run.token_id`, set
    from `outbox.writing_token()`): `mcp_tools/{asking,assigning,agent_runs,
    run_answer}.py`, offered only to a personal write token (`TokenActor.commissions`,
    judged at every call), `ask_agent` only without a limit to spaces (`everywhere`: its
    run has all her rights). `ask_agent` holds the DM's row, refuses while a run is open
    there (nothing sent) and posts her message (`MessageService.post(..., asks=True)`).
    An autonomous agent asked so acts without a release: her token is the order (`MCP.md`).
    `get_agent_run` knows only runs of this very token; an answer leaves only by
    `run_answer.may_leave`: everything behind it readable by the token's actor now, no
    draft, nothing of Drive, no personal mark, else `IN_THE_APP`. Behind it
    (`reads_behind`) stand its run and, over and over, the runs whose answers each was
    given: journaled on the take-up's `mark` event as `runs` (`take_up.fact`; `[]`: none), so a
    deleted answer still counts; without a note, or after `read_conversation`, every run
    that wrote there before (`TokenRunRepository.earlier`); more than `MAX_RUNS` or a run
    gone: kept in. Judged closed: a run that called a tool outside `run_answer.JUDGED`
    keeps its answer in. A new catalog tool goes into `JUDGED` (only when its `Reads`
    note all it brings) or `KEPT_IN` (`tests/test_run_answer_tools.py`); what
    a list named (ids, not `Reads`) is judged through `agents/listed.py`, shared with the past
    runs; a new kind of
    read (`Reads`) is judged there too. Questions and releases stay in the app. Tests
    `tests/factories_commissioning.py`, `test_mcp_agent_{tools,tickets}.py`,
    `test_private_path_mcp_agents.py`.
  - Tokens: only the SHA-256 of 256 random bits is stored (`herd_pat_`/`herd_agt_`); the
    clear text is shown once and never logged, audited, put in a URL or an error. Every
    failure answers the same 401 `token.invalid`; rights are resolved on every call.
  - `/mcp` answers like the REST API would for an unknown id: never drafts, `no_ai`
    content, spaces the policy for its data location excludes, or anything outside the
    token's scope; no tool that needs a run or a release (but the four below). A
    converted file (`read_attachment`, M5 rest Task 5) only as its page is read there.
    Calendars
    read only (decision 21: private busy, nothing she only attends, no `external`
    calendar, no `find_free_time`). Nothing of Drive or mail (M11 decision 24): no
    tool whose spec asks a provider (`ToolSpec.outside`) or lives in `drive_tools`/
    `mail_writing` is offered to any token, and `read_ticket`/`read_page` name no Drive
    link and no `mail_ref`. Proofs of M11's outputs (decisions 24, 25, Task 20):
    `tests/test_private_path_m11_mcp.py` (also every route of `drive`, `mail` and
    `integrations` in `route_table.py`, counted or exempt), `_search.py` (only what was
    taken over, with its target's rights), `_notifications.py` (`deliver` runs the
    worker's telling and live handlers by name; every live payload a name and ids only,
    captured at `LiveEvent.payload`). A new M11 output adds its case there.
  - What an external server returns (results, descriptions, every word of a tool's
    schema) is untrusted, framed and cut; a model gets a schema's structure only
    (`mcp_servers/schema_view.py`); it never grants anything. A tool is callable only with its approved
    fingerprint; a changed one is blocked until re-approved; the catalogue only
    suggests. Write tools are level 4 and wait for the asker's release of the exact
    arguments; a lost worker never sends a call again (`external_outcome_unknown`).
  - A result through the asker's own connector marks the run (`Reads.personal`, like
    the draft mark): it writes without her release only into its own DM alone with
    her (those messages are `message.personal`); every other write (any space, her
    personal space and a space only she belongs to included, memory pages, proposals,
    tickets, channel posts, external calls) waits for the asker's release of exactly
    that content (`personal_mark.ReleaseFirst`; released, it is unmarked), its answer
    and questions where others read stay held back, and every call of an external
    server it does not use with the asker's own connector (read tools included) waits
    for the asker's release of the exact arguments (automation runs: the owner). The
    mark follows the content and is persisted (`agents/personal_mark.py`): every
    message a marked run writes is `message.personal` (only alone with the asker); a
    run is marked, journaled at once, when such content enters its context (history
    window: a `mark` event; `search_past_runs`, `read_conversation`: `read.personal`);
    a calendar tool's result holding the asker's own events (only alone, M10 Task 18)
    marks it the same way;
    never by memory alone. No marked content in its context: no mark; nothing
    unmarks by heuristic, only the asker's "Neu beginnen" in her DM alone with the
    agent (`conversation.fresh_start_at`, `agents/fresh_start.py`): runs there after it
    reach nothing from before it (history window, `read_conversation`,
    `search_past_runs`); memory she released stays. The cut is the database clock,
    serialised with her messages on the DM's row (`messaging/dating.py`). Every event
    of a marked run is the asker's alone (the run view redacts the whole run for
    anyone else); a call the release gate finds to change nothing (a preview) runs
    `previewing`, never as released, and `writing.effect` never writes for it.
  - A connector's secret goes only to the origin (OAuth: the endpoints) it was given
    for: a server's new origin or a client's new endpoints disconnect its connectors
    (`connectors/moving.py`; a shared one stays only when the change says so; a
    personal calendar one is kept without tokens, its accounts `needs_reconnect`,
    M10 Task 13c).
  - Purpose (M10 Task 13a, `connectors/purposes.py`): `connector.purpose` and
    `oauth_client.purpose` are `mcp` (server default, everything of M8) or `calendar`.
    `ConnectorRepository`/`ClientRepository`/`ClientService` serve one purpose, `mcp`
    unless named, so every M8 path sees `mcp` rows alone (a calendar row answers like
    an unknown id; `tests/test_connector_purposes.py` sweeps every connector, OAuth and
    MCP server route of the route table); only `name_taken` (the unique names span
    purposes) and by-id paths that judge the row's own purpose (key rotation, a client's
    move, renewal, a flow's end) span them. `rule_for(purpose)`: `mcp` `ai.use`/
    `ai.manage` (404 `ai.not_found`), `calendar` `calendar.sync`/`calendar.manage` (403);
    a calendar connector is personal, serves no MCP server and connects only through an
    app of its purpose (checks plus the foreign key `(oauth_client_id, purpose)`); an
    MCP server names only `mcp` connectors and apps (`mcp_server.purpose`, constant
    `mcp`, in composite foreign keys). `purposes.create_personal` stores a calendar one
    only (`mcp` is a `ValueError`; `enc:`, a blank secret 422 `connector.secret_invalid`,
    generated name `calendar:<id>`, origin in the audit). An origin has one spelling,
    `connectors/origins.origin_of` (https, IDNA host, IPv6 in brackets, no `:443`;
    with `plain_http=True` also `http://` without `:80`, for CalDAV, M10 Task 15),
    shared by `purposes.bare_origin` (422 `connector.origin_invalid`) and
    `moving.moved_origin` (an unspellable URL counts as moved).
    `credentials.headers_for`/`credential_headers`/`tokens.renew` take the caller's
    purpose (default `mcp`) and refuse another (`WrongPurpose`). The OAuth callback
    stays the app's own; the connector's purpose picks the right checked again and the
    next page (`Rule.return_to`: `/ai/oauth/done`, `/calendar/accounts`; without a
    session or flow, the purpose of the app whose callback was hit,
    `oauth/repository.callback_purpose`), the request carries
    `Rule.extra_authorization` (Google: `access_type=offline`, `prompt=consent`), each on
    the purpose's allow-list `Rule.extra_keys`. Going below migration `d5f8a1c3e7b9`
    deletes calendar connectors and apps.
  - Drive and mail (M11 Task 1, decisions 3–6; migration `b5d9e3a7c1f4`,
    `contract_of` `9e4b6d2f8a17`): purposes `drive` and `mail` (`Rule` and `KINDS`
    in `connectors/rules.py`: `drive` OAuth only, `mail` OAuth or `password`; another
    kind 422 `connector.auth_kind_invalid`, judged before the origin; return pages
    `/drive/connected`, `/mail/connected`). A connector is personal, shared (`mcp`
    only) or of a space (`scope = 'space'`, `space_id` set, `owner_id` null; drive
    and mail only, `ck_connector_space_purpose`). Who reaches them is
    `connectors/reach.py`: `purposes.create_for_space` and connecting need `rule.use`
    and `Rule.space_use` (`drive.moderate`, `mail.moderate`) in the space as it is now
    (unseen 404, a personal space 422 `connector.space_invalid`); disconnecting
    `Rule.space_use` alone, switch off or not (`space_repository(...,
    connecting=False)`, review R1-4); by id (`reach.space_connector`, used by
    `oauth/flow._oauth` at start, callback (`invalid`, no code exchanged) and
    disconnect) a connector of a space she cannot read is 404 `connector.not_found`
    before any right (R1-2). `ConnectorRepository` lists shared ones by
    `scope = 'shared'`, never `owner_id IS NULL` (space ones have none; `name_taken`
    and the name index still span both). A 1.0.0 process lists by `owner_id` and
    answers 500 meeting a space or password connector (R1-1, documented: switches on
    only after every API process runs the new code; before going back, switches off
    and disconnect, or migrate below `b5d9e3a7c1f4`). `password` (mail only,
    `ck_connector_password_purpose`): `enc:` only, never a header (`headers_for`
    raises `WrongKind`); the plaintext comes from
    `credentials.password_for(connector, Purpose.MAIL)` alone; its origin is exactly
    `imaps|imap|smtps|smtp://host:port` (`origins.mail_origin_of`; a user part, path,
    query or fragment 422 `connector.origin_invalid`, R1-3). The M8 schemas refuse the
    kind (`schemas.check_http_kind`). A moved app revokes and deletes its personal and
    space connectors (`moving.Disconnected.space`). Rights (`core/permissions.py`):
    space `drive.read` (viewer), `mail.read`, `mail.send` (editor), `drive.moderate`,
    `mail.moderate` (moderator); system `drive.manage`, `mail.manage` (admins);
    derived `drive.connect`, `mail.connect` (active non-guests while the switch is
    on, `integrations/standing.py`, `core/access._CONNECT_SWITCHES`). Switches
    (`modules/integrations`): `integration_setting` (one row per org,
    `drive_enabled`, `mail_enabled`, default off, `version`), `GET|PUT
    /api/admin/integration-settings` (either manage right to read; each named switch
    its own right, all or nothing; 409 `integrations.settings_version_conflict`;
    audited `integrations.settings_set`; `access_changed` to every active person;
    exempt from the write limit, a setting); `IntegrationSettingRepository(session,
    org_id).standing_held(user_id, switch)` holds the person and the switch FOR
    SHARE. Tests: `tests/factories_integrations.py` (`switch_on`, `app_of`,
    `personal_connector`, `space_connector`), `test_integration_settings.py`,
    `test_connector_purposes_m11.py`, `test_connector_credentials_m11.py`,
    `test_connector_schema_m11.py`, the review's `test_review_m11_task1.py`. Going below `b5d9e3a7c1f4` deletes drive and
    mail connectors, then their apps.
  - Settings use the `HERD_MCP_` prefix (never `HERD_AI_`); add each to both Compose
    files, the chart (values, schema, chart rule) and `docs/MCP.md`.
- Automations:
  - Code that schedules reads the time from a `Clock` (`core/clock.py`), never
    `datetime.now()`; tests pass a `SettableClock` (`tests/support/clock.py`) and never
    sleep for a term to come due.
  - One transaction per term: the term's log row, its run (or skip), the next due time
    and its events commit together, or not at all.
  - Events written inside a run's step carry the run (`caused_by(run_id)`, column
    `event_outbox.run_id`); event rules read it for chain depth and the own-effect
    rule.
  - `automations/sight.py` is the one rule for who sees an automation (routes, activity,
    live events); do not restate it.
  - A handler's `after_commit` actions (metrics, live notes) run once its lane batch has
    committed, never for a rolled-back savepoint.
- Test databases: backend tests drop and recreate every table per session, so never run
  two pytest sessions on one database; parallel work uses its own database (`createdb`,
  then `HERD_TEST_DATABASE_URL`).
- e2e on the board: dnd-kit's keyboard sensor listens for keys only after a timer of its
  own; after picking a card up, wait one turn of the page's timers before an arrow key.

## Definition of done (per task)

Failing test first → minimal implementation → tests green → ruff/mypy clean →
docs updated if behaviour changed → commit.
