# Settings (configuration)

**English** · [Deutsch](de/KONFIGURATION.md)

This document lists every setting of the app in one place: its name, its default, which
part of the app reads it, what it does and where you set it in each installation path.
The topic documents (for example [CALENDAR.md](CALENDAR.md) or [MAIL.md](MAIL.md))
explain how things fit together and refer here.

Most installations need only a few settings. Everything else has a default that suits a
team of up to a few hundred people.

Which values a running installation actually uses is shown in the administration under
**Administration → System** (`/admin/system`, for owners and everyone with the right to
read the audit log). The page knows only what the API process that answers it reads:
settings that only the worker, the backup service or the migration reads are shown
without a value, with a note on where they are set (for example "set in the worker"); if
everything runs in one process (role `all`), it also shows the values of the worker and
the migration. Secret values never appear there, only whether they are set; for the
backup folder it says whether it is present and writable.

![Administration → System: every setting the operator made, with its name and whether it is the default](images/tour/en/37-system.webp)

## The essentials in brief

- **One address:** `HERD_PUBLIC_URL` is the address at which people open the app. Behind
  https, `HERD_COOKIE_SECURE=true` belongs with it.
- **One key:** `HERD_SECRET_KEY` (at least 32 characters, for example
  `openssl rand -hex 32`) encrypts stored credentials. If you lose it, stored AI keys and
  calendar, Drive and mailbox access can no longer be read. Keep it apart from the
  backups ([BACKUP.md](BACKUP.md)).
- **The first person:** `HERD_BOOTSTRAP_ADMIN_EMAIL` and
  `HERD_BOOTSTRAP_ADMIN_PASSWORD` create the owner at the first start.
- **The database:** `HERD_DATABASE_URL` (without password) and the password in
  `HERD_DATABASE_PASSWORD_FILE`.

The Docker server installation sets all of this itself; there you only enter domain, e-mail
address and password ([DOCKER-SERVER.md](DOCKER-SERVER.md)).

## How to read the tables

- **Default:** the value when nothing is set; "empty" means: not set, the feature is then
  off or not needed. Sizes in KiB, MiB and GiB are given as bytes (5 MiB = `5242880`).
  "allowed" names the smallest and largest value; a value outside keeps the app from
  starting and names the setting.
- **Read by:** which part of the app reads the value.
  - **API:** the part that answers requests.
  - **Worker:** the part that works in the background (agents, reminders, syncs, mailbox
    intake).
  - **Collab:** the process for editing pages together.
  - **Commands:** the commands `python -m app.ops …` (backup, restore) and
    `python -m app.stack …` (setup).

  With the role `all` (the Docker server stack and the simple Compose installation) all parts run in
  one container and read the same values.
- **Compose:** "yes" when the Compose files in `deploy/compose/` take the value from the
  file `.env`. If a file is named in brackets, this applies only to that setup.
- **Chart:** the value in the Helm chart (`values.yaml`) that sets the setting. "via
  `api.env`" means: the chart has no value of its own, you set the variable yourself in
  `api.env`, `worker.env` or `collab.env`. "fixed" means: the chart sets it itself.
- **Docker server:** "yes (`.env`)" when you can enter the value in the file `.env`;
  "yes (fixed …)" when the root `docker-compose.yml` sets it itself. The Docker server installation
  deliberately takes no other values.

## Where you set values

- **Docker server:** in the project's file `.env` on the server (or where your Docker manager edits it); the allowed names are in [`.env.example`](../.env.example).
- **Docker Compose:** in `deploy/compose/.env` (template `.env.example` there) and, for
  AI keys, in `deploy/compose/ai.env`; then `docker compose up -d`
  ([deploy/compose/README.md](../deploy/compose/README.md)).
- **Helm:** in your `values.yaml` under the value in the column "Chart", secrets only as
  a reference to an existing Kubernetes Secret
  ([chart README](../deploy/helm/to-herd-cats-ai/README.md)).
- **Started by hand** (development): as an environment variable or in `backend/.env`.

Every setting begins with `HERD_`. After a change, restart the affected processes; the
app reads the values only at start.

## Names you choose yourself

Two families of names are not fixed; you create them yourself:

- `HERD_AI_<NAME>`: a key of an AI provider that an AI connection refers to as
  `env:HERD_AI_<NAME>` (for example `HERD_AI_OPENAI_KEY`). The key then exists only in
  the environment, never in the database. Names that are already a setting in this list
  (such as `HERD_AI_EGRESS_PROXY`) are blocked as references. More in [AI.md](AI.md).
- `HERD_OIDC_<NAME>`: the secret of a sign-in provider (for example
  `HERD_OIDC_GOOGLE_SECRET`), which the provider refers to as `env:HERD_OIDC_<NAME>`.
  More in [SIGN-IN.md](SIGN-IN.md).

