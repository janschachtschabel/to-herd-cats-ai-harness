# Operations

**English** · [Deutsch](de/BETRIEB.md)

Notes for everyone who runs an installation: known limits, deliberate decisions and what
to watch for releases and updates. Until the final package these notes were in the
README. Every setting with its default is in [CONFIGURATION.md](CONFIGURATION.md), the
installation paths in [INSTALLATION.md](INSTALLATION.md).

![The administration's overview: a card for each area a person may open](images/tour/en/34-administration.webp)

## Operating notes

Known limits and deliberate decisions from M1 to M11. Anyone who runs the app should know
them. What to watch when updating to a new version is under
[Releases and updates](#releases-and-updates).

The check against OWASP ASVS 5.0 level 2, the security prerequisites for operation (TLS
at the ingress, a hostname of its own, protecting the logs) and the open gaps are in
[`docs/SECURITY.md`](SECURITY.md).

- **Backup** (M9): `python -m app.ops backup create|verify|list` writes and verifies
  archives of the whole data set (database and attachments from one snapshot) into
  `HERD_BACKUP_DIR`; `backup run` adds retention and a restic copy, on a schedule in the
  Compose service `backup` or in the chart's CronJob, with alerts; `restore
  check|apply` restores into an empty installation, `restore apply --replace --confirm
  "<organisation>"` replaces a running one (safety archive, maintenance mode with 503,
  `python -m app.ops maintenance status|off`). Format, key, error codes and operation in
  [`docs/BACKUP.md`](BACKUP.md). Archives are not encrypted: protect the volume and keep
  `HERD_SECRET_KEY` separately.
- **Autoscaling and database connections** (M9): every API and worker process has a pool
  of 5 connections, which grows by up to 10 under load, plus one for LISTEN: at most 16
  per pod, and an API pod under load does reach that (measured in the load test: 2 API
  and 1 worker held up to 33 connections). With the autoscalers' default limits (API 6,
  worker 3) that is 54 connections at rest and 144 at peak, with the backup job and the
  migration about 150. PostgreSQL ships with `max_connections = 100`: for the full limits
  set an external database to at least 160 or lower `maxReplicas`. The chart's bundled
  PostgreSQL starts with `postgresql.maxConnections` (default 200), and the chart does
  not render if 16 × (highest number of API and worker pods) + 10 exceeds it. The chart
  does not bring a connection pooler (PgBouncer).
- **Database password** only through `HERD_DATABASE_PASSWORD` or
  `HERD_DATABASE_PASSWORD_FILE` (both at once is a start error), never in
  `HERD_DATABASE_URL`. The chart refuses a URL with a password and mounts the password as
  a file. Compose never connects the app as a superuser: the service `db-owner` creates
  the role `herd_owner` at every start (owner of the database and its schema, no
  superuser) and generates its password once into the volume `secrets`;
  `POSTGRES_PASSWORD` is needed only by it
  ([`BACKUP.md`](BACKUP.md#what-an-archive-may-run)).
- **TLS to the database (since M9b):** `HERD_DATABASE_SSLMODE` (libpq modes; recommended
  for an external database: `verify-full`) and `HERD_DATABASE_SSLROOTCERT` (CA file;
  empty: with `verify-full` the system's CAs, for `pg_dump`/`pg_restore`/`psql` as
  `PGSSLROOTCERT=system`, which requires PostgreSQL 16 or newer; the image brings 17;
  `verify-ca` without a CA file is a start error, because libpq takes the system's CAs
  only with `verify-full`) apply to every connection of the app and to
  `pg_dump`/`pg_restore` of the backup; they win over an `ssl`/`sslmode` in the URL. If
  a tool fails, its connection error line is in the log (`backup.tool_failed`, field
  `reason`; an SQL error only as `query failed`). Chart `database.sslMode` and
  `database.caSecret` (Secret with `ca.crt`).
- **Separate database roles (since M9b, optional):** `HERD_MIGRATE_DATABASE_URL`
  (+ `HERD_MIGRATE_DATABASE_PASSWORD[_FILE]`) for migration, backup and restore,
  `HERD_DATABASE_RUNTIME_ROLE` for the role of `HERD_DATABASE_URL`, which gets data
  rights only. Default: one role. Compose `compose.roles.yml`, chart
  `database.migrate.*`; details:
  [`BACKUP.md`](BACKUP.md#separate-database-roles-since-m9b-optional).
- **Secrets as files:** likewise, `HERD_SECRET_KEY_FILE`, `HERD_INTERNAL_TOKEN_FILE`,
  `HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE` and `HERD_S3_SECRET_ACCESS_KEY_FILE` read the value
  from a file (a line ending at the end does not count). Value and file at once, an
  unreadable or (for keys and tokens) empty file are start errors that name the
  variable, never the content; an empty value next to the file (Compose: `${HERD_…:-}`)
  counts as not set; an empty password file means "no first person". The rules for the
  value (minimum length) also apply to the file. The Docker server stack
  ([`docs/DOCKER-SERVER.md`](DOCKER-SERVER.md)) passes every secret this way.
- **AI keys** (M5): connections never store the API key in plain text, but as a
  reference `env:HERD_AI_<NAME>` (an environment variable with this prefix; the app's
  own settings with the prefix, such as `HERD_AI_EGRESS_PROXY`, are excluded) or
  encrypted as `enc:` under `HERD_SECRET_KEY` (at least 32 characters, for instance
  `openssl rand -hex 32`; without it only `env:` references are possible). Key change:
  new value in `HERD_SECRET_KEY`, old one in `HERD_SECRET_KEY_PREVIOUS`, then
  `cd backend && uv run python -m scripts.rotate_secrets`, then remove
  `HERD_SECRET_KEY_PREVIOUS`. The script is not in the image: it runs from a source tree
  of the same release against the same database. Compose reads the keys from `ai.env`,
  the chart from `ai.existingSecret`. Details: [`docs/AI.md`](AI.md).
- **Outgoing calls to AI providers** go only through the SSRF guard
  (`backend/app/core/egress.py`: https only, for the kind `local` also http and private
  addresses; link-local and metadata never; no redirects; the environment's proxy
  variables are ignored) or through `HERD_AI_EGRESS_PROXY`. In the chart the
  NetworkPolicy blocks them until `networkPolicy.aiEgress` allows them; without that,
  connection tests report `timeout` or `unreachable`, and runs end with `error`.
- **Agent runs** (M5, M6) run in the worker: at most `HERD_RUN_CONCURRENCY` (default 4)
  per worker, needing up to as many database connections more, plus three;
  `max_concurrency` and `requests_per_minute` of a connection apply across all workers.
  If a worker dies, another picks up its runs after the lease period
  `HERD_RUN_LEASE_SECONDS` (default 30) and continues them from the journal; a rollout
  (SIGTERM) hands them over the same way. Without a worker, runs wait
  (`HerdRunsQueued`). A run waits for releases and questions at most
  `HERD_AI_APPROVAL_HOURS` (default 72) and holds its thread that long. Runs and journal
  (prompts, answers, tool results in full) are not deleted automatically. With runs the
  worker needs more memory (measured 173 MiB idle, up to about 250 MiB under load,
  [fact sheet](STECKBRIEF.md#agenten-m6) (German)). Alerts, metrics, known limits and
  the rolling update: [`docs/AI-AGENTS.md`](AI-AGENTS.md#operation).
- **Automations, budgets, review interval** (M7): the due loop of every worker looks for
  due automations every 5 seconds; several workers fire each term exactly once (row
  lock, one transaction per term, a unique term). It shares the process with the runs:
  1,000 automations due at once had all been fired after about 100 seconds with one
  worker, after about 50 to 65 with three ([fact sheet](STECKBRIEF.md#automatisierung-m7));
  `HerdAutomationsLagging` reports a backlog of more than three minutes. At most
  `HERD_AI_AUTOMATIONS_MAX` automations per person. The history of terms is kept 90
  days, recorded events 7 days; events still waiting for the end of their quiet period,
  and everything an open run still reads, are kept. Budgets apply per UTC day; every
  running run can exceed a limit by one call. On update, replace the workers first: a
  worker of the previous release leaves heartbeats and event rules due. Details:
  [`docs/AI-AGENTS.md`](AI-AGENTS.md#automations-in-the-worker-m7), [`docs/AI.md`](AI.md),
  [`docs/WIKI.md`](WIKI.md).
- **Calendar** (M10): no setting is required (`HERD_CALENDAR_*` have defaults). In the
  worker, besides the reminders (in the due loop), two loops of their own run: fetching
  subscriptions (2 at once, up to 3 database connections) and syncing linked calendars
  (4 accounts at once, up to 5 connections); both from the worker's pool, both without a
  connection while they wait for a server outside. Outward they go through the SSRF
  guard to the subscriptions' addresses, to the Google Calendar API and to CalDAV
  servers (private hosts only from `HERD_CALENDAR_ALLOWED_HOSTS`; in the chart only with
  `networkPolicy.aiEgress`). Subscriptions, linked accounts and "busy only" feeds need
  `HERD_SECRET_KEY`, the Google app `HERD_PUBLIC_URL`. Metrics and the alerts
  `HerdCalendarSyncFailing`, `HerdCalendarSyncLag`, `HerdCalendarRemindersLate` and
  `HerdCalendarSubscriptionsFailing`: [`docs/CALENDAR.md`](CALENDAR.md#operation).
- **Drive and mail** (M11): no setting is required (`HERD_DRIVE_*`, `HERD_MAIL_*` have
  defaults, in the chart `drive.*` and `mail.*`); both are off until the administration
  switches them on under "Integrations". Connections and mailboxes need
  `HERD_SECRET_KEY`, Google apps `HERD_PUBLIC_URL` (a callback address of its own per
  app: with the calendar, three to enter at Google). API and worker reach Google
  through the SSRF guard (in the chart `networkPolicy.aiEgress`) and the mail servers
  directly over TCP on 993, 143, 465 and 587 (private hosts and other ports only from
  `HERD_MAIL_ALLOWED_HOSTS`; in the chart `mail.egress`), never through the proxy. The
  worker polls team mailboxes with the intake switched on (a loop of its own, up to 8 at
  once). Microsoft mailboxes do not work. Metrics and the alerts `HerdMailPollLagging`,
  `HerdMailboxesFailing`, `HerdMailSendUnknown`, `HerdMailIntakeSkipping` and
  `HerdDriveAccountsFailing`: [`docs/MAIL.md`](MAIL.md#operation),
  [`docs/DRIVE.md`](DRIVE.md#operation).
- **MCP** (M8): `/mcp` is stateless Streamable HTTP (one JSON response per `POST`, no
  sessions, no streams) on the API's public port; every node serves every request. The
  proxy passes `Authorization` through and sets no `Origin` (`/mcp` refuses requests with
  `Origin`). Without the organisation's switch (AI administration, default off) nobody
  has tokens, and `/mcp` answers 401. Per token at most `HERD_MCP_RATE_PER_MINUTE` calls
  per minute; measured about 25–45 ms per call alone and 45–70 calls per second with 10
  clients on one process ([fact sheet](STECKBRIEF.md#mcp-m8)). Outgoing, the API (tool
  lists, OAuth renewal) and the worker (runs) call external MCP servers only through
  the SSRF guard or `HERD_AI_EGRESS_PROXY`; private hosts only when
  `HERD_MCP_ALLOWED_HOSTS` names them. OAuth needs `HERD_PUBLIC_URL` and
  `HERD_SECRET_KEY`. A run sends at most `HERD_MCP_MAX_CALLS_PER_RUN` external calls;
  they count toward no budget. Details, metrics and alerts:
  [`docs/MCP.md`](MCP.md#operation).
- **The chart's bundled PostgreSQL** (`postgresql.enabled`, default `true`) is meant for
  trying things out: one pod, no replication, no backup. In production set
  `postgresql.enabled=false` and an external database. The chart generates its password
  once and afterwards reads it from the cluster with `lookup`. Anyone who rolls out with
  `helm template` (Argo CD, Flux) gets a new password at every render, which no longer
  matches the data volume: there, set `database.existingSecret` to a Secret you created
  yourself.
- **Deadlocks** (deadlock, serialisation failure; SQLSTATE `40P01`, `40001`): the
  database has rolled the transaction back completely; the API answers 409
  `conflict.retry` with `Retry-After: 1`, and the request may simply be repeated (log
  `db.conflict_retry` with the SQLSTATE); the web interface repeats it once by itself
  (after `Retry-After`, at most 2 s). Taking a ticket away from an agent gives the same
  answer when a step of its run holds the ticket's row longer than 0.5 s. A step of an
  agent run is repeated once on a deadlock (`runs.step_retried`).
- **Rollouts**: when ending, an API pod waits 5 s (`preStop`) until it has been taken out
  of the endpoints, and then has up to 30 s to finish running requests
  (`terminationGracePeriodSeconds: 35`).
- **Migration job**: only with an external database is it a Helm hook
  (`pre-install,pre-upgrade`). With the bundled PostgreSQL it is an ordinary job per
  release revision, because the hook would run before the database; until it is done,
  the API pods are not ready (one that cannot reach the database yet restarts). A pod
  that started before the migration afterwards creates the first owner from the
  environment or opens the setup without a restart
  ([`SIGN-IN.md`](SIGN-IN.md#the-first-person)).
- **Migrations and `/ready`**: a pod is ready when the database is at the head of its
  code or at a revision its code does not know (a newer version has migrated ahead). It
  is not ready without a revision or at a known older one. That is why migrations must be
  compatible with the previous version: expand first, contract one version later at the
  earliest. `backend/alembic/RELEASED` names the revision of the last release (with
  1.7.0 `f6c1b8d3e9a2`, with 1.6.0 `b7d2f4a8c6e1`, with 1.5.0 `d4b8f2a6c1e3`, with 1.4.0 `a7c1e5d9f3b8`, with 1.2.0 and 1.3.0 `a4c6e8b0d2f7`; set it to the head when tagging,
  `release.yml` checks it). `scripts/check_migrations.py` (CI job `backend`) refuses
  dropping, renaming and type changes in every later revision (`drop_*`,
  `rename_table`, `alter_column(type_=…/new_column_name=…)`, `op.execute` with
  `DROP`/`RENAME`), unless the revision declares `contract_of = "<revision>"` and that
  one already belongs to the release; also exactly one head.
- **Alert `HerdNotReady`** needs kube-state-metrics (`kube_pod_status_ready`,
  `kube_pod_container_info`). Without kube-state-metrics it never fires.
- **Port 9090** (`/health`, `/ready`, `/metrics`) has no sign-in; only the network
  protects it (Compose does not publish it, in the chart no ingress, optionally
  `networkPolicy.internalFrom`). The internal collab interface `/internal/*` on the same
  port additionally requires the header `X-Herd-Internal-Token` equal to
  `HERD_INTERNAL_TOKEN` (at least 32 characters, for instance `openssl rand -hex 32`; the
  API and the collab process need the same value). Without a token set, `/internal/*`
  always answers 503 (`internal.disabled`), and live editing is off.
- **Metrics of the role `convert` under Compose:** with `compose.convert.yml` its port 9090
  can be reached only from the network `convert`, which has no way out; a Prometheus in
  the default network does not get its metrics (join it to `convert` as well if you want
  them). The lane's backlog and lag (`herd_conversion_docling_backlog`,
  `herd_conversion_docling_lag_seconds`) come from the worker and stay, and with them the
  alert `HerdDoclingLagging`.
- **Live editing**: browsers connect by WebSocket to
  `/collab/<page-id>?generation=<collab_generation>` on the public port; the API checks
  the origin (equal to that of `HERD_PUBLIC_URL`, without it equal to the requested
  host; otherwise HTTP 403), the session cookie, visibility, `page.edit` and the
  generation like the REST API, and only then passes frames on to the collab instance the
  page is bound to (each announces its address `HERD_COLLAB_ADVERTISE_URL`; in role
  `all` the child process on `127.0.0.1`; several instances: `docs/WIKI.md`, "Several
  collab instances"). Refusals use close codes the browser can read: 4401 (no valid
  session), 4403 (no right, or right withdrawn), 4404 (page not visible), 4409 (the
  generation has ended: reload the page), 4413 (state or Markdown too large for live
  editing; the browser offers the Markdown editor), 4400 (save refused for another
  reason), 4422 (`collab.not_roundtrip_safe`: the live editor would change the meaning
  of the Markdown, see `docs/WIKI.md`; the browser offers the Markdown editor), 4429 (too
  many connections of this sign-in or person: at most 3 per page and 10 in all per
  sign-in, 20 per person across all her sign-ins and never more than a quarter of all
  200, adjustable in the collab process with `HERD_COLLAB_MAX_PER_PAGE`,
  `HERD_COLLAB_MAX_PER_SESSION` and `HERD_COLLAB_MAX_PER_PERSON`), 4507 (the collab
  process is keeping to its memory budget: try again later or use the Markdown editor;
  the browser does not reconnect by itself), 4502/4503 (no collab instance reachable,
  the browser keeps trying, or off), 4504 (checking and connecting took longer than
  10 s), 4408 (the browser did not join the document within 10 s, or the connection sent
  nothing for 15 minutes, `HERD_COLLAB_IDLE_MINUTES`; an open editor reports its
  presence every 15 s), 1013 (try again later); on 4408, 4504 and 1013 the browser
  reconnects by itself. Saving happens at most every 2 s, at the latest after 10 s;
  every 5 s the collab process checks generation and rights. A save in Markdown mode,
  restoring, moving and the trash end the running live session (4409). If only the
  sign-in ends (signing out, expiry), that is not a withdrawal: what the person typed is
  saved at once under her name, then only her connection is closed with 4401; the others
  keep working in the same generation. For this, an ended session stays in
  `user_session` for an hour (expired) before a sign-in tidies it away. Anyone who
  leaves a page with unsaved changes is saved at once, and signing out waits up to 3 s
  until the live editor has transmitted everything. If someone loses the right (role,
  deactivation, being signed out by the administration or a password change), their
  connection is closed with 4403; if they still had unsaved changes, the generation
  ends, so that no other browser plays them back in (the others get 4409, their unsaved
  changes are lost). A live state has at most 5 MiB, a WebSocket frame at most a whole
  state (5 MiB + 64 KiB), its Markdown at most 200,000 characters; the collab process
  checks this before every change, not only when saving: whoever sends a change that
  goes beyond it is disconnected with 4413, the change reaches nobody, the others keep
  working. The gauge `herd_collab_connections` shows open connections,
  `herd_collab_saves_total{result}` the saves (`unrepresentable`: a state that could not
  be saved as Markdown, see `docs/WIKI.md`).
- **Collab instances (since M9b).** A live document lives in the memory of exactly one
  collab instance: each page is bound to one in PostgreSQL (`collab_page_owner`, without
  Redis), and the API's relay sends all of the page's connections there. Each instance
  announces itself every 5 s with `HERD_COLLAB_ADVERTISE_URL` and counts as gone after
  15 s of silence. The chart sets `collab.replicas` (default 1, then `Recreate`; from 2
  `RollingUpdate` with `maxUnavailable: 0` and a PodDisruptionBudget),
  `compose.nodes.yml` starts `collab-a` and `collab-b`. When an instance is ended
  (SIGTERM), it saves, closes with 1012 and releases its pages; the browsers land on
  another one in about a second. If it crashes, its pages are free after 15 s (measured
  up to the new binding: [`docs/demo/m9.md`](demo/m9.md) (German)); unsaved changes of
  the last seconds (at most 10 s) are played back in by a browser that is still open
  when it reconnects; if it is closed, they are lost. Details:
  [`docs/WIKI.md`](WIKI.md#several-collab-instances-since-m9b). In Compose
  (`HERD_ROLE=all`) the collab process is a child process of the API; from its
  environment it inherits only `PATH`, `HOME`, `LANG`, `LC_ALL`, `TZ`, `NODE_*` and
  `HERD_COLLAB_*` and gets the token and the public URL in addition, never the database
  credentials or other secrets of the API. If this child process ends (for instance
  because the kernel ends it for lack of memory), the whole app exits with code 3, and
  the orchestrator (`restart: unless-stopped`, Kubernetes) restarts it; so live editing
  is never silently off.
- **Memory of the collab process.** A large page opened live costs it a multiple of its
  stored size (measured: 190,000 characters of text about 18 MB, 5,000 table cells about
  25 MB). It therefore loads no further page if its estimate of the loaded documents
  would exceed `HERD_COLLAB_MEMORY_BUDGET_MB` (default 400); whoever opens it reads "The
  visual editor is busy right now" (4507) and can reload or use the Markdown editor.
  Tables of a page have at most 5,000 cells live. Each check (opening, saving) may take
  at most `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` (10). Rule of thumb for the memory limit:
  (130 MB + 250 MB per check thread + budget) / 0.8, with the defaults 975 MB; the chart
  and `compose.nodes.yml` set 1Gi. Metrics: `herd_collab_memory_estimate_bytes`,
  `…_budget_bytes`, `…_refusals_total`, `herd_collab_documents` on the port of the
  collab process (`/metrics`; in role `all` also on 9090). Details:
  [`docs/WIKI.md`](WIKI.md).
- **WebSocket behind an ingress or reverse proxy.** Live editing is a WebSocket on
  `/collab/<page-id>` on the public port; it stays open as long as someone is editing.
  The API sends a ping every 20 s, so any idle timeout of 30 s or more is enough.
  ingress-nginx and Traefik pass the upgrade through without any setting (ingress-nginx:
  `proxy-read-timeout` default 60 s, fits); AWS ALB: idle 60 s, fits; HAProxy:
  `timeout tunnel` applies, not `timeout client`. **GKE ingress** limits, through the
  BackendConfig (`timeoutSec`, default 30 s), the whole duration of a WebSocket
  connection, not only the idle time: there set `timeoutSec` to about 3600, otherwise the
  editor reconnects every 30 s. A nginx of your own in front needs
  `proxy_http_version 1.1` and the headers `Upgrade` and `Connection`. Examples:
  [`docs/WIKI.md`](WIKI.md#operation-behind-a-reverse-proxy). These notes follow the
  controllers' documentation; only direct access and Compose have been tried here.
- **Keep-alive.** The app closes idle HTTP connections only after
  `HERD_KEEP_ALIVE_SECONDS` (default 150, allowed 5 to 3600; Uvicorn out of the box:
  5 s). Rule: **longer than the proxy's idle timeout towards its upstreams.** With 150 s,
  nginx and ALB (60 s), Traefik (90 s) and Caddy (120 s) fit; Google load balancers keep
  backend connections for 600 s (there about 620), a raised ALB timeout needs a value
  above it. So the proxy always closes first, and no request hits a connection the app is
  just closing (otherwise an occasional 502).
- **Size limits at the ingress:** the app accepts at most 1 MiB per request
  (`HERD_MAX_BODY_BYTES`), attachments up to 25 MiB (`HERD_ATTACHMENT_MAX_BYTES`, only
  `POST /api/pages/<id>/attachments`) and imports up to 100 MiB
  (`HERD_IMPORT_MAX_BYTES`, only `POST /api/spaces/<id>/import`). An ingress in front
  must let at least the largest of these through, otherwise it answers 413 before the
  app: ingress-nginx `nginx.ingress.kubernetes.io/proxy-body-size: 100m` (default 1m; so
  in `ci/production-values.yaml`), nginx `client_max_body_size 100m`. The app checks its
  limits per route itself. A WebSocket frame of live editing has at most 5 MiB + 64 KiB
  (a whole live state). While the body of an upload or import arrives, the app holds no
  database connection; if no further piece arrives for `HERD_BODY_READ_TIMEOUT_SECONDS`
  (default 30) or the whole body takes longer than `HERD_BODY_TOTAL_TIMEOUT_SECONDS`
  (default 900), it answers 408 `request.timeout`.
- **NetworkPolicy** is off by default. Switched on, an empty
  `networkPolicy.internalFrom` lets nobody onto port 9090 except the collab process, so
  not Prometheus either: enter Prometheus there. Only the API pods reach the collab
  process (port 1234); it may itself go only to DNS and port 9090 of the API. With an
  external database it needs an egress rule to it (`networkPolicy.egress`), for AI
  providers `networkPolicy.aiEgress` (API and worker), for OIDC providers `oidc.egress`
  (API only), for the offsite backup `backup.offsite.egress` (only the backup job).
- **Image for linux/amd64 only.** arm64 would need cross builds of the Node and uv
  stages.
- **Trivy** checks the image with `ignore-unfixed`: unfixable CVEs of the Debian base do
  not fail the CI; fixable HIGH/CRITICAL ones do.
- **Tool versions of the CI** (helm, kubeconform, promtool, pip-audit, uv) are pinned with
  checksums and raised by hand; Renovate does not cover them.
- **CSP** allows `style-src 'unsafe-inline'`, because Radix (react-remove-scroll) inserts
  a `<style>` with runtime values. Scripts stay restricted to `'self'`. The WebSocket
  connection of live editing goes to the same host and falls under `default-src 'self'`
  (checked in Chromium without a violation); the CSP stays unchanged. Every other
  response (API, errors, downloads) carries a CSP of its own, stricter
  (`default-src 'none'`, `frame-ancestors 'none'`, attachments also `sandbox`); only
  Swagger UI outside production has none ([`SECURITY.md`](SECURITY.md)).
- **HSTS** (`max-age=31536000; includeSubDomains`) comes only on responses over https
  (directly or through `X-Forwarded-Proto` of a trusted proxy) and also applies to
  subdomains of the host the app runs under. If it runs directly under a domain whose
  subdomains still need http, it belongs on a subdomain of its own (`wiki.example.com`).
- **Sign-in load**: password checking (argon2id, 64 MiB, 4 lanes) runs in worker
  threads, at most `HERD_PASSWORD_HASH_CONCURRENCY` (default 2) at once per process; each
  needs 64 MiB. At most `HERD_PASSWORD_HASH_QUEUE` (default 16) requests per process
  wait for a slot, further ones get 429 at once (`server.busy`, `Retry-After: 1`).
  Waiting and checking requests hold no database connection and no lock. Before this
  change (in the event loop) a pod managed about 15 sign-ins per second on the measuring
  machine (see the [fact sheet](STECKBRIEF.md)); this has not been measured again.
- **Size of the request body**: at most `HERD_MAX_BODY_BYTES` (default 1048576, 1 MiB)
  per request, for every path; larger ones get 413 (`request.too_large`) before anything
  buffers the body: at once for a too large `Content-Length`, otherwise (chunked) while
  reading, from the first piece above the limit. An ingress in front may be set larger or
  equal (ingress-nginx: `proxy-body-size`, default 1m); in the chart settable through
  `api.env`.
- **Attachments**: files are kept under `HERD_DATA_DIR` (default `/data`; for local
  development set it to a writable directory), once per organisation and content
  (`attachments/<org_id>/<sha256>`). Several API replicas need the same volume (Compose:
  `app-data`, Helm: `<release>-data`, see above). With `HERD_STORAGE=s3` they are kept
  in an S3-compatible bucket instead (`HERD_S3_ENDPOINT`, `HERD_S3_REGION`,
  `HERD_S3_BUCKET`, `HERD_S3_PREFIX`, `HERD_S3_ACCESS_KEY_ID`,
  `HERD_S3_SECRET_ACCESS_KEY[_FILE]`; Compose `compose.s3.yml`, Helm `s3.*`; moving with
  `python -m app.ops storage copy --to s3`, see
  [`docs/BACKUP.md`](BACKUP.md#attachments-in-s3)). The image creates `/data` with owner
  10001, so that a new named volume there is writable; the root file system stays read
  only. An attachment has at most `HERD_ATTACHMENT_MAX_BYTES` (default 26214400,
  25 MiB); only the upload route accepts bodies that large, and an ingress in front must
  allow as much there (ingress-nginx: `proxy-body-size`). An upload is buffered in memory
  up to 1 MiB, above that in a temporary file under `HERD_DATA_DIR/tmp` (not `TMPDIR`,
  which in Compose is a `tmpfs` in memory). The files are nameless or deleted at once;
  whatever is left over anyway is removed at start once it is older than 24 hours.
  Allowed are PNG, JPEG, GIF, WebP, PDF, TXT, Markdown, CSV, JSON, HTML, DOCX, XLSX, PPTX
  and ZIP, recognised by their content; SVG is refused, HTML is served only as a
  download (`application/octet-stream`, never shown; the rule in
  [WIKI.md](WIKI.md#versions-trash-tags-attachments-search)). The worker converts text,
  Markdown, CSV, HTML, PDF and Office attachments to Markdown and writes them briefly to
  `HERD_DATA_DIR/tmp` for it; in the chart it has an `emptyDir` of its own there when
  there is no shared file storage ([WIKI.md](WIKI.md#attachments-as-markdown-since-m5-rest)).
  Scans and the tables of PDFs are read by the optional role `convert`, a container of
  its own with about 5 GiB of memory (settings, models, alert:
  [WIKI.md](WIKI.md#pdf-and-office-files-the-role-convert)).
  A file is deleted only after
  the transaction that deleted its last attachment has finished; if deleting fails after
  that, the file stays unused (never an attachment without a file).
- **Import and export**: a space can be exported as a Markdown ZIP (one `.md` per page
  with front matter `title`, `status`, `tags`, attachments under `_attachments/`) and
  imported again (right `space.manage`). The ZIP file may be at most
  `HERD_IMPORT_MAX_BYTES` (default 104857600, 100 MiB) packed (adjust the ingress here
  too), and hold at most 2,000 entries and 200 MB unpacked; entries with `..`, an
  absolute path or as a symlink are skipped. An import runs in one transaction; 2,000
  pages take about 11 s as measured (without attachments, local PostgreSQL), and an
  ingress timeout must cover that. Import and export use the same temporary files under
  `HERD_DATA_DIR/tmp`. The export lists in `_attachments/manifest.json` which attachment
  each file was; the import makes links `/api/attachments/<id>` to attachments brought
  along point to the new ones. Links to other attachments (not in the archive, refused on
  import, another host) stay.
- **Wiki diff**: a comparison of two page versions compares at most
  `HERD_DIFF_MAX_LINES` (default 20000) lines, both versions together; above that the API
  answers 422 (`page.diff_too_large`). The computing time grows with the lines and runs
  in a worker thread.
- **Sessions and second factor (since M9b):** a session lasts at most
  `HERD_SESSION_TTL_HOURS` (168) and already ends after `HERD_SESSION_IDLE_HOURS` (24;
  `0` = off) without use; requests a tab makes by itself without input do not count
  (chart `api.sessionIdleHours`). Every person sees and ends her sessions in the profile
  ("Signed-in devices"). TOTP is optional; for a person with TOTP,
  `POST /api/auth/login` answers 202, and only `POST /api/auth/login/second-factor`
  opens the session. 10 wrong codes in 24 hours lock the second factor for an hour. TOTP
  needs `HERD_SECRET_KEY`. Details: [`docs/SIGN-IN.md`](SIGN-IN.md).
- **Maintenance mode (since M9b):** during a restore, `/api/*` and `/mcp` answer 503
  `maintenance.active` (`Retry-After: 30`), except `GET /api/maintenance`; the interface
  shows a maintenance page, the worker pauses, live editing closes with 4503. If
  maintenance hangs after an abort, `python -m app.ops maintenance off` ends it
  ([`docs/BACKUP.md`](BACKUP.md#restoring-into-a-running-installation-maintenance-mode)).
  Backups in the administration need `HERD_BACKUP_DIR` in API and worker too; uploaded
  archives may be at most `HERD_BACKUP_UPLOAD_MAX_BYTES` (2 GiB), and a proxy in front
  must let that through.
- **Changing the internal token (since M9b):** during a change the API also accepts
  `HERD_INTERNAL_TOKEN_PREVIOUS` (or `…_PREVIOUS_FILE`); the procedure is in
  [`docs/WIKI.md`](WIKI.md#changing-the-internal-token).
- **Sign-in limits**: per client address `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` (default
  30) attempts per minute, whatever the e-mail; per address and e-mail
  `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` (default 5) failed attempts; only finished failed
  attempts count, simultaneous correct sign-ins all get through (an attempt waits at most
  5 s until the running ones are decided). An IPv6 address counts with its /64 prefix (a
  connection usually has a whole /64), an IPv4 address on its own; the audit log records
  the full address. The client address is right only if the reverse proxy is in
  `HERD_FORWARDED_ALLOW_IPS`; otherwise all clients share the proxy's address.
- **Setup code**: wrong codes of the setup wizard (`/setup`, only as long as nobody
  exists yet) likewise count per client address, at most
  `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` (default 30) per minute, above that 429
  `setup.limited`, also for the right code; there is deliberately no limit across all
  addresses. If the reverse proxy is not in `HERD_FORWARDED_ALLOW_IPS`, it does not pass
  on people's addresses, and everyone counts as the proxy's address: whoever then sends
  30 wrong codes a minute also keeps the operator with the right code out. Remedy: enter
  the proxy in `HERD_FORWARDED_ALLOW_IPS` (the Docker server stack already trusts the private
  networks) or create the first person through `HERD_BOOTSTRAP_ADMIN_*`.
- **Write limit per person (since M9b):** per person and minute at most
  `HERD_WRITE_RATE_PER_MINUTE` (default 120) writes to content (pages, messages,
  reactions, tickets, proposals, tags, calendars) and, separately,
  `HERD_UPLOAD_RATE_PER_MINUTE` (default 30) uploads (attachments, copies of a Drive file
  as an attachment, imports); counted in PostgreSQL across all nodes, above that 429
  `rate.limited` with `Retry-After`. An agent has its own counter, just as large; a tool
  above it writes nothing and reports `rate.limited`. Reading, read markers,
  administration and settings do not count. The load test mix (200 people) stays far below
  it; scripts that create in bulk (demo data, `loadsetup.py`) wait the given time on 429.
  Metric `herd_rate_limited_total{area}` (`write`, `upload`); chart
  `writeLimit.perMinute`, `writeLimit.uploadsPerMinute`. Details:
  [`SECURITY.md`](SECURITY.md).
- **Virus scan (optional, since M9b):** `HERD_CLAMAV_ADDRESS` (`host:port` of a `clamd`
  of your own, not bundled; chart `virusScan.clamavAddress`, network release
  `virusScan.egress`) checks attachments, wiki and skill imports before storing (not
  uploaded backup archives); a find is 422, a scanner not available 503 (fail closed).
  Empty (default): no scan. Details: [`WIKI.md`](WIKI.md).
- **Worker and outbox (since M3):** every changing action writes, in its transaction, an
  event (IDs only) into `event_outbox`; the worker distributes it to notifications,
  system messages of the page and ticket discussions and live delivery. Up to M7 without
  DBOS (plan M3, decision 1). `HERD_ROLE=worker` has only the internal port (`/ready`
  reports whether its loop runs, reaches the database and makes progress within four time
  limits); `HERD_ROLE=all` contains the worker and shares the database pool with it. Every
  handler works off a lane of its own (since review M4 P3): a hanging handler does not
  hold up the others, a batch is one transaction, a worker manages a good 400 events per
  second. For that it needs up to one database connection per handler (currently five)
  plus distribution, metrics and LISTEN; a database limit `max_connections` must plan for
  that per worker replica. Several workers are safe (separate rows, delivery at least
  once, effect exactly once, idempotent handlers). Without a running worker no messages
  are lost, but nothing arrives live, and notifications and system messages stay away
  until a worker runs. Every handler call has a time limit
  (`HERD_WORKER_HANDLER_TIMEOUT_SECONDS`, default 30 s; also as the transaction's
  `lock_timeout` and `statement_timeout`); exceeding it counts as a failed attempt.
  Failing handlers are repeated per event with a waiting time (up to 5 minutes), given up
  after 10 attempts (`outbox.failed`). Metrics (only from processes with a worker, every
  10 s from the database): `herd_outbox_pending`, `herd_outbox_oldest_pending_seconds`,
  `herd_outbox_failed`, `herd_worker_last_pass_timestamp_seconds`, plus
  `herd_outbox_dispatch_total{handler,result}`. Distributed events are deleted after 7
  days. Details: [`docs/MESSAGING.md`](MESSAGING.md#worker-and-outbox).
- **Live delivery (SSE) behind an ingress or reverse proxy:** `GET /api/stream` stays open
  as long as the tab is open. The proxy must not buffer or compress the response (the app
  sends `X-Accel-Buffering: no`), and its read timeout must be above the heartbeat's 15 s
  (recommended 1 h, ingress-nginx
  `nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"`). HTTP/2 to the browser,
  otherwise every tab takes one of the 6 HTTP/1.1 connections per host. Per sign-in at
  most 5 and per person at most 10 connections **per API process** (429
  `live.too_many_streams`); behind a load balancer the limits apply per pod. Sticky
  sessions are not needed: every API pod listens with a database connection of its own
  (outside the pool) on `herd_live` and checks, per batch of arrived events (up to 200),
  with at most two queries who may see what. If the oldest waiting event lies more than
  `HERD_LIVE_MAX_LAG_SECONDS` (default 5 s) back, the pod discards the queue and sends
  everyone `resync` (metrics `herd_live_queue_depth`, `herd_live_delivery_lag_seconds`,
  `herd_live_resyncs_total{reason}`). On SIGTERM the API ends its connections first, the
  browsers reconnect after 5 s and reload; missed events are not replayed. Examples:
  [`docs/MESSAGING.md`](MESSAGING.md#operation-behind-a-reverse-proxy).
- **Database connections:** in addition to the pool, each API process has a permanent
  LISTEN connection, each worker one more (worker: two from the pool during a
  distribution). Size the database's `max_connections` accordingly.
- **Live delivery on changed rights (M3):** whoever is added to a space, removed from it
  or changed in role (directly or through a group) gets `access.changed` at once
  (without IDs) and reloads; the participants of a direct message into which the
  administration takes a look get `dm.inspected` at once. The browser bundles updates for
  250 ms. The kind of a space (open/team) never changes.
- **Looking into direct messages** (`dm.inspect`, owners and administrators only): a
  reason of 10 to 500 characters, 60 minutes, read only, only for the person who began
  it; audit `dm.admin_lookup` (list of a person's conversations) and `dm.admin_access`
  (with the reason). Otherwise administrators have no right in other people's direct
  messages, not in the search either.
- **Administrators in other spaces, without a record in lists:** whoever opens a team or
  personal space she does not belong to by name (a page, a ticket, a channel, a search
  with `space_id`) is recorded (`space.admin_access`, once per admin, space and day).
  Lists across all spaces record nothing (a decision since M1, `tests/test_audit.py`):
  the global search (`GET /api/search` without `space_id`) shows an administrator titles
  and excerpts of pages, messages and tickets of such spaces, the ticket list
  (`GET /api/tickets`) their titles, without an entry in the audit. Calendar, Drive and
  mail show only one's own spaces in lists (whole-app review G1-1; whether search and the
  ticket list will do the same is an open product question).
- **Tickets (since M4):** keys with the fixed prefix `HC`, numbers consecutive per
  organisation. Tickets are not deleted but discarded (a status of the category
  `cancelled`); they disappear with their space. An invisible ticket answers through its
  number exactly like a free number (404 `ticket.not_found`). No ticket writes into
  channels or direct messages. A worker handles about 90 events per second here; bulk
  creation through the API (over 40 tickets per second, sustained) makes the outbox grow,
  and system messages then arrive later
  ([fact sheet](STECKBRIEF.md#tickets-m4)). No new settings. Details:
  [`docs/TICKETS.md`](TICKETS.md#operation).
- **Sprints and boards (since M4b):** two migrations, both expand only (table `sprint`,
  `work_item.sprint_id`, `work_item.status_changed_at` with a trigger); no new settings.
  Closing a sprint is one transaction with one event per moved ticket; the worker works
  them off in the lane of the system messages, other handlers do not wait for it
  (measured in the [fact sheet](STECKBRIEF.md#sprints-und-boards-m4b)). "Since the last
  working day" counts in UTC, Monday to Friday.
- **Message content** and titles or descriptions of tickets are never in the log, in
  `NOTIFY` payloads, in outbox events or in metric labels; live events carry only IDs.

## Releases and updates

A release is a tag `vX.Y.Z` (`.github/workflows/release.yml`); it publishes the image
`ghcr.io/<owner>/to-herd-cats-ai:X.Y.Z` and `:X.Y` and the chart as OCI under
`ghcr.io/<owner>/charts`. The image of the role `convert`,
`ghcr.io/<owner>/to-herd-cats-ai-convert` with the same two tags, follows once that
very image has converted real files on the runner, in a job without the right to publish;
a second one pushes it once its id is the same. Tag, version in `backend/pyproject.toml` and the chart's
`version` and `appVersion` must be equal, and the Docker server stack (`docker-compose.yml`,
`.env.example`) must name `latest` as its default, which the release publishes beside
`X.Y.Z` and `X.Y` (`deploy/helm/scripts/check-chart-version.sh`). Tagging happens only on Jan's word. The 1.0.0 state
([`docs/RELEASE-1.0.0.md`](RELEASE-1.0.0.md) (German)) was never tagged: on 18 November
2026 Jan decided that the tag comes only when the whole app is finished. The first
published release is therefore **1.1.0**
([`docs/RELEASE-1.1.0.md`](RELEASE-1.1.0.md) (German), final package decision 18):
its tag `v1.1.0` has stood on the commit `f1d3b02` since 24 December 2026, that of
**1.2.0** ([`docs/RELEASE-1.2.0.md`](RELEASE-1.2.0.md) (German)) on `4495eff` since
25 December, and that of **1.3.0** ([`docs/RELEASE-1.3.0.md`](RELEASE-1.3.0.md) (German))
on `6fc2d11` since the same day; that of **1.4.0**
([`docs/RELEASE-1.4.0.md`](RELEASE-1.4.0.md) (German)) on `ee5948a` since 26 December,
that of **1.5.0** ([`docs/RELEASE-1.5.0.md`](RELEASE-1.5.0.md) (German)) on `3a7cb11` since
31 December, and that of **1.6.0** ([`docs/RELEASE-1.6.0.md`](RELEASE-1.6.0.md) (German)) on
`86e92ce` since 1 January 2027. The next is **1.7.0**
([`docs/RELEASE-1.7.0.md`](RELEASE-1.7.0.md) (German)):
versions and chart are set to it, `RELEASED` names `f6c1b8d3e9a2`; Jan sets the tag `v1.7.0` on the commit of `main` that
carries them. What comes after it is collected in
[`docs/RELEASE-NEXT.md`](RELEASE-NEXT.md) (German).

**Before tagging, by hand:**

1. Set `backend/alembic/RELEASED` to the head revision
   (`cd backend && uv run alembic heads`) and include it in the commit the tag carries.
   `release.yml` does not set it, but checks it: if the file at the tag does not name the
   one head (`python -m scripts.check_migrations --require-released-head`), the release
   stops before anything is published.
2. Look up the four libraries of the image `convert` that no scanner names
   (`Dockerfile.convert`): Tesseract, Leptonica and `tini` for a newer release with
   security fixes (version, hash and licence text go together), libxslt for an open
   Debian advisory (its source comes from Debian at build time, the build only has to be
   a fresh one; `/app/licenses/convert/besides/libxslt-SOURCE.txt` in the image names the version).
3. Raise the versions (pyproject, `Chart.yaml` `version` and `appVersion`), all check
   commands green, then tag. The Docker server stack follows by itself: its default is
   `${HERD_IMAGE_TAG:-latest}`, and `release.yml` pushes every release as `latest` too.

**Migration rule:** from a release on, migrations only expand, so that a pod of the
previous version keeps running with the new schema (`/ready` stays ready when the
database is at a newer, unknown revision). `scripts/check_migrations.py` refuses
dropping, renaming and type changes in every revision after `RELEASED` (`drop_*`,
`rename_table`, `alter_column(type_=…/new_column_name=…)`, `op.execute` with
`DROP`/`RENAME`). Contracting is possible one release later at the earliest, in a
revision with `contract_of = "<revision>"`, and only for a revision that already belongs
to the release. Exactly one head. **Only one process migrates at a time** (the migration
job, or the one container with role `all`): a second `alembic upgrade` that waits for
the schema lock ends in a deadlock with the concurrent index build `CONCURRENTLY`, and
one of the two aborts (whole-app review G3-3).

**Updating an installation:**

1. Back up first: `python -m app.ops backup run` (Compose:
   `docker compose exec backup python -m app.ops backup run`; Kubernetes: create a job
   from the CronJob, `kubectl create job --from=cronjob/<release>-backup …`).
2. Change the image or chart version. Compose: the image is built from the checkout, no
   registry holds it. So fetch the release's sources (`git fetch --tags && git
   checkout vX.Y.Z`), then in `deploy/compose` run `docker compose up -d --build --wait`
   (the app container migrates at start); a `docker compose pull` alone would bring
   nothing new. Docker server stack: set `HERD_IMAGE_TAG` or leave it empty and redeploy (the
   services pull the image at every deployment). Helm: `helm upgrade` (the migration job
   runs before the pods or as the revision's job, see
   [Operating notes](#operating-notes)). Replace the workers first if they run
   separately.
3. Going back to the previous version works only with the archive from step 1; the steps
   are in the next section.

### Going back to the previous version

If the update brought a migration (the release note says so), the previous version no longer
starts on the new database. The only way back is the backup from **before** the update, and
the **previous** version must restore it: the new one would lift the archive to its own
state while restoring, and so would `--replace`. What came into being since the update is
not in that backup.

1. While the new version is still running, back up the current state (`backup run` as
   above). Later it no longer works: the previous version does not back up a newer database
   (`backup.schema_ahead`).
2. Stop the app and the backup: `docker compose stop app backup`.
3. Set the previous version without starting it. Docker server stack: enter its number in
   `.env` (such as `HERD_IMAGE_TAG=1.6.0`). Compose reference: `git checkout v1.6.0`, then
   `docker compose build` in `deploy/compose`.
4. Empty the database, check the archive from before the update and restore it, as
   described in [`BACKUP.md`](BACKUP.md#procedure-in-compose) from "Empty the database" on,
   or in [`DOCKER-SERVER.md`](DOCKER-SERVER.md#restore), step 5. Those commands now run
   with the previous version.
5. Start: `docker compose up -d`.

The same in Kubernetes: after stopping, first set the image of the job that restores to the
previous version, then run `helm upgrade` with the previous version's chart.

**Signed out once after the update to M9:** over https the cookies have been called
`__Host-herd_session` and `__Host-herd_oidc` since M9 (ASVS V3.3.3). The old cookie
`herd_session` no longer counts there; anyone signed in over https is signed out once
after the update and signs in again. Over plain http (for trying things out) nothing
changes. Running live edits reconnect after the new sign-in; unsaved changes of the last
seconds can be lost in the process, so do not apply the update in the middle of working
hours. Also new since M9: a collab process of the previous version refuses every
connection of the new API (no transition layer); the API and the collab process belong
to the same version.
