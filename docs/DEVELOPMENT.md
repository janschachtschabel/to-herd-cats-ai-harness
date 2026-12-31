# Development

**English** · [Deutsch](de/ENTWICKLUNG.md)

How to run the app from a checkout, load demo data, try AI without a provider and run the
checks. Rules for contributions are in [`CLAUDE.md`](../CLAUDE.md).

## How it is built

A modular monolith on PostgreSQL: one image runs the API, the worker (outbox, agent
runs, schedules, sync and mail intake) and the live editor, as one process or as
separate roles. Everything that goes out passes one guard.

![Overview: browser and reverse proxy in front of the API; API, worker and collab with PostgreSQL, files and backups; model providers, MCP, Google, IMAP/SMTP and OIDC only through the egress guard](architecture/overview.svg)

In the code: router → service → repository; events go through the outbox to the
worker's handlers and through NOTIFY and SSE into the browser; only `app/runtime/`
talks to Pydantic AI. Python 3.13 with FastAPI and SQLAlchemy, React 19 with TypeScript,
a Node process for live editing.

![Layers: router, service, repository and PostgreSQL; outbox, worker handlers, NOTIFY and SSE back to the browser; the run loop calls models only through app/runtime/](architecture/layers.svg)

All seven diagrams and how they are made: [the architecture](architecture/README.md).

## Running from a checkout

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
[`docs/CONFIGURATION.md`](CONFIGURATION.md), how they fit together in the
documents of their area. Basic settings of the processes that rarely need changing:

| Variable | Default | Effect |
|---|---|---|
| `HERD_PUBLIC_PORT` | `8080` | Port of the API and the web interface (`/api`, `/mcp`, `/collab`) |
| `HERD_INTERNAL_PORT` | `9090` | Port for probes (`/health`, `/ready`), metrics (`/metrics`) and the collab process's callbacks (`/internal/*`); never expose it |
| `HERD_BOOTSTRAP_ORG_NAME` | `Meine Organisation` | Name of the organisation that the very first start creates from the environment (the setup in the browser asks for it itself; the interface does not change it afterwards; `restore apply --replace` demands it as confirmation); no word of it may appear in the first owner's password |
| `HERD_SESSION_COOKIE_NAME` | `herd_session` | Name of the session cookie; over https with the prefix `__Host-` ([`docs/SIGN-IN.md`](SIGN-IN.md)) |
| `HERD_COLLAB_API_URL` | `http://127.0.0.1:<HERD_INTERNAL_PORT>` | Where the collab process reaches the API (its internal port); needed only for the role `collab` in a container or pod of its own (Compose and the chart set it) |
| `HERD_COLLAB_SCRIPT` | `collab/server.mjs` of the source tree (in the image `/app/collab/server.mjs`) | The script `node` starts as the collab process; only for paths of your own |
| `HERD_COLLAB_ADVERTISE_URL` | in role `all` `ws://127.0.0.1:<HERD_COLLAB_PORT>` | Where the API reaches a collab instance (`ws://host:port`); required for the role `collab` (without it, it does not start; chart: the pod IP, Compose: the container name); in role `all` the app sets it itself ([`docs/WIKI.md`](WIKI.md), "Several collab instances") |

After changes to the API, run `npm run generate:api` in the frontend.

Demo data for a fresh test installation (three people, the space "Team Nord" with two
pages, channels with threads, mentions and reactions, a direct message, a page
discussion with system entries, plus eleven tickets: an epic with stories, tasks and a
bug in several statuses including a status of its own "Blockiert", assignments, tags,
a linked page, comments and a ticket key in the channel; three sprints: "Sprint 45"
closed with its tally, "Sprint 46" running, "Sprint 47" planned, and a backlog; a
whiteboard with ideas for the kick-off; and
around it a small company, `backend/app/demo/company/`: three more people, a second team
"Kundenservice" with a space of its own, a handbook of several pages, more tickets,
conversations and events; the worker must run). The command is `backend/scripts/demo_seed.py`; the building blocks of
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
certificate in `SSL_CERT_FILE` ([Demo M9](demo/m9.md) (German)). Without these
switches the demo reaches no outside network. With `--totp-file <file>` Ben signs in
with a second factor: the script sets up TOTP for him through the API and writes the key
(for an authenticator app) and his ten recovery codes into the new file (readable only
by its owner, mode 0600; it never overwrites an existing file). None of it is printed.
The script always creates calendars (the calendar "Team Nord" with a weekly meeting, a
kick-off, an all-day outing and Ben's private events); with `--calendar-stub <URL>`
Anna also connects the tests' CalDAV stub
(`python -m tests.support.caldav_stub_process`; the app needs its host in
`HERD_CALENDAR_ALLOWED_HOSTS`, its certificate in `SSL_CERT_FILE` and
`HERD_SECRET_KEY`), details in [Demo M10](demo/m10.md).
With `--drive-stub <URL>` (the tests' OAuth stub) Anna connects "Team Nord" to the
Drive stub and attaches a folder and a document; with `--mail-stub <URL>` (the mail
stub's control, `python -m tests.support.mail_stub_process`) she connects the team
mailbox "Team Nord Post" with its intake, a customer's mail arrives, an offer stays a
draft. Both only against stubs (real Google: question J1), details and the settings
needed in [Demo M11](demo/m11.md).

### Trying AI

Without a real provider it works with the stub from the tests
(`backend/tests/support/openai_stub.py`; test code, not in the image):

```bash
cd backend && uv run python -m tests.support.openai_stub --port 8099
```

Then in the app (Administration → AI settings): set up a connection of the kind `local` with
`http://127.0.0.1:8099/v1` (without a key), "Fetch models" or enter the model
`gpt-6-luna`, test it and choose it under the assignments as "Organisation standard".
After that, under Administration → Agents create an agent (active, with a responsible
person) and write it a direct message; the worker must run (`HERD_ROLE=all` or a
`worker` of its own). The stub answers "stub reply"; what it should say or which tools
it should call is set by `POST /_stub/script` ([`docs/AI.md`](AI.md#testing-without-a-provider)).
In Compose the stub does not run along; the connection there needs an address at which
the app container reaches the stub (stub with `--host 0.0.0.0`). Nobody here has
checked this path.

Rules for contributions: [`CLAUDE.md`](../CLAUDE.md) (layers, `org_id`, pagination,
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