In Compose both belong in `deploy/compose/ai.env` (template `ai.env.example`), in the
chart in the Secrets `ai.existingSecret` and `oidc.existingSecret`. The Docker server
installation does not take them; there you store keys encrypted in the administration.

## What the image sets

The Docker image sets some values differently from the default in the code, so that it
runs correctly without further input: `HERD_ENVIRONMENT=production`,
`HERD_STATIC_DIR=/app/static`, `HERD_PUBLIC_PORT=8080`, `HERD_INTERNAL_PORT=9090` and
`HERD_COLLAB_SCRIPT=/app/collab/server.mjs`. Do not change them.

**Never `HERD_ENVIRONMENT=test` in operation:** this value switches on test routes that
let anyone create data without signing in.

## Basics and address

Which part of the app runs in a process, at which address it can be reached and what it logs.

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_ROLE` | `all`; allowed `api`, `migrate`, `all`, `collab`, `worker` | API, Worker, Collab start, Commands | Which parts a process runs: `all` (everything in one container), `api`, `worker`, `collab` or `migrate`. | yes | fixed: the matching role per Deployment | yes (fixed: `all`) |
| `HERD_PUBLIC_URL` | empty | API, Collab | The address at which people open the app (`https://…`, without a path); needed for sign-in through Google and other providers, calendars and returns. | yes | `publicUrl` | yes (fixed: `https://` and `DOMAIN`) |
| `HERD_PUBLIC_PORT` | 8080 | API | Port on which the app accepts requests from outside inside the container. | – | fixed: 8080 | – |
| `HERD_INTERNAL_PORT` | 9090 | API, Collab | Port for internal queries: readiness, metrics and the live editing interface; never expose it. | – | fixed: 9090 | – |
| `HERD_KEEP_ALIVE_SECONDS` | 150; allowed 5 to 3600 | API | How long an idle connection stays open; choose it longer than the idle timeout of a proxy in front. | – | via `api.env` | – |
| `HERD_FORWARDED_ALLOW_IPS` | `127.0.0.1` | API | From which addresses (proxies) the app takes the forwarded real address of people; important for blocks after failed attempts. | yes | `api.forwardedAllowIps` | yes (`.env`) |
| `HERD_COOKIE_SECURE` | `false` | API | Sends the sign-in cookie only over https; always switch it on behind https (required in production with an https address). | yes | `api.cookieSecure` | yes (fixed: `true`) |
| `HERD_ENVIRONMENT` | `development`; the image sets `production` | API | Mode of operation; the image sets `production` (hides the API documentation). `test` switches on test routes: never in operation. | – | – (the image sets production) | – |
| `HERD_STATIC_DIR` | empty; the image sets `/app/static` | API | Folder with the built interface that the app serves itself; the image sets `/app/static`. | – | – (from the image) | – |
| `HERD_LOG_FORMAT` | `json`; allowed `json`, `text` | API, Worker, Collab start, Commands | Form of the log lines: `json` for collecting systems, `text` for reading on screen. | – | via `api.env` and `worker.env` | – |
| `HERD_LOG_LEVEL` | `INFO` | API, Worker, Collab start, Commands | How much is logged (`DEBUG`, `INFO`, `WARNING`, `ERROR`). | yes | via `api.env` and `worker.env` | yes (`.env`) |
| `HERD_IMAGE_TAG` | Compose `local`, Docker server `latest` | Compose, Docker server | Which version of the image is started. Docker server stack: empty means the newest release (`latest`), every new deployment pulls it; a value such as `1.7` or `1.7.0` pins a version. Compose: the tag only names the image you built yourself; an update builds it anew from the release's sources (`docker compose up -d --build`, [OPERATIONS.md](OPERATIONS.md#releases-and-updates)). | yes | – (`image.tag`) | yes (`.env`) |
| `HERD_BIND_ADDRESS` | `127.0.0.1` | Compose | On which address of the server the app listens; `127.0.0.1` means: only a proxy on the same server reaches it. | yes | – | – |
| `HERD_HOST_PORT` | 8080 | Compose | Port of the server on which the app is published. | yes | – | – |
| `HERD_HOST_PORT_B` | 8081 | Compose | Port of the second API node in the setup with several nodes (`compose.nodes.yml`). | yes (`compose.nodes.yml`) | – | – |

## Database

How the app reaches PostgreSQL and with which roles. Passwords are never in the address, but in a file or a value of their own.

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_DATABASE_URL` | `postgresql+asyncpg://herd:herd@localhost:5433/herd` | API, Worker, Collab start, Commands | Address of the database (`postgresql+asyncpg://user@host:port/name`), without password. | yes | `database.url` (fixed with `postgresql.enabled`) | yes (fixed: role `herd_owner` on `db`) |
| `HERD_DATABASE_PASSWORD` | empty | API, Worker, Collab start, Commands | Password of the database role as a value; do not set it together with the file form. | yes (`compose.roles.yml`) | – (`database.existingSecret` as a file) | – |
| `HERD_DATABASE_PASSWORD_FILE` | empty | API, Worker, Collab start, Commands | File that holds the password of the database role; empty counts as not set. | yes | `database.existingSecret` (key password) | yes (fixed: `/secrets/db_owner_password`) |
| `HERD_DATABASE_SSLMODE` | empty; allowed `disable`, `allow`, `prefer`, `require`, `verify-ca`, `verify-full` | API, Worker, Collab start, Commands | Encryption to the database (`disable` to `verify-full`); also applies to backup and restore. | yes | `database.sslMode` | – |
| `HERD_DATABASE_SSLROOTCERT` | empty | API, Worker, Collab start, Commands | File with the database's certificate authority; required with `verify-ca`. | yes | `database.caSecret` | – |
| `HERD_MIGRATE_DATABASE_URL` | empty | Migration, Commands | A role of its own that owns the schema and runs the migrations; only together with a runtime role. | yes | `database.migrate.url` | – |
| `HERD_MIGRATE_DATABASE_PASSWORD` | empty | Migration, Commands | Password of the migration role as a value. | yes | – (`database.migrate.existingSecret` as a file) | – |
| `HERD_MIGRATE_DATABASE_PASSWORD_FILE` | empty | Migration, Commands | File with the password of the migration role. | yes (`compose.roles.yml`) | `database.migrate.existingSecret` | – |
| `HERD_DATABASE_RUNTIME_ROLE` | empty | Migration | Role the running app works with; after every migration it gets data rights only. | yes | `database.migrate.runtimeRole` | – |
| `HERD_APP_DB_PASSWORD` | empty (required with `compose.roles.yml`) | Compose | Password of the separate runtime role in the setup `compose.roles.yml` (`openssl rand -hex 24`). | yes (`compose.roles.yml`) | – | – |
| `HERD_DB_SUPERUSER_PASSWORD` | empty | Commands (`app.stack db-owner`) | Password of the PostgreSQL administrator with which the step `db-owner` creates the role `herd_owner`; Compose sets it from `POSTGRES_PASSWORD`. | yes | – (the chart uses its own Secret) | – |
| `HERD_TEST_DATABASE_URL` | `postgresql+asyncpg://herd:herd@localhost:5433/herd_test` | Tests only | Database of the automatic tests; no meaning in operation. | – | – | – |

## Secrets and keys

Every secret can be given as a value or, better, as a file (`…_FILE`); both at once is an error at start.

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_SECRET_KEY` | empty; at least 32 characters | API, Worker, Collab start, Commands | Key with which stored credentials (AI keys, accounts, mailboxes) are encrypted; at least 32 characters, keep it safe. | yes | `ai.existingSecret` (key HERD_SECRET_KEY) | – |
| `HERD_SECRET_KEY_FILE` | empty | API, Worker, Collab start, Commands | File with the key instead of the value. | – | – | yes (fixed: `/secrets/secret_key`) |
| `HERD_SECRET_KEY_PREVIOUS` | empty | API, Worker, Collab start, Commands | The previous key, only during a key change: old data stays readable until it is encrypted anew. | yes | – (`ai.existingSecret`, key HERD_SECRET_KEY_PREVIOUS) | – |
| `HERD_INTERNAL_TOKEN` | empty; at least 32 characters | API, Collab | Shared secret of the app and live editing; at least 32 characters. | yes | `collab.internalToken.existingSecret` (key token) | – |
| `HERD_INTERNAL_TOKEN_FILE` | empty | API, Collab start | File with the internal secret instead of the value. | – | – | yes (fixed: `/secrets/internal_token`) |
| `HERD_INTERNAL_TOKEN_PREVIOUS` | empty | API | The previous internal secret, only during a change: the app accepts both. | yes | `collab.internalToken.existingSecret` (key previous) | – |
| `HERD_INTERNAL_TOKEN_PREVIOUS_FILE` | empty | API | File with the previous internal secret instead of the value. | – | – | – |

## First start

What is created at the very first start, as long as nobody exists yet; otherwise the
setup in the browser creates the first person ([The first person](SIGN-IN.md#the-first-person)).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_BOOTSTRAP_ADMIN_EMAIL` | empty | API (start) | E-mail address of the first owner; empty: nobody is created (then you set up in the browser). If set, the start creates her and the setup in the browser is closed. | yes | `secrets.existingSecret` | yes (fixed: from `ADMIN_EMAIL`) |
| `HERD_BOOTSTRAP_ADMIN_PASSWORD` | empty; 10 to 200 characters | API (start) | Password of the first owner; it must meet the password rules, otherwise the start stops (exit code 4). | yes | `secrets.existingSecret` | – |
| `HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE` | empty | API (start) | File with the password of the first owner; an empty file is allowed. | – | – | yes (fixed: from `ADMIN_PASSWORD`) |
| `HERD_BOOTSTRAP_ORG_NAME` | `Meine Organisation` | API (start) | Name of the organisation that the first start creates from the environment (the setup in the browser asks for it itself); no interface changes it later. | – | via `api.env` | – |
| `HERD_SETUP_ENABLED` | `true` | API | Whether a fresh installation in which nobody exists yet can be set up in the browser at `/setup` (with the setup code from the log of the container `app`; needs `HERD_SECRET_KEY`); off: only through `HERD_BOOTSTRAP_ADMIN_*`. No effect after the setup. Wrong codes count per client address; without the proxy in `HERD_FORWARDED_ALLOW_IPS` that is the proxy's ([Operations](OPERATIONS.md#operating-notes)). | yes | `setup.enabled` | – |

## Sign-in and sessions

How long sign-ins last and how failed attempts are slowed down; more in [SIGN-IN.md](SIGN-IN.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_SESSION_COOKIE_NAME` | `herd_session` | API | Name of the sign-in cookie. | – | via `api.env` | – |
| `HERD_SESSION_TTL_HOURS` | 168 | API | Longest duration of a sign-in in hours, even with constant use. | – | via `api.env` | – |
| `HERD_SESSION_IDLE_HOURS` | 24; allowed 0 to 8760 | API, Worker | After this many hours without one's own use a sign-in ends; 0 switches this off. | yes | `api.sessionIdleHours` | – |
| `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` | 5 | API | Failed attempts per account and minute before sign-in is slowed down. | – | via `api.env` | – |
| `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` | 30 | API | Failed attempts per address and minute before sign-in is slowed down. | – | via `api.env` | – |
| `HERD_PASSWORD_HASH_CONCURRENCY` | 2; at least 1 | API | How many password checks a process computes at once (each about 64 MiB of memory). | – | via `api.env` | – |
| `HERD_PASSWORD_HASH_QUEUE` | 16; at least 0 | API | How many sign-ins may wait for a check; further ones get "too many requests" at once. | – | via `api.env` | – |
| `HERD_OIDC_ALLOWED_HOSTS` | empty | API | Providers in private networks that the app may reach for sign-in (comma list); public ones need no entry. | yes | `oidc.allowedHosts` | – |
| `HERD_OIDC_RATE_PER_MINUTE` | 30; allowed 1 to 10,000 | API | Sign-ins through a provider per address and minute. | yes | `oidc.ratePerMinute` | – |

## Limits and protection

Limits that protect the app from overload and harmful files; more in [SECURITY.md](SECURITY.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_WRITE_RATE_PER_MINUTE` | 120; allowed 1 to 100,000 | API, Worker | Writing requests per person or agent and minute; above that "too many requests". | yes | `writeLimit.perMinute` | – |
| `HERD_UPLOAD_RATE_PER_MINUTE` | 30; allowed 1 to 100,000 | API | Uploaded files per person and minute, copies of a Drive file as an attachment included, counted separately. | yes | `writeLimit.uploadsPerMinute` | – |
| `HERD_MAX_BODY_BYTES` | 1 MiB; at least 1 | API | Largest ordinary request; uploading and importing have limits of their own. | – | via `api.env` | – |
| `HERD_BODY_READ_TIMEOUT_SECONDS` | 30; above 0 | API | Longest pause while receiving an uploaded file before it is aborted. | – | via `api.env` | – |
| `HERD_BODY_TOTAL_TIMEOUT_SECONDS` | 900; above 0 | API | Longest total time an upload or import may take. | – | via `api.env` | – |
| `HERD_CLAMAV_ADDRESS` | empty | API | Address of a virus scanner (clamd, `host:port`); if set, every uploaded file is checked first. | yes | `virusScan.clamavAddress` | – |
| `HERD_DIFF_MAX_LINES` | 20,000; at least 1 | API | How many lines a comparison of two page versions looks at, at most. | – | via `api.env` | – |

## Files and attachments

Where attachments are kept: in the folder `/data` or in S3-compatible storage; more in [BACKUP.md](BACKUP.md) and [OPERATIONS.md](OPERATIONS.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_DATA_DIR` | `/data` | API, Worker, Commands | Folder for attachments (with local storage) and temporary files; all API processes need the same one. | – | `persistence` | – |
| `HERD_ATTACHMENT_MAX_BYTES` | 25 MiB; at least 1 | API | Largest single attachment. | – | via `api.env` | – |
| `HERD_IMPORT_MAX_BYTES` | 100 MiB; at least 1 | API | Largest Markdown ZIP that can be imported into the wiki. | yes | via `api.env` | – |
| `HERD_STORAGE` | `local`; allowed `local`, `s3` | API, Worker, Commands | Where attachments are kept: `local` (folder) or `s3` (S3-compatible storage). | yes | `s3.enabled` | – |
| `HERD_S3_ENDPOINT` | empty | API, Worker, Commands | Address of the S3 storage. | yes | `s3.endpoint` | – |
| `HERD_S3_REGION` | `us-east-1` | API, Worker, Commands | Region of the S3 storage, as the provider names it. | yes | `s3.region` | – |
| `HERD_S3_BUCKET` | empty | API, Worker, Commands | Name of the bucket in which the attachments are kept. | yes | `s3.bucket` | – |
| `HERD_S3_PREFIX` | empty | API, Worker, Commands | Prefix before every file name when several installations share a bucket. | yes | `s3.prefix` | – |
| `HERD_S3_ACCESS_KEY_ID` | empty | API, Worker, Commands | ID of the access key to the S3 storage. | yes | `s3.existingSecret` (key access-key-id) | – |
| `HERD_S3_SECRET_ACCESS_KEY` | empty | API, Worker, Commands | Secret access key to the S3 storage as a value. | yes | – (`s3.existingSecret` as a file) | – |
| `HERD_S3_SECRET_ACCESS_KEY_FILE` | empty | API, Worker, Commands | File with the secret S3 key instead of the value. | – | `s3.existingSecret` (key secret-access-key) | – |
| `HERD_CONVERT_MAX_BYTES` | 5 MiB; allowed 64 KiB to 25 MiB | Worker | Largest text attachment (text, Markdown, CSV, HTML) the worker converts to Markdown; a larger one stays without text (`conversion.too_large`). For PDF and Office files the limit is always 25 MiB. | yes | `convert.maxBytes` | – |
| `HERD_CONVERT_CPU_SECONDS` | 20; allowed 1 to 300 | Worker | CPU time in seconds the conversion of an attachment may take in its own process; beyond it, it counts as too costly (`conversion.too_costly`). | yes | `convert.cpuSeconds` | – |
| `HERD_CONVERT_DOCLING` | `false` | API, Worker | Hands PDF, DOCX, XLSX and PPTX attachments to the role `convert`, which also reads scans and the tables of PDFs ([WIKI.md](WIKI.md#pdf-and-office-files-the-role-convert)). Off, the worker reads their text itself. On without that role, they would only wait. | yes | `convert.docling.enabled` | – |
| `HERD_CONVERT_DOCLING_MAX_BYTES` | 25 MiB; allowed 64 KiB to 100 MiB | `convert` | Largest PDF or Office file converted; a larger one stays without text (`conversion.too_large`). | yes | `convert.docling.maxBytes` | – |
| `HERD_CONVERT_DOCLING_SECONDS` | 300; allowed 30 to 3,600 | `convert` | Time in seconds one PDF or Office file may take; beyond it, it counts as too costly (`conversion.too_costly`). Raise it for long or scanned PDFs. | yes | `convert.docling.seconds` | – |
| `HERD_CONVERT_DOCLING_MEMORY_MB` | 4,096; allowed 2,048 to 32,768 | `convert` | Address space in MiB of the child process that converts one file. The container's memory limit must be at least 512 MiB more. | yes | `convert.docling.memoryMb` | – |
| `HERD_CONVERT_OCR` | `true` | `convert` | Reads PDF pages without text or with hardly any over a picture (scans) with Tesseract, German and English, on the same machine. Off: a scanned PDF ends without text (`conversion.empty`). | yes | `convert.docling.ocr` | – |
| `HERD_CONVERT_DOCLING_PYTHON` | empty | `convert` | Where the convert image keeps Docling. Set by that image, never by you. | – | – | – |

**The worker's memory for the conversion.** A worker converts only one attachment at a
time, in a child process of its own beside it. The worker's memory limit must therefore
be at least as large as the worker itself (about 175 MiB idle, up to 250 MiB with 16
agent runs at once) plus the peak of a child process at `HERD_CONVERT_MAX_BYTES`, with
some headroom. Measured (18.12.2026, worst shape: HTML as one single long paragraph): at
5 MiB (the default) at most 151 MiB, at 25 MiB at most 701 MiB; text and CSV need less
than half. A PDF or Office file, up to 25 MiB, never gets more than 256 MiB; the most
hostile one tried took 230 MiB (30.12.2026). The chart sets request 320Mi and limit 512Mi for the worker
(`worker.resources`); whoever sets `convert.maxBytes` to 25 MiB gives the worker at
least 1Gi. If the limit is exceeded, the kernel ends the container, and the file is tried
again once its lease has run out. A conversion's lease always reaches beyond the child
process's longest allowed run time (twice `HERD_CONVERT_CPU_SECONDS` plus 60 seconds, at
least 5 minutes), so that a result is written even at 300 seconds before another worker
takes the file. More in [WIKI.md](WIKI.md#attachments-as-markdown-since-m5-rest).

## Live editing, live delivery and worker

The process for editing together (collab), the live delivery of news and the worker in the background; more in [WIKI.md](WIKI.md) and [MESSAGING.md](MESSAGING.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_COLLAB_PORT` | 1234 | Collab, Collab start | Port on which the collab process listens. | – | fixed: 1234 | – |
| `HERD_COLLAB_HOST` | depends on the role | Collab | Address on which the collab process listens; without a value `127.0.0.1` with the role `all`, otherwise `0.0.0.0`. | – | – | – |
| `HERD_COLLAB_API_URL` | empty | Collab, Collab start | Where the collab process reaches the app's internal port; empty: the same machine. | yes (`compose.nodes.yml`) | fixed: the app's internal Service | – |
| `HERD_COLLAB_ADVERTISE_URL` | empty (required) | Collab | Where the app reaches this collab process (`ws://host:port`); required, the role `all` and the chart set it themselves. | yes (`compose.nodes.yml`) | fixed: pod address | – |
| `HERD_COLLAB_POD_IP` | empty | Chart | Helper value of the chart: the pod's address, from which it forms the collab address. | – | fixed: from the pod | – |
| `HERD_COLLAB_SCRIPT` | the path in the source tree | Collab start | Path to the program of the collab process; the image sets `/app/collab/server.mjs`. | – | – (from the image) | – |
| `HERD_COLLAB_MAX_PER_SESSION` | 10 | Collab | How many pages a sign-in may have open live at once. | – | via `collab.env` | – |
| `HERD_COLLAB_MAX_PER_PAGE` | 3 | Collab | How many connections a sign-in may hold to the same page. | – | via `collab.env` | – |
| `HERD_COLLAB_MAX_PER_PERSON` | 20 | Collab | How many live connections a person may hold in all. | – | via `collab.env` | – |
| `HERD_COLLAB_CHECK_WORKERS` | 1 | Collab | How many helper processes open and check pages (each up to 192 MB of memory). | – | via `collab.env` | – |
| `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` | 10 | Collab | Longest duration of a page check; after that the page counts as too large. | – | via `collab.env` | – |
| `HERD_COLLAB_MEMORY_BUDGET_MB` | 400 | Collab | How much memory loaded pages may take; above that a page is turned away as "busy". | yes | via `collab.env` (adjust with `collab.resources`) | yes (`.env`) |
| `HERD_COLLAB_IDLE_MINUTES` | 15 | Collab | After this many minutes without a sign of life a live connection is closed. | – | via `collab.env` | – |
| `HERD_LIVE_MAX_LAG_SECONDS` | 5; above 0 | API | If live delivery lags this many seconds behind, the open windows reload instead of getting news one by one. | – | via `api.env` | – |
| `HERD_WORKER_HANDLER_TIMEOUT_SECONDS` | 30; above 0 | Worker | Longest time the worker takes for a single event before it tries again later. | – | via `worker.env` | – |

## AI and agents

Connections to AI providers and the limits for agents; more in [AI.md](AI.md) and [AI-AGENTS.md](AI-AGENTS.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_AI_EGRESS_PROXY` | empty | API, Worker | Proxy through which requests to AI providers and Google go (`http://[user:password@]host:port`). | yes | `ai.existingSecret` (key HERD_AI_EGRESS_PROXY) | – |
| `HERD_AI_CHECK_TIMEOUT_SECONDS` | 20; above 0 | API | How long "Test" (the connection check) waits for an AI provider. | yes | `ai.checkTimeoutSeconds` | – |
| `HERD_RUN_CONCURRENCY` | 4; allowed 1 to 64 | Worker | How many agent runs a worker carries out at once. | yes | `ai.runConcurrency` | yes (`.env`) |
| `HERD_RUN_LEASE_SECONDS` | 30; at least 3 | Worker | How long a worker holds a run for itself before another takes it over after a failure. | yes | `ai.runLeaseSeconds` | – |
| `HERD_AI_PERSONAL_AGENTS_MAX` | 5; allowed 0 to 100 | API | How many personal agents a person can create at most. | yes | `ai.personalAgentsMax` | – |
| `HERD_AI_AUTOMATIONS_MAX` | 20; allowed 0 to 1000 | API | How many automations an owner has at most. | yes | `ai.automationsMax` | – |
| `HERD_AI_APPROVAL_HOURS` | 72; allowed above 0 and at most 720 | Worker | After this many hours an agent's open request for release expires. | yes | `ai.approvalHours` | – |
| `HERD_MODEL_DIR` | empty | API, Worker | Directory of the pinned embedding model for the semantic index (`python -m app.stack fetch-embedding-model` puts it there). The worker indexes with it, the API searches by meaning with it (about 770 MiB of memory per process beside its own). Empty: where one process does everything (role `all`), the model is installed in the administration and lies in the data directory; elsewhere there is no semantic index, search is full text alone. The convert image sets it to /models, where Docling's models lie under `docling/`. | yes | `embedding.existingClaim` (then /models) | – |
| `HERD_INDEX_BATCH` | 8; allowed 1 to 256 | Worker | How many chunks of text the worker embeds one after the other before it looks again whether it still should, when it builds the semantic index; it needs no more memory with more. | yes | `embedding.indexBatch` | – |

The semantic index (pages, tickets and converted files cut into chunks and embedded
with a local model, [AI.md](AI.md#the-semantic-index)) needs the PostgreSQL extension
`vector` and the model, installed in the administration or fetched into
`HERD_MODEL_DIR`. The worker holds it in memory: 997 MiB at the peak, measured at the
default batch; give a worker of its own a limit of 2 GiB.

## MCP

Access of other AI tools to the app and access of agents to outside MCP servers; more in [MCP.md](MCP.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_MCP_RATE_PER_MINUTE` | 120; allowed 1 to 10,000 | API | Calls of `/mcp` per access token and minute. | yes | `mcp.ratePerMinute` | – |
| `HERD_MCP_ALLOWED_HOSTS` | empty | API, Worker | External MCP servers and sign-in services in private networks that the app may reach (comma list). | yes | `mcp.allowedHosts` | – |
| `HERD_MCP_CATALOG_DIR` | empty | API | Folder with catalogue files of your own for MCP servers that the administration suggests. | yes | `mcp.catalogConfigMap` | – |
| `HERD_MCP_MAX_CALLS_PER_RUN` | 20; allowed 1 to 500 | Worker | How many calls of external MCP tools an agent run makes at most. | yes | `mcp.maxCallsPerRun` | – |

## Calendar

Import, subscriptions and linked calendars; more in [CALENDAR.md](CALENDAR.md#operation).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_CALENDAR_IMPORT_MAX_BYTES` | 5 MiB; allowed 1 KiB to 100 MiB | API, Worker | Largest `.ics` file that is imported or fetched as a subscription. | yes | `calendar.importMaxBytes` | – |
| `HERD_CALENDAR_PARSE_CPU_SECONDS` | 20; allowed 1 to 300 | API, Worker | Computing time that reading a calendar file gets at most. | yes | `calendar.parseCpuSeconds` | – |
| `HERD_CALENDAR_ALLOWED_HOSTS` | empty | API, Worker | Calendar servers in private networks (subscriptions, CalDAV) that the app may reach (comma list). | yes | `calendar.allowedHosts` | – |
| `HERD_CALENDAR_SUBSCRIPTION_MINUTES` | 60; allowed 15 to 1440 | Worker | How often subscribed calendars are fetched anew (minutes). | yes | `calendar.subscriptionMinutes` | – |
| `HERD_CALENDAR_SYNC_MINUTES` | 5; allowed 1 to 1440 | Worker | How often linked calendars (Google, CalDAV) are synced (minutes). | yes | `calendar.syncMinutes` | – |

## Google Drive

Reading files from Google Drive and taking them over as a page; more in [DRIVE.md](DRIVE.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_DRIVE_READ_MAX_BYTES` | 5 MiB; allowed 64 KiB to 25 MiB | API, Worker | Largest Drive file that is taken over as a page or read by an agent. | yes | `drive.readMaxBytes` | – |
| `HERD_DRIVE_MAX_READS_PER_RUN` | 30; allowed 1 to 1000 | Worker | How often an agent run asks Drive at most. | yes | `drive.maxReadsPerRun` | – |

## E-mail

Mailboxes, sending and the intake of team mailboxes; more in [MAIL.md](MAIL.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_MAIL_ALLOWED_HOSTS` | empty | API, Worker | Mail servers in private networks or on other ports that the app may reach (comma list). | yes | `mail.allowedHosts` | – |
| `HERD_MAIL_MAX_BYTES` | 25 MiB; allowed 1 MiB to 30 MiB | API, Worker | Largest e-mail that is read whole; larger ones show only their head. | yes | `mail.maxBytes` | – |
| `HERD_MAIL_TEXT_FETCH_BYTES` | 2 MiB; allowed 64 KiB to 8 MiB | API, Worker | How much of an e-mail is fetched to show its text. | yes | `mail.textFetchBytes` | – |
| `HERD_MAIL_PARSE_CPU_SECONDS` | 10; allowed 1 to 300 | API, Worker | Computing time that reading an e-mail gets at most. | yes | `mail.parseCpuSeconds` | – |
| `HERD_MAIL_SEND_PER_DAY` | 200; allowed 1 to 10,000 | API, Worker | How many e-mails a mailbox sends in 24 hours at most. | yes | `mail.sendPerDay` | – |
| `HERD_MAIL_POLL_MINUTES` | 5; allowed 1 to 1440 | Worker | How often the intake of team mailboxes looks for new mail (minutes). | yes | `mail.pollMinutes` | – |
| `HERD_MAIL_MAX_READS_PER_RUN` | 50; allowed 1 to 1000 | Worker | How often an agent run asks a mailbox at most. | yes | `mail.maxReadsPerRun` | – |
| `HERD_MAIL_MAX_SENDS_PER_RUN` | 5; allowed 1 to 100 | Worker | How many e-mails an agent run sends after release at most. | yes | `mail.maxSendsPerRun` | – |

## Backup

When and where backups are made and how long they are kept; more in [BACKUP.md](BACKUP.md).

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_BACKUP_DIR` | `/backups` | API, Worker, Commands | Folder in which the backup archives are kept; set empty, the default applies. The administration makes backups (and loads demo data into a used installation) only when it is present and writable. | yes | fixed: /backups (`backup.persistence`) | yes (fixed: `/backups`) |
| `HERD_BACKUP_SCHEDULE` | `30 2 * * *` | Commands (`backup schedule`), API (shows the plan) | When backups are made, as a cron expression in UTC. | yes | `backup.schedule` (also the CronJob's schedule) | yes (`.env`) |
| `HERD_BACKUP_KEEP_DAILY` | 7; allowed 0 to 1000 | Commands, Worker, API (shows the plan) | How many daily backups are kept. | yes | `backup.keepDaily` | yes (`.env`) |
| `HERD_BACKUP_KEEP_WEEKLY` | 4; allowed 0 to 1000 | Commands, Worker, API (shows the plan) | How many weekly backups are kept. | yes | `backup.keepWeekly` | yes (`.env`) |
| `HERD_BACKUP_KEEP_MONTHLY` | 6; allowed 0 to 1000 | Commands, Worker, API (shows the plan) | How many monthly backups are kept. | yes | `backup.keepMonthly` | yes (`.env`) |
| `HERD_BACKUP_OFFSITE_REPOSITORY` | empty | Commands (backup service) | Target of an additional offsite copy with restic; empty: none. | yes | `backup.offsite.existingSecret` | – |
| `HERD_BACKUP_OFFSITE_PASSWORD` | empty | Commands (backup service) | Password of the restic target. | yes | `backup.offsite.existingSecret` | – |
| `HERD_BACKUP_ALERT_AFTER_HOURS` | 26; allowed above 0 and at most 1440 | Worker | After this many hours without a successful backup the monitoring raises an alert. | yes | `backup.alertAfterHours` | yes (`.env`) |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | 2 GiB; at least 1 | API | Largest archive that can be uploaded in the administration. | yes | `backup.uploadMaxBytes` | yes (`.env`) |

## Demo data

Sample data to try things out; never on an installation with real data.

| Setting | Default | Read by | Effect | Compose | Chart | Docker server |
|---|---|---|---|---|---|---|
| `HERD_DEMO_ENABLED` | `true` | API | Whether an owner can load demo data in the administration ("Backup"); off: the section is missing. | yes | `demo.enabled` | – |
| `HERD_DEMO_ADMIN_PASSWORD` | empty (required) | Demo script | Password of the administration with which `scripts.demo_seed` signs in; only from the environment, never printed. | – | – | – |
| `HERD_DEMO_PASSWORD` | empty (required); at least 10 characters | Demo script | Password that the demo people get. | – | – | – |
| `HERD_DEMO_AI_KIND` | empty | Demo script | Switches on the AI parts of the demo: `local`, `openai` or `openai_compatible`; empty: without agents. | – | – | – |
| `HERD_DEMO_AI_URL` | empty | Demo script | Address of the demo's model (required except with `openai`). | – | – | – |
| `HERD_DEMO_AI_MODEL` | `gpt-6-luna` | Demo script | Name of the model that the demo agents use. | – | – | – |
| `HERD_DEMO_AI_KEY_ENV` | empty | Demo script | Name of the app's `HERD_AI_…` variable that holds the key; the key itself never passes through the demo. | – | – | – |
| `HERD_DEMO_AI_STUB` | empty | Demo script | Address of the tests' test model; the demo then dictates every answer to it. | – | – | – |
| `HERD_OIDC_STUB_SECRET` | empty | API (demo with `--oidc-stub`) | Secret of the test sign-in service, which the demo provider refers to as `env:HERD_OIDC_STUB_SECRET`. | – | – | – |
