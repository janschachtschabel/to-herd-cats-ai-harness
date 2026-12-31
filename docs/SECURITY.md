# Security: review against OWASP ASVS 5.0, level 2

**English** · [Deutsch](de/SICHERHEIT.md)

As of 18.11.2026 (M9, Task 9; Jan's answers and the planning of the gaps added with
Task 11; the second factor with M9b Task 16, the gaps J7 to J14 with M9b
Task 18). To Herd Cats was reviewed against the **OWASP
Application Security Verification Standard 5.0.0** (May 2025), level 2 (L2). Every
requirement of levels 1 and 2 has a row below; level 3 is not reviewed.

- Source: the machine-readable version of the standard,
  <https://raw.githubusercontent.com/OWASP/ASVS/v5.0.0/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv>
  (tag `v5.0.0`, SHA-256 `98c8fe911b9edb403af8ee05d3ce8201ecac2659e313b053890a62847cdcf680`),
  licence CC BY-SA 4.0. The column "Topic" is our own short summary, not the
  wording; what counts is the standard's text for each number.
- Scope: 345 requirements, of which 253 are in levels 1 and 2 (70 L1, 183 L2).
- Result: **198 met**, **51 not applicable**, **4 gap** (L1: 61 met,
  9 not applicable, 0 gap; L2: 137 met, 42 not applicable, 4 gap). With
  M9b Task 16 (TOTP), V6.4.4 and V6.5.1 to V6.5.5 are met, with M9b Task 18
  V2.4.1, V7.3.1, V7.5.1, V7.5.2, V10.2.2, V12.3.1, V13.2.1 and V13.2.2, with M10
  Task 15 (CalDAV) V1.5.1, with M11 (mail) V1.3.11, which was not applicable before. The four
  remaining gaps are documented deviations (below).
- `backend/tests/test_security_doc.py` checks that this list holds every number exactly
  once, uses only the three statuses and assigns every gap to its question (J3, J7 to J14) and
  either to the task that closes it (Task 16, Task 18) or to a documented
  deviation.

Status: **met** means the requirement is implemented and the evidence shows where (file,
usually also the test). **Not applicable** means the function does not exist (no LDAP,
no GraphQL) or it lies with operations (then with operating requirement B1 to B3).
**Gap** means something is missing; every gap has a question to Jan and is either
planned for M9b (Task 16, Task 18) or a documented deviation (below).

Paths in the evidence are shortened: `core/`, `web/`, `ops/`, `mcp/`, `worker/` are under
`backend/app/`, module names such as `auth/`, `oidc/`, `users/` under `backend/app/modules/`,
`tests/` under `backend/`; frontend files (`.tsx`) under `frontend/src/`
(mostly `features/`). `file.function` names a function in the file, `file::test`
a test.

![The profile: password rules, two-factor sign-in (TOTP) and the signed-in devices with their idle timeout](images/tour/en/29-profile.webp)

## Fixed in this review

Gaps that could be closed in at most half a day are fixed, each first
with a test and in a commit of its own:

| Requirement | What | Commit |
|---|---|---|
| V2.2.1 | The frontend's routes (`validateSearch`) no longer keep an unchecked search parameter | `security: keep no unchecked search value in any route` |
| V3.4.1, V3.4.3 | HSTS with `includeSubDomains`; every answer has a CSP (the API `default-src 'none'`), `base-uri 'none'` | `security: send a CSP on every answer and HSTS for subdomains` |
| V14.2.2, V14.3.2 | `Cache-Control: no-store` for `/api` and `/mcp` | `security: keep API answers out of browser and proxy caches` |
| V3.3.1, V3.3.3 | Session and OIDC cookie under https with the prefix `__Host-` | `security: bind the sign-in cookies to the host with __Host-` |
| V3.3.1, V13.4.2 | The production start refuses `HERD_COOKIE_SECURE=false` with an https address | `security: refuse a production start with insecure cookies behind https` |
| V16.5.1 | A 422 names only the API's fields, never keys or values sent | `security: name only the API's own fields in a validation error` |
| V6.2.4, V6.2.11, V6.2.12 | Common, breached and context passwords are refused | `security: refuse breached and context passwords` |
| V16.3.1 | Every sign-in attempt and every sign-out has a log line | `security: log every sign-in attempt and sign-out` |
| V7.2.4 | A sign-in ends the session it replaces | `security: end the session a sign-in replaces` |
| V11.2.2 | Password hashes with old parameters are renewed at login | `security: rehash a password made with old parameters at login` |
| V7.4.3 | Unlinking an OIDC identity ends the person's other sessions | `security: end the other sessions when a sign-in identity is unlinked` |
| V7.4.5 | Admins sign a person out everywhere | `security: let administrators sign a person out everywhere` |
| V13.4.4 | Test: TRACE is not supported | with this document |

## Open gaps: decisions and planning

These gaps were larger than half a day or needed a decision. Jan answered J3 on
15.11.2026; J7 to J14 are questions of security engineering, not of the
product: Claude decided them (Jan can object), and they are built with
**M9b Task 18** (plan `docs/superpowers/plans/2026-11-15-m9-produktion.md`, German). Three parts
remain documented deviations: MFA for local password accounts (J3, V6.3.3), TLS
between the API and the collab process (J12 b, V12.3.3 and V12.3.4) and the virus scan without
a configured scanner (J11, V5.4.3: built, but off by default).

**J3 – Multi-factor authentication (V6.3.3). Deviation.** Jan's answer: TOTP **only
optional** for now, also for owners and admins, without obligation. M9b Task 16 built
TOTP for password accounts as a voluntary second factor (`backend/app/modules/totp/`,
[`SIGN-IN.md`](SIGN-IN.md#second-factor-totp)) and so meets V6.4.4 and V6.5.1
to V6.5.5 (recovery after loss, codes only once, recovery codes
hashed, seeds from a CSPRNG, lifetime); for people with TOTP, creating
access tokens and a sign-in through OIDC also require the second factor (V6.3.4). Because
nobody has to set it up, V6.3.3 remains a **documented deviation from ASVS L2**
for local password accounts.
Accounts that sign in through OIDC get the second factor from the provider (Google
Workspace, Entra ID, Keycloak …); whoever needs ASVS L2 without a deviation signs in only
through a provider with mandatory MFA and gives out no passwords.

**J7 – Idle timeout (V7.3.1). Built, M9b Task 18.** A session was valid for 7 days,
even if nobody used it. *Decision:* build it. `HERD_SESSION_IDLE_HOURS` (default
24, 0 = off); the session notes `last_used_at`, written at most once a
minute when it is resolved; after that 401 `auth.session_invalid`. The open live connection (SSE)
does not count as use, nor do the requests the app makes without input from the person:
after more than 60 seconds without input in the tab they carry `X-Herd-Unattended: 1`
(`frontend/src/lib/attention.ts`, `auth/deps.current_auth`); whoever only types in the live editor
keeps the session alive with `POST /api/auth/me/touch` (at most every 5 minutes).
The end through inactivity is recorded on the session (request, sign-out or
worker); a longer limit set later does not revive it. Setting in Compose, chart and
docs.

**J8 – Seeing and ending one's own sessions (V7.5.2). Built, M9b Task 18.**
*Decision:* build it, in the profile: a list of one's own sessions (device hint from the
shortened user agent, sign-in time, last use from J7) with "Sign out" per session and
"Sign out all others"; `GET /api/auth/me/sessions` (paginated),
`DELETE /api/auth/me/sessions/{session_id}` and
`POST /api/auth/me/sessions/sign-out-others` (both with audit).

**J9 – Signing in again before sensitive changes (V7.5.1). Built, M9b Task 18.**
*Decision:* build it. Before linking a new OIDC identity in the profile, the
app asks for the password; people without a password need a sign-in through an already
linked provider that is at most 10 minutes old (noted on the session). This
sign-in asks the provider for fresh input (`prompt=login`, `max_age=600`,
`oidc/fresh.py`); an `auth_time` in the ID token must lie within these 10 minutes. An
ordinary sign-in through a provider does not count, because with a running
session at the provider it can succeed silently. *Limit:* an ID token without `auth_time` counts
as fresh; a provider that ignores `prompt=login` and `max_age` and sends no
`auth_time` thus also lets a silent sign-in count. Google (the template)
probably never sends `auth_time`.

**J10 – Anti-automation for ordinary writes (V2.4.1). Built, M9b
Task 18.** *Decision:* build it. A limit per person in PostgreSQL (like
`core/ratelimit.py`) for messages, pages, tickets and uploads, generous defaults
(about 120 writes and 30 uploads a minute), 429 `rate.limited` with
`Retry-After`; agents count like people. The load test (Task 10) must not trip it.
Counting is per route, never by path: `COUNTED` on the router or on the route
(`auth/write_limits.py`), uploads also carry `UPLOAD`. Every unsafe `/api` route is
counted or is on the exemption list of
`tests/test_write_limit_routes.py` with its reason (sign-in and one's own account, read marks,
administration, AI configuration, settings of a space, setting up
automations, decisions about an agent's work); a new route without a
decision makes the test fail.

**J11 – Virus scan (V5.4.3). Built, M9b Task 18 (optional).** *Decision:* build it
as an option. ClamAV (`clamd`, run by operations as a service of its own and addressed over TCP with
`zINSTREAM`; our own client in `core/virus_scan.py`, nothing linked, nothing
shipped) through `HERD_CLAMAV_ADDRESS` (`host:port`), default empty = off (then as
before). When it is set, attachments, wiki imports (the whole archive) and
skill imports (SKILL.md or ZIP) are checked before they are stored, without a
transaction and thus a database connection being open meanwhile (the rights are checked again
afterwards); a find is refused with 422 `attachment.rejected_by_scan`, a scanner that is not
reachable, answers with an error or is not done after 120 s with 503
`attachment.scan_unavailable` (fail closed); nothing is stored then. Only the
result is counted (`herd_virus_scans_total{outcome}`), never name or content. Not
checked are uploaded backup archives (Administration → Backups): only owners
may upload them, they are a database dump with files, are checked like
`backup verify` and never delivered to anyone else ([`BACKUP.md`](BACKUP.md)).
Without a configured scanner, V5.4.3 remains a **documented deviation**; that is a
decision of operations.

**J12 – Encryption and authentication in the cluster (V12.3.1, V12.3.3, V12.3.4,
V13.2.1). (a) and (c) built, M9b Task 18; (b) deviation.** *Decision:* (a) TLS to the
database: `HERD_DATABASE_SSLMODE` (libpq modes, wins over the URL) and
`HERD_DATABASE_SSLROOTCERT` (CA file) reach every connection of the app (asyncpg through
the engine and the LISTEN connection, `core/db_tls.py`) and `pg_dump`/`pg_restore`
(`PGSSLMODE`/`PGSSLROOTCERT`, `ops/pgtools.child_env`; with `verify-full` without a CA file
both check against the system's CAs, the tools with `PGSSLROOTCERT=system`;
`verify-ca` without a CA file is refused by the start and the chart, because libpq takes `system` only with
`verify-full`); in the chart `database.sslMode` and
`database.caSecret` (CA from a Secret, mounted in API, worker, migration and backup).
`verify-full` is recommended; the bundled PostgreSQL (test and staging)
speaks no TLS, and with it the chart refuses the modes that require TLS (V12.3.1).
(b) API ↔ collab process: **documented deviation**; the app provides no TLS in the
cluster, the operating requirement is a service mesh with mTLS or the chart's NetworkPolicy
(V12.3.3, V12.3.4). (c) The internal token can be rotated: besides
`HERD_INTERNAL_TOKEN`, the API also takes `HERD_INTERNAL_TOKEN_PREVIOUS` during a change (both
compared in constant time), the collab process sends only the current one; in the chart the
optional key `previous` in the token's Secret (V13.2.1, procedure in
[`WIKI.md`](WIKI.md#changing-the-internal-token)).

**J13 – Mix-up protection for the connectors' OAuth client (V10.2.2). Built, M9b
Task 18.** OIDC was already protected (a callback address of its own per provider, `iss` in the
ID token exact). *Decision:* build it. Every OAuth app has a callback address of its own
(`/api/ai/oauth/<id>/callback`, `oauth/callbacks.py`); an answer only ends the
flow that began with exactly this address. `iss` in the authorization response
(RFC 9207) is compared with the app's issuer when the server sends it;
if it promised it (`authorization_response_iss_parameter_supported`, taken over at
discovery), it must send it. Otherwise `issuer_mismatch`, and no code is
redeemed. The shared address of earlier versions only ends flows that began
with it. Existing registrations need the new callback address (note in
[`MCP.md`](MCP.md)).

**J14 – Separate database roles (V13.2.2). Built, M9b Task 18 (option).**
*Decision:* build it, as an option. A migration role (`HERD_MIGRATE_DATABASE_URL`)
owns the schema; migration, backup and restore connect with it.
The runtime role (`HERD_DATABASE_RUNTIME_ROLE`, the role of `HERD_DATABASE_URL`)
gets, at the end of every migration, only data rights on all tables and sequences and, through
`ALTER DEFAULT PRIVILEGES`, on future ones (`core/db_roles.py`); schema changes are
denied to it, and it may only read `alembic_version`. Compose (`compose.roles.yml`) and the chart
(`database.migrate.*`) can use two roles. In the chart and in `compose.nodes.yml`
only migration and backup know the migration role; in `compose.roles.yml` the
service `app` migrates itself and knows its password: there the separation protects against
SQL injection, not against code that runs in the container. The default remains one role for
small installations
([`BACKUP.md`](BACKUP.md#separate-database-roles-since-m9b-optional)); this one
role, too, is no superuser in the shipped stacks but `herd_owner`
(review M9b F2-1, [`BACKUP.md`](BACKUP.md#what-an-archive-may-run)).

## Operating requirements and notes

Some requirements are met not by the application but by its operation. They appear in the
rows as "not applicable" with a reference to here:

- **B1 – TLS at the entrance.** TLS (1.2 or 1.3, recommended cipher suites, publicly
  trusted certificate) ends at the ingress or reverse proxy. It redirects http to https only for the
  interface, not for `/api` and `/mcp` (there it answers on http with
  an error or not at all), and is listed in `HERD_FORWARDED_ALLOW_IPS`. With
  `HERD_PUBLIC_URL=https://…` the production start requires `HERD_COOKIE_SECURE=true`.
- **B2 – A host name of its own.** To Herd Cats runs under a host name of its own that
  no other application shares (interface, API and live editing are one origin).
- **B3 – Protection of the logs.** The app writes logs only to stdout. Collection,
  access control, immutability and retention are provided by the operator's log platform,
  separate from the app.

Notes:

- **H1 – Full breach check.** New passwords are checked against the 142,518
  most common passwords with 10 to 200 characters from breach collections (offline).
  Querying a complete breach corpus (Have I Been Pwned, k-anonymity) would be
  an outside call at every password change and is deliberately not built in; people signed in through
  OIDC are not affected.
- **H2 – Administrators and lists.** Opening another team or personal
  space by name is recorded (`space.admin_access`), lists across all spaces
  are not: the global search without `space_id` and `GET /api/tickets` show an
  administrator content of such spaces without an audit entry (decision since M1,
  `tests/test_audit.py::test_admin_access_is_not_audited_for_lists`; whole-app review
  G1-1, [`OPERATIONS.md`](OPERATIONS.md#operating-notes)).

## Trust boundary of the collab process

(Moved here from the fact sheet; review M2 R14, implemented in M9.) The
session cookie does not leave the API. For every live connection, the relay issues a
grant that holds only for exactly one page and generation, for ten minutes from the
last check, and is stored only as SHA-256. A taken-over collab process
can thus only read and overwrite the pages that are open in it at the time, on
behalf of the people connected there, as long as they may edit the page; it holds
no sign-in with which it could call the public API, reaches no other
page, and with invented or foreign grants it ends no live session. In the
chart, the NetworkPolicy additionally separates the collab pod from the public API; in
Compose both run in the same container ([`WIKI.md`](WIKI.md), "Permissions of the
collab process"). What remains open is the static internal token (J12).

## Inputs and limits

The backend checks every input against a Pydantic schema (type, length, pattern,
enumeration, no unknown fields on changes); the OpenAPI document
(`frontend/openapi.json`) describes them completely, and the frontend derives its
form checks only from it. NUL characters are refused everywhere. Limits that go beyond
single fields:

| Limit | Default | Setting |
|---|---|---|
| Size of a request body | 1 MiB | `HERD_MAX_BODY_BYTES` |
| Attachment | 25 MiB | `HERD_ATTACHMENT_MAX_BYTES` |
| Import (ZIP) | 100 MiB packed, 200 MiB unpacked, 2,000 entries | `HERD_IMPORT_MAX_BYTES` |
| Skill (SKILL.md or ZIP) | 10 MiB | – |
| Calendar import (`.ics`) | 5 MiB, 5,000 events, counted work; read in a child process with a CPU and memory limit, else 422 `calendar.import_too_costly` | `HERD_CALENDAR_IMPORT_MAX_BYTES`, `HERD_CALENDAR_PARSE_CPU_SECONDS` |
| PDF and Office attachment read by the worker | 25 MiB, 20 s of CPU time, 256 MiB of address space, 5 attempts; an Office file's entries (5,000) and unpacked size (200 MiB) counted before it is opened, a DTD refused; one at a time | `HERD_CONVERT_CPU_SECONDS`, else fixed |
| PDF and Office attachment converted (role `convert`) | 25 MiB, 200 PDF pages, slides or sheets (a Word file has no pages to count), 300 s, 4 GiB of address space, 5 attempts; the entries and unpacked sizes of an Office file counted before it is opened; one at a time | `HERD_CONVERT_DOCLING_MAX_BYTES`, `HERD_CONVERT_DOCLING_SECONDS`, `HERD_CONVERT_DOCLING_MEMORY_MB` |
| Calendar subscription (fetched in the worker) | like the import, the answer counted packed and unpacked, data after the end of a packed stream refused (`subscription.encoding`); 3 redirects, 30 s a step, 90 s in all; 2 fetches per worker at a time; every 60 minutes | `HERD_CALENDAR_IMPORT_MAX_BYTES`, `HERD_CALENDAR_PARSE_CPU_SECONDS`, `HERD_CALENDAR_SUBSCRIPTION_MINUTES` |
| Lists | `limit` at most 100, cursor | – |
| Comparing two page versions | 20,000 lines | `HERD_DIFF_MAX_LINES` |
| Password | 10 to 200 characters | – |
| Sign-in attempts | 30 per address and minute, 5 failed attempts per address and email | `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`, `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` |
| Fetching a calendar feed | 5 wrong tokens per feed and address and minute, then blocked for this address (401 like every refusal) | `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` |
| Fetching a calendar feed with the right token | 30 per feed in 10 minutes, else 429 with `Retry-After`, without a body | – |
| Calendar feeds | 10 unrevoked per person, else 409 `calendar.feed_limit` | – |
| Obsidian connections | 10 unrevoked per person, else 409 `obsidian.connection_limit` | – |
| Calls with an Obsidian key | 600 per key and minute, else 429 `obsidian.limited` with `Retry-After` (in place of the write limit: a first sync is thousands of writes) | – |
| Wrong Obsidian keys | 30 per address and minute, then 429 | `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` |
| Wrong old password in the profile | like failed attempts per person | – |
| OIDC starts and callbacks | 30 per address and minute | `HERD_OIDC_RATE_PER_MINUTE` |
| Concurrent password hashing | 2 per process, 16 waiting, else 429 `server.busy` | `HERD_PASSWORD_HASH_CONCURRENCY`, `HERD_PASSWORD_HASH_QUEUE` |
| Concurrent calendar imports | per process 2 reading and 1 writing, 4 waiting each (at most 10 s), else 429 `calendar.import_busy` with `Retry-After` | – |
| `/mcp` | 120 calls per token and minute | `HERD_MCP_RATE_PER_MINUTE` |
| Writes to content (pages, messages, tickets, calendars …) | 120 per person or agent and minute, else 429 `rate.limited` with `Retry-After` | `HERD_WRITE_RATE_PER_MINUTE` |
| Uploads (attachments, copies of a Drive file as an attachment, imports) | 30 per person and minute, counted separately | `HERD_UPLOAD_RATE_PER_MINUTE` |
| External calls per run | 20 | `HERD_MCP_MAX_CALLS_PER_RUN` |
| Personal agents per person | 5 | `HERD_AI_PERSONAL_AGENTS_MAX` |
| Automations per person | 20 | `HERD_AI_AUTOMATIONS_MAX` |
| AI costs | Budgets per organisation, person and agent and UTC day | Administration, [`AI-AGENTS.md`](AI-AGENTS.md) |

Relations between fields (ticket hierarchy, a sprint belongs to the space,
status categories) are described in [`TICKETS.md`](TICKETS.md), roles and rights of the spaces in
[`WIKI.md`](WIKI.md); what costs time and money in the [fact sheet](STECKBRIEF.md) (German)
("Functions with run time and costs"). Ordinary writes are counted by a limit
per person and per agent (M9b Task 18, J10; `core/write_limit.py`, `auth/write_limits.py`,
`agents/toolbox/writing.effect`): a request counts before it does anything, a tool
in the transaction of its step; metric `herd_rate_limited_total{area}`.

## Files

Uploaded are attachments (wiki, messages, tickets), wiki imports (ZIP) and skills
(SKILL.md or ZIP). The type is recognised by the content (magic bytes, office formats by the
ZIP entries, text as valid UTF-8) and must match the extension; executable formats
are refused. SVG (only named `.svg`), sound and film files and Obsidian's canvases are
taken for download alone, always as `application/octet-stream`. HTML files (since M5 rest Task 2, question F-A, confirmed by Jan on
18.12.2026) are allowed as attachments, but only for download: the text must open an
HTML document and be called `.html`/`.htm`, and it is always served as
`application/octet-stream` with `Content-Disposition: attachment` (also with
`?inline=1`), `nosniff` and `sandbox` in the CSP, so that it never runs in the app's
origin (`filetypes.served_mime`; `tests/test_attachment_html.py`); the interface links it
only as a download and never shows it. Archives are checked by their
directory before unpacking (count, unpacked size, no Zip64, no paths upwards).
Storage is content-addressed (`attachments/<org_id>/<sha256>` under
`HERD_DATA_DIR`), the file name is metadata only. Every file is delivered with
`Content-Disposition` per RFC 6266, `nosniff` and a CSP with `sandbox`; only
raster images are shown `inline` by the page, everything else is a download.
A virus scan is optional (J11): with `HERD_CLAMAV_ADDRESS` a `clamd` run by operations checks
attachments, wiki and skill imports before they are stored (find 422, scanner unavailable 503;
uploaded backup archives not, see J11). Details: [`WIKI.md`](WIKI.md) (attachments, import),
[`AI-AGENTS.md`](AI-AGENTS.md) (skills).
The worker reads the text of PDF and Office attachments with code that is Python alone
(`pypdf`, and readers of our own over the standard library), in a child process without
settings or secrets and with limits on time and memory (`conversion/bounded.py`); it
renders nothing, runs no macro and follows no link. The optional role `convert` (M5 rest
Task 8) uses libraries that read hostile files in C++ and so stands apart: an image of its
own; no session, internal token or `HERD_SECRET_KEY`, only the database's access and the
store's; attachments and models mounted read-only; in Compose a network without a way
out (`internal`; an S3 store outside the file set needs the ordinary one as well), in the
chart no way out but the database and the store only with `networkPolicy.enabled`. Each
file is read in a child process (`conversion/docling_bounded.py`) with a cleared
environment, limits on time, address space and file size, ended with everything it
started; macros, scripts and links in a file are never followed. The child runs as the
role's own user, so two more things keep it apart (`conversion/confinement.py`): the
role's process is not dumpable (its memory, and its environment under `/proc`, are closed
to the child, on every kernel), and Landlock (Linux 5.13 and later) lets the child read only the programs,
the models and its copy of the file, write only its own directory and, from Linux 6.7,
open no TCP connection. Where the kernel or the seccomp profile has no Landlock, the role
logs `convert.landlock_missing` at its start and converts all the same: a child taken over
by a file could then read every attachment and a mounted password file, connect to the
database, and read the role's settings after all: the container's first process (`tini`)
and its health check carry the same environment, with the database's address, a password
given in it and the store's secret key. Rules the kernel has but refuses are found by one
child at the role's start and logged as `convert.landlock_refused` (an error: no file is
converted then). What a child started and left behind, outside its process group too, is
ended with it, within 5 seconds; what outruns even that (`conversion.child_left`) lives
at most as long as the container and within its limits. The models are fetched by another one-time container, each file
checked against a pinned hash. The text is untrusted like any attachment's.
Calendar imports (`.ics`, M10 Task 7b) are scanned the same way, before a transaction
waits, and never stored: the file is read leniently, but in a
child process (`calendars/ical_bounded.py`: only `PATH` and `LC_ALL` in the environment,
CPU time and 1 GiB of address space limited, at most two at a time and four waiting), which
returns only checked drafts; one import at a time is written per process
(`calendars/import_gate.py`); details in [`CALENDAR.md`](CALENDAR.md#import).
Calendar subscriptions (M10 Task 8b) take the same path, only fetched by the worker: the address
stored `enc:` and shown only as a host (it often carries a key), the fetch
through `core/egress.py` (private targets only through `HERD_CALENDAR_ALLOWED_HOSTS`) with its own
redirect loop, without an open transaction; failures are stored as a code,
never as the answer's text ([`CALENDAR.md`](CALENDAR.md#subscriptions-icalendar-addresses)).

## Sign-in

Ways in which someone identifies themselves to the app (there are no others):

| Way | Who | Where | Proof |
|---|---|---|---|
| Email and password | People with a local password | `POST /api/auth/login` (with TOTP then `POST /api/auth/login/second-factor`) | Session cookie |
| OIDC (Google, generic provider) | People with a linked identity | `/api/auth/oidc/<key>/…`, [`SIGN-IN.md`](SIGN-IN.md) | Session cookie |
| Access token `herd_pat_`/`herd_agt_` | People and external agents | only `/mcp`, [`MCP.md`](MCP.md) | `Authorization: Bearer` |
| Feed token `herd_cal_` | A person's calendar programs | only `GET /api/calendar/feeds/<id>.ics`, [`CALENDAR.md`](CALENDAR.md#feeds-fetched-by-other-calendar-programs) | HTTP Basic (token as the password) |
| Obsidian key `herd_obs_` | A person's Obsidian vault, for one space | only `/api/obsidian/vault…`, [`OBSIDIAN.md`](OBSIDIAN.md) | `Authorization: Bearer` |
| Collab grant `herd_cg_` | the collab process on behalf of a person | only `/internal/collab/*` | `Authorization: Bearer` |
| Internal token | Collab process, probes | only the internal port | `X-Herd-Internal-Token` |

The session cookie is accepted only by the public API (with `/api/stream`) and the relay
`/collab`; `/mcp` accepts only access tokens, fetching a feed only its feed token
(no cookie, a refusal is always the same 401 without a body), the internal port only
the internal token. There are no
default accounts: the first account comes only from `HERD_BOOTSTRAP_ADMIN_EMAIL` and
`HERD_BOOTSTRAP_ADMIN_PASSWORD` or through the [setup](#setup) with the
setup code, as long as there is no person.

**Protection against guessing.** Per client address (IPv6 per /64) at most 30 attempts a minute,
per address and email 5 failed attempts; counted in PostgreSQL across all nodes, an
unknown account costs the same hashing work (dummy hash). There is no account lock
that a stranger could trigger: another address still gets through. OIDC starts and
callbacks are limited per address, wrong old passwords in the profile per person, wrong
TOTP and recovery codes per person (5 a minute) and per pending sign-in
(after 5 it is ended); 10 wrong codes in 24 hours lock the second factor for
an hour (audit, notice to the person). Only someone who knows the
password can trigger this lock.

**Second factor.** Voluntary with TOTP (RFC 6238, our own code on `hmac`), for every
person with a password; details in [`SIGN-IN.md`](SIGN-IN.md#second-factor-totp).
The password alone then opens no session, only a pending sign-in (5 minutes,
once, bound to an HttpOnly cookie, only its hash in PostgreSQL).

**Password rules.** 10 to 200 characters, no other rules on composition; the
password is hashed unchanged (no truncating, no trimming). A new
password (created or changed by admins, one's own change) is refused if it

- is, ignoring case, in the list of the 142,518 most common passwords with 10
  to 200 characters (`backend/app/core/common_passwords.txt.gz`, from the
  top million of Pwdb-Public, MIT, notes in `common_passwords.LICENSE`):
  422 `auth.password_common`;
- contains a **context word**: the product name (`toherdcats`, `herdcats`), the name
  of the organisation, the local part of the email address and its parts between
  dots, the first part of its domain (`beispiel` from `beispiel.de`), the person's
  name and its parts; every word of 4 letters or digits or more, compared ignoring
  case, spaces and punctuation: 422 `auth.password_context`.

Passwords do not expire. There is no self-service reset: an admin sets a
new password, then all of the person's sessions end.

**Federated sign-in.** An identity is `(provider, sub)`; linking by email happens
only if the provider is authoritative for the address. ID tokens are checked
with the provider's JWKS (only RS256 and ES256), plus `iss`, `aud`, `azp`,
`exp`, `iat`, `nbf` and `nonce`. The app does not evaluate `acr` and `amr` and requires
no particular strength for any function: an OIDC sign-in counts as one factor; whether
the provider requires a second factor is decided by its administration.

### Setup

A fresh installation without a person opens the setup at `/setup`
([`SIGN-IN.md`](SIGN-IN.md#the-first-person)). It is the only way without
sign-in that creates an account, and it is secured like this:

- **A code instead of an open door.** Whoever reaches the address first gets no further without the
  setup code. The code is the first 100 bits of
  HMAC-SHA-256 under a key that HKDF derives from `HERD_SECRET_KEY`, over a
  random nonce in `installation_setup`; neither the database nor a backup
  contains anything that opens the setup. It is compared in constant time
  (`setup/code.py`). Without `HERD_SECRET_KEY` the setup stays closed.
- **Guessing.** Wrong codes count per client address (IPv6 per /64) like the sign-in,
  `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` a minute, counted in PostgreSQL across all
  nodes (429 `setup.limited`). With 100 bits this holds even without a limit across all
  addresses. Behind a proxy the address counts correctly only if
  `HERD_FORWARDED_ALLOW_IPS` names it ([`OPERATIONS.md`](OPERATIONS.md#operating-notes)).
- **The code in the output** is a reasoned exception to "no secrets in
  logs": every start of an API process writes, as long as the setup is open,
  two lines `setup:` to stdout, never through logging (no JSON entry, no
  OTLP export), into no error, no audit and no answer (`setup/notice.py`). Only
  whoever runs the server reads this output, and the code holds only until completion.
  Whoever forwards the containers' output to an outside service before the setup
  passes it on there: then set up first, or create the first person
  from the environment and set `HERD_SETUP_ENABLED=false`.
- **Closed for good.** With the first person (setup or environment) the
  installation remembers the completion; after that the writing setup routes answer 404
  `setup.not_found` before any check of the content, even if every person is later deleted.
  Two completions at the same time: one wins, the other hears 409
  `setup.completed`. A start before the migration opens nothing until the tables are
  there; then the process catches up, at the first call of a setup route, of a
  sign-in with password or of the start of a sign-in through a provider, on what
  a start after it would do (`setup.caught_up`, under the same lock); an easily
  guessed password from the environment creates nobody, and it keeps waiting.
- The new owner goes through the same password rules as every account; the completion
  is audited (`setup.completed`) and opens her session through the same hand-over as
  the sign-in (`auth/handover.py`).
- Proven in `tests/test_setup_code.py`, `test_setup_routes.py`, `test_setup_races.py`,
  `test_setup_notice.py`, `test_setup_unmigrated.py` and `test_private_path_setup.py`.

## Sessions

- A session is a random 256-bit token in the cookie `herd_session` (under https
  `__Host-herd_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`); only its
  SHA-256 is stored. Every request resolves it in PostgreSQL.
- **Absolute duration** 7 days (`HERD_SESSION_TTL_HOURS`, default 168), never extended,
  not even by use. **Idle timeout** 24 hours
  (`HERD_SESSION_IDLE_HOURS`, `0` = off; M9b Task 18, J7): every request notes the
  last use (written at most once a minute, without waiting for a locked row),
  after that 401 `auth.session_invalid`. Opening the live connection does not count
  as use; a live connection that is already open keeps delivering, until it ends,
  only identifiers, never content. This deviates from NIST SP 800-63B-4 (AAL2: signing in
  again after 24 hours at the latest and after 1 hour of inactivity): chosen for a
  work tool that one keeps open every day;
  balanced by admins signing out everywhere, the end of all sessions on a password
  change, deactivation and unlinking an OIDC identity.
- **Concurrent sessions:** no maximum; every device and every browser has
  its own. A new sign-in in the same browser ends the previous one.
- **Federated sessions:** the app's session is independent of the provider's.
  It comes into being only after the click on the provider, holds at most
  `HERD_SESSION_TTL_HOURS` and does not end when one signs out at the provider (no
  single logout); after that the sign-in page leads to the provider again.
- **End:** signing out (sets the expiry in the database to now), expiry,
  password change (all others), unlinking an OIDC identity (all others),
  deactivating (all), "Sign out everywhere" in the people administration (all, audit
  `user.signed_out`). An open live editing session still saves its last changes
  for up to an hour, but admits nobody new (review M2 R2).

## Cryptography

Inventory (our own code uses only these methods, all from proven libraries):

| Purpose | Method | Key or randomness | Code |
|---|---|---|---|
| Passwords | argon2id, library default (RFC 9106: 64 MiB, t=3, p=4), rehash on new parameters | Salt per hash | `core/security.py` (`argon2-cffi`) |
| Session, access, feed, collab tokens | 256 bits from `secrets`, stored as SHA-256, compared in constant time | – | `core/security.py`, `tokens/values.py`, `calendars/feeds.py`, `wiki/collab_grants.py` |
| Stored secrets (`enc:`) | Fernet (AES-128-CBC, HMAC-SHA256) | from `HERD_SECRET_KEY` through HKDF-SHA256 | `core/secrets.py` (`cryptography`) |
| OIDC `state`, `nonce`, PKCE, binding cookie | 256 bits from `secrets`, S256 | – | `oidc/flow.py` |
| OAuth of the connectors | `state` and PKCE S256 | – | `oauth/flow.py`, `oauth/protocol.py` |
| ID token | verify RS256, ES256 | the provider's JWKS | `oidc/id_token.py` (PyJWT) |
| Checksums, fingerprints | SHA-256 | – | Attachments, backup, MCP tools |
| Offsite backup | restic (AES-256, Poly1305) | `HERD_BACKUP_OFFSITE_PASSWORD` | `ops/offsite.py` |
| Backup copies in Google Drive | AES-256-GCM in chunks of 1 MiB, each bound to its place and to the end of the file | a recovery key of 160 random bits, stored `enc:`; per file a key of its own through HKDF-SHA256 with a random salt | `ops/sealing.py` (`cryptography`) |
| Transport | TLS at the ingress (B1), https outwards | – | `core/egress.py` |

**Lifecycle of `HERD_SECRET_KEY`:** a random value of at least 32 characters
(`openssl rand -hex 32`), only in the environment or a Kubernetes Secret, never in the
database. Rotation: set the new key, the old one as `HERD_SECRET_KEY_PREVIOUS`, re-encrypt
all `enc:` values with `scripts/rotate_secrets.py`, then remove the old
one ([`AI.md`](AI.md)). The backup manifest names the key identifier, so that
a restore finds the matching key ([`BACKUP.md`](BACKUP.md)).
A lost key makes only the `enc:` values unusable (enter them again; whoever has set up
TOTP signs in with a recovery code or has an admin reset TOTP).

## Connections

| From | To | Protocol | Authentication |
|---|---|---|---|
| Browser | Ingress → API, public port 8080 (`/`, `/api`, `/api/stream`) | https (B1) | Session cookie, CSRF check |
| Browser | Relay `/collab` → collab process | wss (B1), ws in the cluster | Session cookie at the relay, then collab grant |
| MCP clients | `/mcp` | https (B1) | Access token |
| Calendar programs | Feed `GET /api/calendar/feeds/<id>.ics` | https (B1) | HTTP Basic: user the feed ID, password the feed token (`herd_cal_…`, only its SHA-256 stored); failed attempts limited per address and per feed like the sign-in, then 30 fetches per feed in 10 minutes (`calendars/feed_auth.py`) |
| Obsidian plugin | `/api/obsidian/vault…` | https (B1); the plugin warns of an `http://` address | Bearer key (`herd_obs_…`, 256 random bits, only its SHA-256 stored) with its person's rights at that moment, held to one space (`obsidian/auth.py`); in the vault it lies in the device's local storage |
| Collab process | API, internal port 9090 (`/internal/collab/*`) | http in the cluster (J12 b, deviation) | internal token (rotatable, J12 c) and collab grant |
| Prometheus, kubelet | internal port 9090 (`/metrics`, `/live`, `/ready`) | http in the cluster | none; reachable only from the cluster (NetworkPolicy) |
| API, worker, migration, backup | PostgreSQL | TLS per `HERD_DATABASE_SSLMODE` (recommended `verify-full`, CA from `HERD_DATABASE_SSLROOTCERT`; J12 a) | Password (`HERD_DATABASE_PASSWORD_FILE`) |
| API, worker | AI providers, MCP servers, OIDC providers, OAuth servers | https through `core/egress.py` (AI optionally through `HERD_AI_EGRESS_PROXY`) | The target's key or token, only to its origin |
| Worker | Addresses of the calendar subscriptions | https through `core/egress.py` (optionally through `HERD_AI_EGRESS_PROXY`) | none; a key is at most in the stored address |
| Worker (sync), API (list and link an account's calendars) | Google Calendar API | https through `core/egress.py` (optionally through `HERD_AI_EGRESS_PROXY`), no redirects | The person's OAuth access token, only to the origins of her access (`calendar_sync.origin_refused` otherwise, nothing sent) |
| Worker (sync), API (discovery, connecting, an account's calendars) | CalDAV servers that people name | https through `core/egress.py` (optionally through `HERD_AI_EGRESS_PROXY`); `http://` only to a host from `HERD_CALENDAR_ALLOWED_HOSTS`; at most 3 redirects, each checked anew | HTTP Basic with the person's app password, only to the confirmed origins (`calendar_sync.href_outside` otherwise, nothing sent); discovery through `/.well-known/caldav` without credentials |
| API, worker (the agents' tools) | Google Drive API, Gmail API | https through `core/egress.py` (optionally through `HERD_AI_EGRESS_PROXY`), no redirects | The connection's OAuth access token, only to the origins of its access (`google.origin_refused` otherwise, nothing sent) |
| API, worker (intake, the agents' tools) | IMAP and SMTP servers of the mailboxes | TCP through `core/egress_tcp.py` (never through the proxy), TLS or STARTTLS; only ports 993, 143, 465, 587 and public addresses, except for hosts from `HERD_MAIL_ALLOWED_HOSTS`; in the chart `mail.egress` | The mailbox's user name and password as `AUTH PLAIN`, only in the encrypted channel |
| App (role `all`, only after "Install model"), the command `fetch-embedding-model` | huggingface.co and its file hosts | https; the app through `HERD_AI_EGRESS_PROXY` where set; fixed addresses of one pinned revision, every file checked against its SHA-256 | none; nothing of the installation is sent |
| Worker (copies), API (listing copies) | Google Drive API, for backup copies only ([`BACKUP.md`](BACKUP.md#copies-in-google-drive)) | https through `core/egress.py` (optionally through `HERD_AI_EGRESS_PROXY`), no redirects | The OAuth access token of the one connection (`drive.file`: only files the app made), only to Google's origin; content leaves only encrypted |
| Worker | restic repository | The repository's protocol | `HERD_BACKUP_OFFSITE_PASSWORD` and the storage's credentials |
| all processes | OTLP collector (optional) | `OTEL_EXPORTER_OTLP_ENDPOINT` | as operations decide |

Targets outside are entered by the administration, with two exceptions from the calendar:
moderators of a space enter the addresses of their subscriptions, and every person with
`calendar.sync` names the CalDAV server of her account (at most 30 such requests in
10 minutes); since M11 people and moderators of a space name the IMAP and
SMTP servers of their mailboxes (checked as above, at most 10 checks per person in
10 minutes). The egress guard lets only https to public addresses through (private ones
only from `HERD_MCP_ALLOWED_HOSTS`, `HERD_OIDC_ALLOWED_HOSTS` or
`HERD_CALENDAR_ALLOWED_HOSTS`, metadata addresses never) and follows no
redirects; subscriptions and CalDAV follow at most three, each through the same
check again.

## Data classes

| Class | Examples | Protection |
|---|---|---|
| Sign-in secrets | Passwords, session, access, feed and collab tokens, internal token, `HERD_SECRET_KEY` | Only a hash stored (argon2id or SHA-256) or only in the environment; never in logs, URLs, errors or the audit; access and feed tokens shown once |
| Third-party credentials | AI keys, client secrets, connector tokens; in the calendar the subscriptions' addresses, CalDAV app passwords and Google tokens of the calendar accesses, client secrets of the Google apps; since M11 mailbox passwords and Google tokens for Drive and Gmail; the Google token of the backup copies | `enc:` (Fernet) or an `env:` reference; plaintext only at the moment of the call and only to the entered origin; of a subscription the app shows only the host, of an account never the identifier (only an HMAC digest, `calendar_account.identity_digest`) |
| Content | Pages, messages and DMs, tickets, attachments, runs, skills, memory; since M11 mails (never stored, only those taken over as a ticket or message, and drafts) and titles of Drive links | Per organisation, rights filtered in SQL; never in logs, outbox, `NOTIFY` or metrics; to AI only by policy and `no_ai`; admin inspection of DMs only audited; backups in the volume unencrypted (operations' storage), offsite and in Google Drive encrypted |
| Personal master data | Name, email, roles, OIDC subject, addresses in the audit | Per organisation; logs name only IDs; retention by the catalogue `core/retention.py` |
| Operational data | Logs, metrics, traces | Only IDs, codes, numbers, route templates; paths with `code`/`state` are excluded from tracing |

## Dependencies

All dependencies are locked with hashes (`backend/uv.lock`, the `package-lock.json`
of frontend, collab and e2e), their licences are checked by `backend/scripts/check_licenses.py`.
The CI runs `pip-audit`, `npm audit --audit-level=high` and Trivy for
the image on every run. As of 15.11.2026 (run locally; at the time the CI started no
jobs because of the account): `pip-audit` for the runtime dependencies without findings, `npm audit` in
all three packages 0 vulnerabilities. On 19.11.2026 a CI run passed all jobs, `pip-audit`, `npm audit` and Trivy included (run
44428037881 on `94e4c3a`).

The convert image has a lock of its own (`backend/convert/uv.lock`, PyTorch's CPU wheels
by hash in `torch-cpu.txt`) and a licence list of its own (`check_licenses.py convert`,
run in its build); `pip-audit` reads both in the CI, Trivy the image in the workflow
Models and again in the release, before that very image is pushed (by a job of its own:
the one that builds and tries it may not publish). Four libraries in it are built or
fetched by hand, so neither `pip-audit` nor Trivy names their holes: libxslt (from the
source package of the image's Debian release, with Debian's patches, linked into lxml),
Tesseract, Leptonica and `tini` (each at a version and hash fixed in `Dockerfile.convert`;
`tini` in the app's image, too). They are checked by hand before each release
([OPERATIONS.md](OPERATIONS.md#releases-and-updates)). Weighed on 23.12.2026: CVE-2026-137940 in Pillow 13.0.0 (a crash in `ImageMath`,
no fixed release yet). Nothing in that environment uses `ImageMath`, and a crash would
end one file's child process; the CI's exception goes with Pillow's next release.

**Deadlines (confirmed by Jan, 16.11.2026):** a known vulnerability in a
runtime dependency or the image is fixed – critical (CVSS ≥ 9) within 7 days,
high (≥ 7) within 30 days, medium within 90 days, low with the next
regular update. Tools only for development and tests (dev dependencies, e2e)
within 90 days. Without a fix: a weighing and an entry here.

## Logs

![Administration → Audit log: who changed what and when, filtered by person and action](images/tour/en/48-audit.webp)

Besides the logs below, the app keeps an **audit log** in the database, which
administrators read under Administration → Audit log.

All processes write JSON lines to stdout (`HERD_LOG_FORMAT=json`), each with
`timestamp` (UTC), `level`, `logger`, `message`, `service` (`to-herd-cats-ai`),
`trace_id` and `span_id`. Targets: only stdout, optionally traces through OTLP. Content,
header values, cookies, passwords, tokens and bodies are never in them.

| Event | Logger | Fields |
|---|---|---|
| `http.request` (every request) | `app.request` | Method, route template, status, duration, `org_id` and `actor` if signed in, `client_trace_id` |
| `auth.sign_in` (every sign-in attempt; warning if refused) | `app.auth` | Way (`password`, `oidc`), outcome (word or code), client address, provider, on success `user_id` |
| `auth.sign_out` | `app.auth` | `user_id` |
| `unhandled exception` | `app.core.errors` | Exception without bound values (database errors without parameters) |
| `db.conflict_retry` | `app.core.errors` | SQLSTATE |
| Worker, runs, due terms (`runs.*`, `outbox.*`, `automations.*`) | `app.worker.*` | IDs, codes, counters |
| Live delivery (`live.*`) | `app.modules.messaging.*` | IDs, codes |
| MCP, providers (`mcp.tool_failed` and others) | `app.modules.*` | IDs, codes |
| Calendar (`calendar.fetch_failed`, `calendar.sync_failed`, `calendar.reminder_failed`, `calendar.*_pass_failed` and others) | `app.worker.*`, `app.modules.calendars.*` | IDs, codes, kind of failure; never a subscription address, a title or a provider's answer |
| Backup (`backup.*`), bootstrap (`bootstrap.*`) | `app.ops.*`, `app.modules.orgs.service` | File names, sizes, codes, IDs |

What someone with rights did (roles, people, inspections of DMs, connections,
signing out everywhere) is also in the organisation's audit log (database, readable only with the right
`audit.read`). Collection, protection and retention of the logs lie with operations
(B3).

## Requirements in detail

### V1 Encoding and Sanitization

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V1.1 | V1.1.1 | L2 | Decode input only once | met | FastAPI/Starlette decode path, query and JSON exactly once before the Pydantic check; no decoding of our own afterwards (`core/nul_guard.py` then only checks for NUL). `tests/test_nul_input.py` |
| V1.1 | V1.1.2 | L2 | Encode only at the target | met | React encodes when rendering, `JSONResponse` when serialising, SQLAlchemy binds parameters, `core/downloads.content_disposition` encodes file names in the header. |
| V1.2 | V1.2.1 | L1 | Output encoding fit for the context | met | JSX text nodes, JSON, RFC 6266 file names (`core/downloads.py`); no `dangerouslySetInnerHTML` in the frontend. `tests/test_wiki_attachments.py` |
| V1.2 | V1.2.2 | L1 | Build URLs safely, only safe protocols | met | Path parameters through openapi-fetch (encoded); links in Markdown only http(s)/mailto/app paths (`urlTransform` in `frontend/src/features/wiki/MarkdownContent.tsx`, `messaging/MessageMarkdown.tsx`; tests `MarkdownContent.test.tsx`, `MessageMarkdown.test.tsx`). |
| V1.2 | V1.2.3 | L1 | JS/JSON injection | met | JSON only through `json`/`JSONResponse` or `JSON.stringify`; no dynamically built JavaScript; CSP without `unsafe-eval`, zod `jitless` (`frontend/src/lib/schemas.ts`). |
| V1.2 | V1.2.4 | L1 | SQL injection | met | SQLAlchemy with bound parameters; the few `text(f"…")` insert only constants or quoted identifiers (`ops/snapshot.py`, `audit/models.py`); LIKE with `autoescape`/`escape` (`skills/repository.py`, `agents/past_runs_repository.py`). `tests/test_hostile_cursors.py`. The dump of a backup archive (SQL from the archive) runs only with an allowed table of contents (`ops/dump_toc.py`), in `\restrict` and in a transaction whose end is checked (`ops/swap.py`, `docs/BACKUP.md` "What an archive may run"). `tests/test_dump_toc.py`, `tests/test_swap_outcome.py`, `tests/test_review_m9b_swap_hostile_dump.py` |
| V1.2 | V1.2.5 | L1 | OS command injection | met | Child processes only with argument lists, never through a shell (`pg_dump`/`pg_restore`, `restic`, `node`): `app/ops/`, `app/launch.py`; no `shell=True`/`os.system` in the code. |
| V1.2 | V1.2.6 | L2 | LDAP injection | not applicable | No LDAP. |
| V1.2 | V1.2.7 | L2 | XPath injection | not applicable | No XPath; XML (CalDAV, S3) is read as a tree, never queried with expressions from input. |
| V1.2 | V1.2.8 | L2 | LaTeX injection | not applicable | No LaTeX processor. |
| V1.2 | V1.2.9 | L2 | Special characters in regular expressions | met | Regular expressions are built only from constants (`frontend/src/features/tickets/refs.ts`); user input goes into Postgres full-text search (`websearch_to_tsquery`) or LIKE with escaping, never into a regex. |
| V1.3 | V1.3.1 | L1 | HTML from WYSIWYG editors | met | The live editor knows only the schema `collab/schema.mjs` (ProseMirror drops everything else, pasted HTML too: `collab/tables.mjs`), Markdown is stored; shown without raw HTML (react-markdown without rehype-raw). HTML from mails and Drive files (since M11) is never passed on as HTML: `core/html_text.py` turns it into text or escaped Markdown (scripts, styles, forms, media dropped with their content, links only `https`, `http`, `mailto`, nodes and depth counted). `tests/test_html_text.py`, `tests/test_mail_hostile.py`. |
| V1.3 | V1.3.2 | L1 | No eval | met | No `eval`/`new Function` (zod `jitless`, CSP without `unsafe-eval`: `web/spa.py`, `tests/test_spa.py::test_csp_starts_from_self_and_forbids_framing`). |
| V1.3 | V1.3.3 | L2 | Sanitise data for dangerous targets | met | Length and pattern checks of all input (Pydantic schemas), NUL guard (`core/nul_guard.py`), argument lists for child processes, egress check for URLs. |
| V1.3 | V1.3.4 | L2 | SVG content | met | SVG is taken only as a file named `.svg` and only as a download, never served as a picture (`modules/wiki/filetypes.py`, `media.py`; `tests/test_vault_filetypes.py`); HTML is allowed only as a download since M5 rest Task 2 and never served as HTML (`application/octet-stream`, `attachment`, `nosniff`, CSP `sandbox`; `filetypes.served_mime`). `tests/test_wiki_filetypes.py`, `tests/test_wiki_attachments.py`, `tests/test_attachment_html.py`. |
| V1.3 | V1.3.5 | L2 | Markdown and other script languages | met | Markdown without raw HTML and with a link filter (`MarkdownContent.tsx`, `MessageMarkdown.tsx` and tests); no CSS/XSL/BBCode from users. |
| V1.3 | V1.3.6 | L2 | SSRF | met | Every call outside (AI, MCP, OAuth, OIDC, calendar subscriptions, linked calendars: Google and CalDAV) goes through `core/egress.py`: https, only public addresses (private ones only through `HERD_MCP_ALLOWED_HOSTS`/`HERD_OIDC_ALLOWED_HOSTS`/`HERD_CALENDAR_ALLOWED_HOSTS`), resolution checked when connecting, no redirects (subscriptions and CalDAV: at most three, each checked like the first; CalDAV credentials only to the confirmed origins, `caldav/hrefs.within`); Google (calendar, Drive, Gmail) only to the access's origins. IMAP and SMTP (since M11) through `core/egress_tcp.py`: every address of the resolution checked, exactly the checked one dialled, only the ports 993, 143, 465 and 587 and no private addresses, except for a host listed in `HERD_MAIL_ALLOWED_HOSTS`. Exception: CalDAV may also reach a host listed in `HERD_CALENDAR_ALLOWED_HOSTS` over `http` (see V12.3.1). `tests/test_egress_tcp.py::test_a_private_address_is_never_dialled`, `test_only_mail_ports_unless_the_host_is_allowed`, `tests/test_drive_client.py`, `tests/test_google_api.py`, `tests/test_egress.py`, `test_egress_allowance.py`, `test_mcp_egress.py`, `test_calendar_subscription_fetch.py`, `test_caldav_hrefs.py`, `test_caldav_discovery.py`, `test_caldav_provider.py`, `test_google_provider.py`. |
| V1.3 | V1.3.7 | L2 | Template injection | not applicable | No template engine; texts for models are framed as data (`app/runtime/untrusted.py`), not evaluated as a template. |
| V1.3 | V1.3.8 | L2 | JNDI | not applicable | No Java/JNDI. |
| V1.3 | V1.3.9 | L2 | Memcache | not applicable | No Memcache (state only in Postgres, ADR 0007). |
| V1.3 | V1.3.10 | L2 | Format strings | met | Logs with fixed messages and `extra` fields; no format strings from input; i18next interpolates only named values, React encodes. |
| V1.3 | V1.3.11 | L2 | SMTP/IMAP injection | met | Since M11 the app reads mailboxes (IMAP, Gmail) and sends drafts (SMTP, Gmail). Headers are written only by `mail/mime/writing.compose`: a line break or control character in a header is `mail.header_invalid`, addresses only as ASCII without `=?`, names and subject with `=?` as encoded words of their own. SMTP speaks `MAIL`, `RCPT` and `DATA` step by step, the envelope is exactly the checked recipients (`wire/smtp_send.envelope`, `mail/outgoing.py`), the text with CRLF and leading dots doubled; IMAP commands carry search texts and folder names only as literals, identifiers only in fixed forms (`mail/remote_ids.py`). `tests/test_mail_writing.py::test_a_line_break_in_a_header_is_refused`, `tests/test_mail_drafts.py::test_a_line_break_in_a_header_is_refused`, `tests/test_mail_imap.py::test_a_remote_id_with_a_line_break_is_refused`, `tests/test_mail_smtp.py::test_exactly_the_given_recipients_and_the_mailboxs_sender_reach_the_server`. |
| V1.4 | V1.4.1 | L2 | Memory-safe strings | not applicable | No native code of our own (Python, TypeScript). |
| V1.4 | V1.4.2 | L2 | Integer overflows | met | Numbers with bounds in the schemas (`ge`/`le`, e.g. `limit` ≤ 100, generation ≤ 9 digits in `web/collab_proxy.py`); Python integers do not overflow. |
| V1.4 | V1.4.3 | L2 | Freeing memory | not applicable | Memory management by Python/Node; no native code of our own. |
| V1.5 | V1.5.1 | L1 | XML/XXE | met | Answers of CalDAV servers are read by `calendars/sync/caldav_xml.py` with the standard library's expat: DOCTYPE, entity declarations and external entities are refused, at most 8 MiB, depth 32, 250,000 elements, the text kept from an answer at most as large as the answer (buffered in pieces, review R15-2); read in a thread, never on the event loop. Otherwise only our own S3 client imports an XML parser; it reads only answers of the configured storage, which operations trust (trusted, not hardened). Office files are recognised only by their ZIP entries (`modules/wiki/filetypes.py`). `tests/test_caldav_xml.py`. |
| V1.5 | V1.5.2 | L2 | Unsafe deserialisation | met | Only JSON (Pydantic) and YAML with `SafeLoader` (`modules/skills/format.py`); no pickle. |

### V2 Validation and Business Logic

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V2.1 | V2.1.1 | L1 | Input rules documented | met | The OpenAPI document (`frontend/openapi.json`, checked with `npm run check:api`) describes every field with type, length, pattern and bounds; section "Inputs and limits". |
| V2.1 | V2.1.2 | L2 | Relations of combined data documented | met | Specification and user docs (ticket hierarchy, a sprint belongs to the space, status categories: `docs/TICKETS.md`; space roles: `docs/WIKI.md`). |
| V2.1 | V2.1.3 | L2 | Limits of the business logic documented | met | Section "Inputs and limits" of this document, settings in `docs/CONFIGURATION.md`, `docs/AI-AGENTS.md`, `docs/MCP.md`, `docs/STECKBRIEF.md`. |
| V2.2 | V2.2.1 | L1 | Positive check of all input | met | Every route takes Pydantic schemas with type, length, pattern, enumeration (`extra="forbid"` on changes); `tests/test_errors.py`, `tests/test_nul_input.py`, `tests/test_hostile_cursors.py`. In the frontend the routes let only checked search parameters through (`frontend/src/app/router/search.ts`, `search.test.ts`). |
| V2.2 | V2.2.2 | L1 | Check on a trusted layer | met | Checks in the backend's schemas and services; the frontend derives its zod schemas only from `openapi.json` (convenience, no security boundary). |
| V2.2 | V2.2.3 | L2 | Combinations plausible | met | Services check relations (a sprint belongs to the space by the foreign key `(sprint_id, space_id)`, hierarchy, generation of live editing); e.g. `tests/test_sprints*.py`, `tests/test_collab_grants.py`. |
| V2.3 | V2.3.1 | L1 | Flows only in order | met | OIDC/OAuth flows one-off and bound (`oidc/flow.py`, `oauth/flow.py`: `take` with DELETE…RETURNING), approvals/questions/proposals with state machines and `version`. `tests/test_oidc_flow.py`, `tests/test_oauth_flow.py`. |
| V2.3 | V2.3.2 | L2 | Limits implemented | met | Budgets per organisation/person/agent (`ai/budgets.py`), maximum numbers (personal agents, automations, external calls per run), sizes (`HERD_MAX_BODY_BYTES`, attachments, imports). `tests/test_ai_budgets.py`, `tests/test_body_limit.py`. |
| V2.3 | V2.3.3 | L2 | Transactions | met | One transaction per request (`core/db.py`, `auth/deps.py` SessionDep), per term, per event batch; failures roll back entirely. `tests/test_errors.py::test_a_deadlock_or_serialization_failure_asks_to_try_again`. |
| V2.3 | V2.3.4 | L2 | Locks against double booking | met | `version` columns with 409, row locks (`FOR UPDATE`, `SKIP LOCKED`), unique keys (e.g. `(automation_id, due_at)`, ticket numbers). `tests/test_concurrency.py`, `tests/test_budget_races.py`. |
| V2.4 | V2.4.1 | L2 | Anti-automation | met | Limited are sign-in, OIDC, `/mcp` per token, AI costs (budgets), the hashing queue, sizes and ordinary writes per person and agent (120 a minute, uploads 30 separately; 429 `rate.limited` with `Retry-After`; `core/write_limit.py`; M9b Task 18, J10). `tests/test_write_limit.py::test_writes_beyond_the_limit_answer_429_with_retry_after`, `test_agents_count_like_people`; `tests/test_write_limit_routes.py::test_every_unsafe_route_is_counted_or_exempt`. |

### V3 Web Frontend Security

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V3.2 | V3.2.1 | L1 | Content not in the wrong context | met | API answers with CSP `default-src 'none'`, attachments as `attachment` with CSP `sandbox` and `nosniff` (inline only raster images). `tests/test_security_headers.py::test_security_headers_on_every_public_route`, `tests/test_wiki_attachments.py`. |
| V3.2 | V3.2.2 | L1 | Show text as text | met | React renders texts as text nodes; no `dangerouslySetInnerHTML`, no `innerHTML` in the frontend. |
| V3.3 | V3.3.1 | L1 | Cookies Secure with prefix | met | Over https and with `HERD_COOKIE_SECURE` the cookies are named `__Host-herd_session`/`__Host-herd_oidc` and are Secure (`modules/auth/cookies.py`). `tests/test_cookie_security.py::test_cookies_are_httponly_samesite_and_secure_in_production`; production with an https address does not start without `HERD_COOKIE_SECURE` (`tests/test_config.py::test_production_start_refuses_unsafe_settings`). |
| V3.3 | V3.3.2 | L2 | SameSite fitting | met | Both cookies `SameSite=Lax` (navigation back from the IdP must carry the binding cookie); plus the CSRF header for writing requests. `tests/test_cookie_security.py`. |
| V3.3 | V3.3.3 | L2 | `__Host-` prefix | met | As V3.3.1; over https only the name with the prefix is read (`tests/test_cookie_security.py::test_a_plain_session_cookie_counts_nothing_over_https`). Over plain http (trying out) the names stay without a prefix, because browsers accept no prefix cookies there. |
| V3.3 | V3.3.4 | L2 | HttpOnly, token only through Set-Cookie | met | Session and binding cookie HttpOnly; the session token is only in `Set-Cookie` (never in the body, never in a URL). `tests/test_cookie_security.py`, `tests/test_auth.py`. |
| V3.4 | V3.4.1 | L1 | HSTS one year with subdomains | met | `max-age=31536000; includeSubDomains` on every answer over https (`core/security_headers.py`). `tests/test_security_headers.py::test_security_headers_on_every_public_route`, `test_hsts_only_over_https`. |
| V3.4 | V3.4.2 | L1 | CORS | met | No CORS: the app never sets `Access-Control-Allow-Origin` (no CORS middleware), foreign origins get no permission. |
| V3.4 | V3.4.3 | L2 | Content Security Policy | met | SPA: `default-src 'self'`, `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'` (`web/spa.py`); every other answer `default-src 'none'` and others (`core/security_headers.API_POLICY`). `tests/test_spa.py`, `tests/test_security_headers.py`. Swagger UI only outside production, without a CSP. |
| V3.4 | V3.4.4 | L2 | nosniff | met | On every answer (`core/security_headers.py`). `tests/test_security_headers.py`. |
| V3.4 | V3.4.5 | L2 | Referrer-Policy | met | `Referrer-Policy: same-origin` on every answer. `tests/test_security_headers.py`. |
| V3.4 | V3.4.6 | L2 | frame-ancestors | met | `frame-ancestors 'none'` on every answer (SPA, API, errors, attachments). `tests/test_security_headers.py::test_security_headers_on_every_public_route`. |
| V3.5 | V3.5.1 | L1 | CSRF | met | Writing methods under `/api` need `X-Requested-With: herd` (`auth/deps.csrf_guard`, for all `/api` routes in `web/public.py`); `/mcp` uses bearer tokens instead of cookies. `tests/test_auth.py::test_csrf_header_required_for_unsafe_methods`. |
| V3.5 | V3.5.2 | L1 | No bypassing the preflight | met | The required header is not CORS-safelisted, so it always triggers a preflight, which the app never permits (V3.4.2). |
| V3.5 | V3.5.3 | L1 | No effect through safe methods | met | State changes only through POST/PUT/PATCH/DELETE; the GET routes `…/oidc/{key}/start` and the callbacks are navigation steps of sign-in flows (one-off, bound, V2.3.1). |
| V3.5 | V3.5.4 | L2 | Separate applications on host names of their own | met | SPA, API and live editing are one application under one origin; operating requirement B2: a host name of its own, not shared with other applications. |
| V3.5 | V3.5.5 | L2 | postMessage | not applicable | The frontend does not use `postMessage` (only the collab process between its own worker threads in Node). |
| V3.7 | V3.7.1 | L2 | Only supported client technology | met | React 19, no plugin (Flash, applets or the like). |
| V3.7 | V3.7.2 | L2 | Redirects only to allowed targets | met | After the sign-in only app paths (`safeRedirect`, `frontend/src/app/router/search.ts`); outside only to the providers entered by admins (OIDC, OAuth). `frontend/src/app/router/search.test.ts`. |

### V4 API and Web Service

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V4.1 | V4.1.1 | L1 | Content-Type with character set | met | JSON as `application/json` (UTF-8 per RFC 8259), HTML/text with `charset=utf-8` (Starlette), downloads with the recognised type (text with `charset=utf-8`; HTML and anything unknown as `application/octet-stream`) and `nosniff`. |
| V4.1 | V4.1.2 | L2 | http→https only for browser endpoints | not applicable | The app never redirects; TLS and redirect are done by the ingress (operating requirement B1: redirect only for the interface, not for `/api` and `/mcp`). |
| V4.1 | V4.1.3 | L2 | Headers of intermediaries not forgeable | met | `X-Forwarded-For/-Proto` count only from `HERD_FORWARDED_ALLOW_IPS` (default `127.0.0.1`, uvicorn `forwarded_allow_ips`); no other identity headers. `README.md` operating notes. |
| V4.2 | V4.2.1 | L2 | Request smuggling | met | Message boundaries are set by uvicorn's HTTP parser (h11/httptools per RFC 9112); the ingress stands in front of the app. No parser of our own, no test of our own. |
| V4.3 | V4.3.1 | L2 | GraphQL costs | not applicable | No GraphQL. |
| V4.3 | V4.3.2 | L2 | GraphQL introspection | not applicable | No GraphQL. |
| V4.4 | V4.4.1 | L1 | WebSocket over TLS | met | The page chooses `wss` under https (`frontend/src/features/wiki/collab/connect.ts`); the only WebSocket is the relay `/collab` behind the same TLS endpoint. |
| V4.4 | V4.4.2 | L2 | Origin at the handshake | met | The relay checks `Origin` against `HERD_PUBLIC_URL` or the host (`web/collab_proxy.py`). `tests/test_collab_proxy.py::test_rejects_foreign_origin`, `test_origin_without_public_url_must_match_the_host`. |
| V4.4 | V4.4.3 | L2 | Tokens of their own for WebSockets | met | The browser uses the normal session; to the collab process goes, per connection, a grant `herd_cg_…` (256 bits, only SHA-256 stored, 10 minutes, bound to page and generation: `modules/wiki/collab_grants.py`). `tests/test_collab_grants.py`. |
| V4.4 | V4.4.4 | L2 | WebSocket token from the signed-in session | met | The grant comes into being only after the relay has checked the session cookie, the page and `page.edit`. `tests/test_collab_proxy.py::test_checks_session_and_page_edit_like_the_api`, `test_the_relay_sends_no_cookie_upstream`. |

### V5 File Handling

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V5.1 | V5.1.1 | L2 | File types and sizes documented | met | `docs/WIKI.md` (attachments: types, 25 MiB; import: ZIP, 100 MiB packed, 200 MiB unpacked, 2,000 entries), `docs/AI-AGENTS.md` (skills: SKILL.md/ZIP, 10 MiB), section "Files". |
| V5.2 | V5.2.1 | L1 | Size limits | met | `HERD_MAX_BODY_BYTES`, `HERD_ATTACHMENT_MAX_BYTES`, `HERD_IMPORT_MAX_BYTES`, time limits for bodies (`core/body_limit.py`, `core/uploads.py`). `tests/test_body_limit.py`. |
| V5.2 | V5.2.2 | L1 | Extension and content match | met | The type is recognised by the content (magic bytes, office/ZIP by the entries, text as UTF-8) and must match the extension (`modules/wiki/filetypes.py`). `tests/test_wiki_filetypes.py`, `tests/test_wiki_attachments.py`. |
| V5.2 | V5.2.3 | L2 | Check archives before unpacking | met | Count and unpacked size from the directory, Zip64 refused, before `zipfile` reads (`modules/wiki/archive.py`; skills use the same limits). `tests/test_wiki_archive_limits.py`, `tests/test_wiki_import_scale.py`. Backup archives (upload, check): manifest at most 64 MiB, never read whole if larger; "sparse" members and those whose size does not fit into the file are refused unread (`ops/archive.py`). `tests/test_backup_archive.py`. |
| V5.3 | V5.3.1 | L1 | Never execute uploads | met | Files are stored content-addressed under `HERD_DATA_DIR` outside the SPA directory (`core/storage.py`) and are delivered only with `nosniff` and a CSP with `sandbox` (raster images `inline` on request, everything else as a download). |
| V5.3 | V5.3.2 | L1 | Paths not from file names | met | Storage key `attachments/<org_id>/<sha256>` (`core/storage.py`); the name is metadata only. SPA paths without `..`/symlinks (`web/spa.py`, `tests/test_spa.py`). |
| V5.4 | V5.4.1 | L2 | File name in Content-Disposition | met | Always `Content-Disposition` with the stored name (`core/downloads.content_disposition`); names from the request are ignored. |
| V5.4 | V5.4.2 | L2 | File names encoded (RFC 6266) | met | ASCII fallback without quotation marks and control characters plus `filename*=UTF-8''…` (`core/downloads.py`). |
| V5.4 | V5.4.3 | L2 | Virus scan | gap | Built as an option (M9b Task 18, J11): with `HERD_CLAMAV_ADDRESS` a `clamd` run by operations checks attachments, wiki and skill imports before they are stored, fail closed, without an open database connection during the scan; since M11 also every attachment of a mail before it is downloaded (`mail/attachments.py`, `tests/test_mail_inbox.py::test_an_attachment_is_spooled_cut_by_the_child_scanned_and_always_a_download`); uploaded backup archives (owners only, database dump) stay unchecked (`core/virus_scan.py`; `tests/test_virus_scan.py::test_an_infected_upload_is_refused`, `test_an_unreachable_scanner_refuses_uploads_when_configured`; `tests/test_virus_scan_connection.py`). Off by default: without a configured scanner a documented deviation (decision of operations). |

### V6 Authentication

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V6.1 | V6.1.1 | L1 | Protection against guessing documented | met | Section "Sign-in": limits per address and per address+account, no lock a stranger could trigger, settings; feed token per feed and address (table "Limits"). |
| V6.1 | V6.1.2 | L2 | List of context words documented | met | Section "Sign-in", password rules. |
| V6.1 | V6.1.3 | L2 | All sign-in ways documented | met | Section "Sign-in" (password with optional TOTP, OIDC, access tokens for `/mcp`, feed token for fetching a calendar feed, key of an Obsidian vault, collab grant, internal token); `docs/SIGN-IN.md`, `docs/MCP.md`, `docs/CALENDAR.md`. |
| V6.2 | V6.2.1 | L1 | At least 8 characters | met | At least 10 (`core/password_rule.py`). `tests/test_users.py::test_create_validates_input`. |
| V6.2 | V6.2.2 | L1 | Password changeable | met | `POST /api/auth/me/password` and profile (`users/profile.py`, `features/profile/PasswordForm.tsx`). `tests/test_profile.py`. |
| V6.2 | V6.2.3 | L1 | A change needs the old and the new password | met | `PasswordChangeIn` requires both; a wrong old one 422 `auth.wrong_password`, failed attempts limited. `tests/test_profile.py`. |
| V6.2 | V6.2.4 | L1 | Check against the most common passwords | met | 142,518 most common passwords with 10 to 200 characters (Pwdb-Public, MIT) in `core/common_passwords.txt.gz`, ignoring case (`core/password_check.py`); every password that people or admins set, and that of the first owner (`HERD_BOOTSTRAP_ADMIN_PASSWORD`). `tests/test_password_guessing.py`, `tests/test_bootstrap_password.py`. |
| V6.2 | V6.2.5 | L1 | No composition rules | met | Only length 10 to 200; every character allowed. `tests/test_password_guessing.py::test_any_composition_of_an_unguessable_password_is_accepted`. |
| V6.2 | V6.2.6 | L1 | Password fields masked | met | `type="password"` in sign-in, profile, people administration (`LoginPage.tsx`, `PasswordForm.tsx`, `CreateUserDialog.tsx`, `EditUserDialog.tsx`). |
| V6.2 | V6.2.7 | L1 | Pasting and password managers allowed | met | No interception of pasting; `autoComplete="current-password"`/`"new-password"`. |
| V6.2 | V6.2.8 | L1 | Check the password exactly | met | argon2 over the unchanged string (no truncating, no trimming, no conversion; over 200 characters is refused, not truncated): `core/security.py`, `auth/schemas.py`. |
| V6.2 | V6.2.9 | L2 | At least 64 characters allowed | met | Up to 200 characters (`core/password_rule.py`). |
| V6.2 | V6.2.10 | L2 | No forced change | met | Passwords do not expire. |
| V6.2 | V6.2.11 | L2 | Prevent context words | met | Product, organisation, email (local part, domain), name (`core/password_check.context_words`); also for the first owner's password from `HERD_BOOTSTRAP_ADMIN_PASSWORD` (otherwise the start aborts). `tests/test_password_guessing.py::test_a_guessable_new_password_is_refused`, `tests/test_bootstrap_password.py`. |
| V6.2 | V6.2.12 | L2 | Check against breached passwords | met | The list from V6.2.4 comes from breach collections (top million of Pwdb-Public). Not queried is a complete breach corpus (such as Have I Been Pwned through k-anonymity): that would be an outside call at every password change (note H1). |
| V6.3 | V6.3.1 | L1 | Protection against credential stuffing implemented | met | `auth/service.py` (limits per address and per address+account, dummy hash for unknown accounts), OIDC per address. `tests/test_login_limits.py`, `tests/test_auth.py::test_login_is_rate_limited`. The second factor: 5 wrong codes a minute, 10 in 24 hours lock it for an hour (`totp/factor.py`). `tests/test_totp_lock.py`. |
| V6.3 | V6.3.2 | L1 | No default accounts | met | The first account comes only from `HERD_BOOTSTRAP_ADMIN_EMAIL`/`_PASSWORD` (Compose requires the password, no default value) or, as long as there is nobody, through the [setup](#setup) with the setup code (100 bits from `HERD_SECRET_KEY`, wrong codes limited per address, then closed for good). `tests/test_auth.py::test_bootstrap_without_credentials_creates_nothing`, `tests/test_setup_routes.py::test_the_31st_wrong_code_from_one_address_is_429`, `::test_after_the_completion_both_posts_are_404`. |
| V6.3 | V6.3.3 | L2 | Multi-factor authentication | gap | TOTP exists for every person with a password (M9b Task 16, `totp/`), but voluntary: Jan's answer J3 (only optional, also for owners and admins). Through OIDC the provider provides the second factor. Documented deviation. |
| V6.3 | V6.3.4 | L2 | No undocumented ways, same strength | met | Section "Sign-in" names all ways; `/mcp` accepts only access tokens, fetching a feed only its feed token, `/internal` only the internal token, everything else only the session. Whoever has switched TOTP on gives the code after the password and after an OIDC provider, and for every new access token and every new feed (`totp/gate.py`). A feed token counts failed attempts like the sign-in and answers every refusal the same way (`calendars/feed_auth.py`). `tests/test_totp_oidc.py`, `tests/test_totp_tokens.py`, `tests/test_calendar_feeds.py`, `tests/test_calendar_feed_fetch.py`. |
| V6.4 | V6.4.1 | L1 | Initial passwords | not applicable | The system generates no initial passwords or activation codes (admins set a password, or the person signs in through OIDC). |
| V6.4 | V6.4.2 | L1 | No password hints/security questions | met | There are none. |
| V6.4 | V6.4.3 | L2 | Secure reset | met | No self-service reset; an admin (`user.manage`, an owner's password only an owner) sets a new one, all sessions end, audit `user.password_changed` (`users/service.py`). `tests/test_users.py`. |
| V6.4 | V6.4.4 | L2 | Lost second factor | met | Recovery codes (once per code) or a reset by an admin (`user.manage`, an owner's only an owner) with audit `user.totp_reset`; the docs require the same identity check as when the account was created (`users/service.reset_totp`, `docs/SIGN-IN.md`). `tests/test_totp_admin.py`. |
| V6.5 | V6.5.1 | L2 | One-time codes only once | met | A TOTP step counts only if it is newer than the last one accepted (one statement, `totp/repository.use_step`); a recovery code is deleted by the statement that accepts it. `tests/test_totp_setup.py::test_the_code_that_confirmed_cannot_turn_it_off`, `::test_an_earlier_step_is_refused_after_a_later_one`, `tests/test_totp_sign_in.py::test_a_recovery_code_opens_the_session_once`, `::test_a_used_step_is_refused_at_sign_in`. |
| V6.5 | V6.5.2 | L2 | Recovery codes hashed | met | 120 random bits each (over 112), so SHA-256 without salt is allowed; only the hash is in `totp_recovery_code` (`totp/recovery.py`). `tests/test_totp_setup.py::test_confirming_turns_it_on_with_ten_hashed_recovery_codes`. |
| V6.5 | V6.5.3 | L2 | Seeds from a CSPRNG | met | TOTP keys of 160 bits and recovery codes from `secrets.token_bytes` (`totp/codes.new_secret`, `totp/recovery.new_codes`); the key is stored `enc:` under `HERD_SECRET_KEY`. `tests/test_totp_codes.py::test_new_secrets_are_160_random_bits_in_base32`. |
| V6.5 | V6.5.4 | L2 | At least 20 bits | met | Recovery codes 120 bits; TOTP six digits (RFC 6238). |
| V6.5 | V6.5.5 | L2 | Lifetime of codes | met | TOTP step 30 s, at most one step before and after accepted; a pending sign-in holds 5 minutes (`totp/codes.py`, `totp/challenges.py`). `tests/test_totp_codes.py::test_the_current_step_and_one_on_either_side_match`, `tests/test_totp_sign_in.py::test_codes_outside_the_window_are_refused`, `::test_a_challenge_expires`. |
| V6.6 | V6.6.1 | L2 | SMS/phone | not applicable | No out-of-band method. |
| V6.6 | V6.6.2 | L2 | Out-of-band bound | not applicable | No out-of-band method. |
| V6.6 | V6.6.3 | L2 | Out-of-band against guessing | not applicable | No out-of-band method. |
| V6.8 | V6.8.1 | L2 | No identity through another IdP | met | Linking by `(provider_id, subject)` (`oidc/models.py` `user_identity`, `oidc/accounts.py`); email only if the provider is authoritative for it. `tests/test_oidc_admission.py`, `tests/test_oidc_flow.py`. |
| V6.8 | V6.8.2 | L2 | Always verify signatures | met | PyJWT with the provider's JWKS, never unsigned (`oidc/id_token.py`). `tests/test_oidc_id_token.py::test_verify_id_token_refuses`. |
| V6.8 | V6.8.3 | L2 | SAML assertions one-off | not applicable | No SAML. |
| V6.8 | V6.8.4 | L2 | Strength of the IdP sign-in | met | No function requires a particular strength; documented assumption: an OIDC sign-in counts as one factor (`acr`/`amr` are not evaluated). Section "Sign-in". |

### V7 Session Management

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V7.1 | V7.1.1 | L2 | Time limits documented | met | Section "Sessions": 7 days absolute, 24 hours without use, deviation from NIST SP 800-63B reasoned. |
| V7.1 | V7.1.2 | L2 | Concurrent sessions documented | met | Section "Sessions": no maximum, every device a session. |
| V7.1 | V7.1.3 | L2 | Federated sessions documented | met | Section "Sessions": the app's session is independent of the IdP's; no single logout. |
| V7.2 | V7.2.1 | L1 | Check in the backend | met | Every request resolves the cookie in Postgres (`auth/service.resolve`). |
| V7.2 | V7.2.2 | L1 | Dynamic tokens | met | Random reference tokens per sign-in (`core/security.new_session_token`). |
| V7.2 | V7.2.3 | L1 | 128 bits from a CSPRNG | met | 256 bits from `secrets.token_urlsafe(32)`, only SHA-256 stored. `tests/test_auth.py::test_session_token_is_stored_hashed`. |
| V7.2 | V7.2.4 | L1 | New token at sign-in, the old one ends | met | Every sign-in (password, OIDC) creates a new token and ends the one brought along (`auth/service.end_replaced`). `tests/test_cookie_security.py::test_signing_in_again_ends_the_session_it_replaces`, `test_an_oidc_sign_in_ends_the_session_it_replaces`. |
| V7.3 | V7.3.1 | L2 | Idle timeout | met | `HERD_SESSION_IDLE_HOURS` (default 24, 0 = off): without a request the session ends; `user_session.last_used_at`, written at most once a minute; neither the live connection nor the requests the app makes on its own after more than 60 s without input in the tab (`X-Herd-Unattended`) count, a tab with input reports at most every 5 minutes (`POST /api/auth/me/touch`); the end is recorded on the session (`auth/repository.running`, `touch`, `end_idle`; M9b Task 18, J7). `tests/test_session_idle.py::test_an_idle_session_ends_after_the_idle_hours`, `test_last_used_is_written_at_most_once_a_minute`, `test_a_request_marked_unattended_is_no_use`, `test_the_touch_is_a_use_and_no_write`; `tests/test_review_t18_idle.py`; `tests/test_session_idle_end.py`; `frontend/src/lib/attention.test.ts`. |
| V7.3 | V7.3.2 | L2 | Absolute maximum duration | met | `HERD_SESSION_TTL_HOURS` (default 168), never extended (`auth/service.open_session`). `tests/test_auth.py::test_expired_session_is_rejected`. |
| V7.4 | V7.4.1 | L1 | Signing out ends the session in the backend | met | `end_by_hash` sets the expiry to now (`auth/repository.py`). `tests/test_auth.py::test_logout_invalidates_session`. Deliberate exception (review M2 R2): a live editing session that is already open still saves its last changes for up to an hour, but admits nobody new. |
| V7.4 | V7.4.2 | L1 | Deactivating ends all sessions | met | `users/service.deactivate` deletes them. `tests/test_users.py::test_deactivate_deletes_sessions_and_blocks_login`. |
| V7.4 | V7.4.3 | L2 | Other sessions end after a factor changes | met | A password change (one's own or by admins) and unlinking an OIDC identity end all other sessions; deleting a provider ends the sessions of all people linked with it. `tests/test_profile.py`, `tests/test_oidc_admin.py::test_unlinking_an_identity_ends_the_persons_other_sessions`, `tests/test_oidc_provider_sessions.py`. |
| V7.4 | V7.4.4 | L2 | Signing out reachable everywhere | met | Person menu in the header of every signed-in page (`frontend/src/app/shell/UserMenu.tsx`). |
| V7.4 | V7.4.5 | L2 | Admins end sessions | met | `POST /api/admin/users/{id}/sign-out` and the button "Sign out everywhere" in the people administration (`users/service.sign_out`, `UsersPage.tsx`). `tests/test_users.py::test_an_administrator_signs_a_person_out_everywhere`, `AdminPages.test.tsx`. |
| V7.5 | V7.5.1 | L2 | Signing in again before sensitive changes | met | Nobody can change their email themselves, the password and TOTP only with the old password. A new OIDC link requires the password or a fresh sign-in through a provider in this session (`prompt=login`, `max_age=600`, `auth_time` checked), at most 10 minutes old; otherwise 403 `auth.reauth_required`. Limit: an ID token without `auth_time` counts as fresh (`oidc/fresh.recent`); whether the sign-in was really fresh is then decided by the provider. Google, the template, documents neither `prompt=login` nor `max_age` and probably never sends `auth_time`, so there the protection depends on Google's own prompt (`auth/reauth.py`, `oidc/fresh.py`, dialog `ReauthDialog.tsx`; M9b Task 18, J9). `tests/test_link_reauth.py::test_linking_needs_a_password_or_a_fresh_sign_in`, `test_an_ordinary_provider_sign_in_is_no_proof`, `test_the_proof_asks_for_a_fresh_login_and_checks_auth_time`, `LinkReauth.test.tsx`. |
| V7.5 | V7.5.2 | L2 | See and end one's own sessions | met | Profile "Signed-in devices": running sessions with a device hint (without version), sign-in time and last use, per session "Sign out" and "Sign out all others"; another person's session answers like an unknown one, audit `user.session_ended` (`auth/own_sessions.py`, `features/profile/sessions/`; M9b Task 18, J8). `tests/test_own_sessions.py`, `Sessions.test.tsx`. |
| V7.6 | V7.6.1 | L2 | Federated lifetime as documented | met | Section "Sessions": at most `HERD_SESSION_TTL_HOURS` after the IdP sign-in, then anew through the IdP. |
| V7.6 | V7.6.2 | L2 | Session only with the person's action | met | An OIDC session comes into being only after the click on the provider and with a bound flow (`oidc/flow.py`, binding cookie against login CSRF). `tests/test_oidc_flow.py`. |

### V8 Authorization

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V8.1 | V8.1.1 | L1 | Authorisation rules documented | met | Specification section 5 (roles, rights, spaces), role tables in `docs/WIKI.md`, `docs/TICKETS.md`, `docs/AI-AGENTS.md`; in the code `core/permissions.py`, `core/access.py`. |
| V8.1 | V8.1.2 | L2 | Field rules documented | met | `CLAUDE.md` and specification: what is visible per role (e.g. redacted run results, personal mark, `message.personal`, never `password_hash`/secrets); answer schemas fix the fields. |
| V8.2 | V8.2.1 | L1 | Functions only with a right | met | `require`/`can` in the service; every admin route 403 without the right. `tests/test_route_guards.py`, `tests/test_route_table.py`. |
| V8.2 | V8.2.2 | L1 | Data only with a right (IDOR) | met | Visibility filtered in SQL (`core/access.py`, `ai/policy_filters.py`); what is invisible answers like an unknown ID. `tests/test_route_hiding.py`, `tests/test_hostile_cursors.py`. |
| V8.2 | V8.2.3 | L2 | Fields only with a right | met | Answer schemas without secret fields (`users/schemas.py`: never `password_hash`; secrets only as kind/state), redacted runs (`agents/run_view.py`). e.g. `tests/test_oauth_secrecy.py`, `tests/test_token_secrecy.py`. |
| V8.3 | V8.3.1 | L1 | Enforcement in the backend | met | All decisions in services/SQL; the frontend shows only by `permissions`/`my_role` (rule 12). |
| V8.4 | V8.4.1 | L2 | Tenant separation | met | `org_id` on every table, every query by the actor's organisation. `tests/test_users.py::test_other_organisations_are_invisible`, `tests/test_mcp_other_org.py`. |

### V9 Self-contained Tokens

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V9.1 | V9.1.1 | L1 | Signature before content | met | The only self-contained tokens are ID tokens; PyJWT checks the signature before a claim is read (`oidc/id_token.py`). `tests/test_oidc_id_token.py`. |
| V9.1 | V9.1.2 | L1 | Algorithm allowlist | met | Only RS256 and ES256, never `none` or HMAC. `tests/test_oidc_id_token.py::test_verify_id_token_refuses`. |
| V9.1 | V9.1.3 | L1 | Keys only from a trusted source | met | Keys only from the entered provider's JWKS (stored, through `core/egress.py`); `jku`/`x5u`/`jwk` in the header are never used (`oidc/keys.py`). `tests/test_oidc_google_and_keys.py`. |
| V9.2 | V9.2.1 | L1 | Validity period | met | `exp`, `iat`, `nbf` with 60 s leeway. `tests/test_oidc_id_token.py::test_a_token_within_the_leeway_is_accepted`, `test_verify_id_token_refuses`. |
| V9.2 | V9.2.2 | L2 | Right token type | met | Only ID tokens prove a sign-in; access tokens of connectors are passed on only to their origin, never used for sign-in; our own tokens are reference tokens with a prefix (`herd_pat_`, `herd_agt_`, `herd_cal_`, `herd_obs_`, `herd_cg_`). |
| V9.2 | V9.2.3 | L2 | Audience | met | `aud` must contain the client ID, with several, `azp` must equal it. `tests/test_oidc_id_token.py`. |
| V9.2 | V9.2.4 | L2 | Audience when issuing | not applicable | The app issues no self-contained tokens. |

### V10 OAuth and OIDC

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V10.1 | V10.1.1 | L2 | Tokens only where needed | met | OAuth tokens of the connectors stay in the backend (`enc:`), plaintext only in `connectors/credentials.headers_for` for their origin (`connectors/moving.py`); the browser never sees them. `tests/test_oauth_secrecy.py`. |
| V10.1 | V10.1.2 | L2 | Values only from one's own flow | met | OIDC: `state`, `nonce`, PKCE 256 bits each, bound to the browser (binding cookie) and one-off; OAuth of the connectors: `state` bound to the session (`oauth/flow.py`). `tests/test_oidc_flow.py`, `tests/test_oauth_flow.py`. |
| V10.2 | V10.2.1 | L2 | CSRF in the code flow | met | PKCE S256 and `state` in both clients. `tests/test_oidc_flow.py::test_the_authorization_request_carries_pkce_nonce_and_the_public_callback`. |
| V10.2 | V10.2.2 | L2 | Mix-up protection | met | OIDC: a callback URL of its own per provider, `iss` in the ID token exact. Connectors: a callback URL of its own per OAuth app, an answer only at the address of its flow, `iss` (RFC 9207) against the app's issuer (`oauth/callbacks.py`; M9b Task 18, J13). `tests/test_oauth_mixup.py::test_callback_per_client_and_iss_checked`. |
| V10.3 | V10.3.1 | L2 | Resource server: audience | met | `/mcp` accepts only our own reference tokens (`herd_pat_`/`herd_agt_`), valid only there (`modules/tokens`). `tests/test_token_resolve.py`. |
| V10.3 | V10.3.2 | L2 | Resource server: decision by claims | met | At every call: the person's rights, the token's spaces, the AI policy (`mcp_tools`, `tokens`). `tests/test_token_reach.py`, `tests/test_token_no_ai.py`. |
| V10.3 | V10.3.3 | L2 | Resource server: person unambiguous | met | The token refers to exactly one person or one agent (`tokens/models.py`). |
| V10.3 | V10.3.4 | L2 | Resource server: strength | not applicable | No function requires a particular sign-in strength. |
| V10.4 | V10.4.1 | L1 | AS: redirect URIs | not applicable | The app is no authorisation server (access tokens come into being in the interface, not through OAuth). |
| V10.4 | V10.4.2 | L1 | AS: code one-off | not applicable | No authorisation server. |
| V10.4 | V10.4.3 | L1 | AS: code short-lived | not applicable | No authorisation server. |
| V10.4 | V10.4.4 | L1 | AS: only necessary grants | not applicable | No authorisation server. |
| V10.4 | V10.4.5 | L1 | AS: refresh token replay | not applicable | No authorisation server. |
| V10.4 | V10.4.6 | L2 | AS: require PKCE | not applicable | No authorisation server. |
| V10.4 | V10.4.7 | L2 | AS: dynamic registration | not applicable | No authorisation server. |
| V10.4 | V10.4.8 | L2 | AS: refresh token expiry | not applicable | No authorisation server. |
| V10.4 | V10.4.9 | L2 | AS: revocation by users | not applicable | No authorisation server. (People and admins revoke our own access tokens in the interface: `tests/test_token_api.py`, `tests/test_token_admin.py`.) |
| V10.4 | V10.4.10 | L2 | AS: client authentication | not applicable | No authorisation server. |
| V10.4 | V10.4.11 | L2 | AS: only necessary scopes | not applicable | No authorisation server. |
| V10.5 | V10.5.1 | L2 | OIDC: replay of the ID token | met | `nonce` from one's own flow must match; the flow is one-off (`oidc/flow.py`, `oidc/id_token.py`). `tests/test_oidc_id_token.py`, `tests/test_oidc_flow.py`. |
| V10.5 | V10.5.2 | L2 | OIDC: person by `sub` | met | `user_identity (provider_id, subject)`. `tests/test_oidc_flow.py::test_a_trusted_email_links_and_the_next_sign_in_finds_the_subject`. |
| V10.5 | V10.5.3 | L2 | OIDC: issuer of the metadata exact | met | Discovery is refused if `issuer` does not exactly equal the entered one (`oidc.issuer_mismatch`, `oidc/keys.py`). `tests/test_oidc_google_and_keys.py`. |
| V10.5 | V10.5.4 | L2 | OIDC: `aud` = client ID | met | As V9.2.3. |
| V10.5 | V10.5.5 | L2 | OIDC: back-channel logout | not applicable | Not offered. |
| V10.6 | V10.6.1 | L2 | OP: response modes | not applicable | The app is no OpenID provider. |
| V10.6 | V10.6.2 | L2 | OP: forced sign-out | not applicable | No OpenID provider. |
| V10.7 | V10.7.1 | L2 | AS: consent | not applicable | No authorisation server. |
| V10.7 | V10.7.2 | L2 | AS: content of the consent | not applicable | No authorisation server. |
| V10.7 | V10.7.3 | L2 | AS: managing consents | not applicable | No authorisation server. |

### V11 Cryptography

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V11.1 | V11.1.1 | L2 | Key management documented | met | Section "Cryptography" (lifecycle of `HERD_SECRET_KEY`, rotation with `scripts/rotate_secrets.py`, key identifier in the backup manifest); `docs/AI.md`, `docs/BACKUP.md`. |
| V11.1 | V11.1.2 | L2 | Crypto inventory | met | Section "Cryptography". |
| V11.2 | V11.2.1 | L2 | Proven implementations | met | `cryptography` (Fernet, HKDF), `argon2-cffi`, `hashlib`, `secrets`, PyJWT with `cryptography`; no algorithm of our own. |
| V11.2 | V11.2.2 | L2 | Crypto agility | met | `enc:` values can be re-encrypted under a new key (`scripts/rotate_secrets.py`, `tests/test_secrets.py::test_rotation_reencrypts_under_the_new_key`); argon2 hashes carry their parameters and are replaced at login when the parameters are new (`tests/test_auth.py::test_a_login_rehashes_a_password_stored_with_old_parameters`). |
| V11.2 | V11.2.3 | L2 | At least 128 bits of security | met | Our own primitives: AES-128 + HMAC-SHA256, SHA-256, 256-bit tokens, argon2id. The IdPs' signing keys are chosen by the provider (Google: RSA-2048, about 112 bits); the app accepts only RS256/ES256. |
| V11.3 | V11.3.1 | L1 | No insecure modes | met | Fernet (AES-CBC with a random IV, encrypt-then-MAC); no ECB, no RSA padding. |
| V11.3 | V11.3.2 | L1 | Only approved methods | met | AES (Fernet) for stored secrets; TLS through the standard libraries. |
| V11.3 | V11.3.3 | L2 | Protection against tampering | met | Fernet authenticates (HMAC-SHA256); a changed value does not decrypt. `tests/test_secrets.py::test_a_wrong_key_does_not_decrypt`. |
| V11.4 | V11.4.1 | L1 | Only approved hash functions | met | SHA-256 (tokens, checksums, fingerprints), HMAC-SHA256, HKDF-SHA256; no MD5/SHA-1. |
| V11.4 | V11.4.2 | L2 | Password hashing | met | argon2id with the library's default parameters (RFC 9106: 64 MiB, t=3, p=4) (`core/security.py`). |
| V11.4 | V11.4.3 | L2 | Collision-resistant hashes | met | SHA-256 (256 bits) for integrity (archives, attachments, fingerprints). |
| V11.4 | V11.4.4 | L2 | Keys from passwords | not applicable | No key is derived from a password: `HERD_SECRET_KEY` is a random value (at least 32 characters, `openssl rand -hex 32`), HKDF from it. |
| V11.5 | V11.5.1 | L2 | Randomness with 128 bits | met | Tokens, `state`, `nonce`, verifiers, bindings: `secrets.token_urlsafe(32)`; UUIDs are only identifiers, never secrets. |
| V11.6 | V11.6.1 | L2 | Public-key methods | met | Only verifying RS256/ES256 signatures (PyJWT/`cryptography`); the app generates no key pairs. |

### V12 Secure Communication

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V12.1 | V12.1.1 | L1 | TLS 1.2/1.3 | not applicable | TLS ends at the ingress or reverse proxy, lies with operations (operating requirement B1). |
| V12.1 | V12.1.2 | L2 | Recommended cipher suites | not applicable | As V12.1.1, lies with operations (B1). |
| V12.1 | V12.1.3 | L2 | mTLS client certificates | not applicable | No sign-in with client certificates. |
| V12.2 | V12.2.1 | L1 | TLS to all external services | not applicable | As V12.1.1, lies with operations (B1). The app sets HSTS and requires an https address for OIDC. |
| V12.2 | V12.2.2 | L1 | Publicly trusted certificates | not applicable | As V12.1.1, lies with operations (B1). |
| V12.3 | V12.3.1 | L2 | Encrypted to the database and services | met | The app's outgoing calls (AI, MCP, OIDC, OAuth, restic, calendar subscriptions, Google with calendar, Drive and Gmail) only over https; IMAP and SMTP only with TLS from the start or STARTTLS, names and certificate always checked (`core/egress_tcp.tls`, a loose context is an error; `tests/test_egress_tcp.py::test_tls_refuses_a_context_that_does_not_check_names`), signed in only with `PLAIN` in the encrypted channel; CalDAV likewise, except to a host that operations themselves enter in `HERD_CALENDAR_ALLOWED_HOSTS` (a calendar server in their own network without TLS): there `http://` may be used, with the person's password as `Basic` (`caldav/hrefs.py`, `origin_not_https` for every other host). That is a deliberate decision of operations, without an entry it does not exist; https remains recommended internally too (`docs/CALENDAR.md`, "Operations"; `tests/test_caldav_hrefs.py`); to the database TLS per `HERD_DATABASE_SSLMODE` and `HERD_DATABASE_SSLROOTCERT` for asyncpg and `pg_dump`/`pg_restore` (`core/db_tls.py`, `ops/pgtools.py`; chart `database.sslMode`, `database.caSecret`, recommended `verify-full`; M9b Task 18, J12 a). `tests/test_database_tls.py::test_sslmode_reaches_asyncpg_and_pg_dump`. |
| V12.3 | V12.3.2 | L2 | TLS clients check certificates | met | httpx with certificate checks, also with a pinned address (`core/egress.py`). `tests/test_egress.py::test_tls_to_a_pinned_address_still_verifies_the_name`. |
| V12.3 | V12.3.3 | L2 | TLS between internal HTTP services | gap | API ↔ collab process (WebSocket and internal API, port 9090) run unencrypted in the cluster; protected only by NetworkPolicy and the internal token. J12 (b): deviation, operating requirement a mesh with mTLS or NetworkPolicy. |
| V12.3 | V12.3.4 | L2 | Trusted certificates internally | gap | Follows from V12.3.3. J12 (b): deviation. |

### V13 Configuration

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V13.1 | V13.1.1 | L2 | Communication documented | met | Section "Connections". |
| V13.2 | V13.2.1 | L2 | Services authenticated to each other | met | Collab → API carries, per call, a short-lived grant and the internal token, which can be changed without downtime (`HERD_INTERNAL_TOKEN_PREVIOUS`, `web/internal.py`; M9b Task 18, J12 c). Database: a service account of its own with a password, over TLS if wanted. `tests/test_internal_token_rotation.py::test_both_internal_tokens_are_accepted`. |
| V13.2 | V13.2.2 | L2 | Least privilege of the service accounts | met | Containers run without root (uid 10001). Database: separate roles as an option, the runtime role only with data rights (`alembic_version` read only), migration, backup and restore with the role that owns the schema (`core/db_roles.py`, `HERD_MIGRATE_DATABASE_URL`, `HERD_DATABASE_RUNTIME_ROLE`; Compose `compose.roles.yml`, chart `database.migrate.*`; M9b Task 18, J14). Default one role (documented); in `compose.roles.yml` the service `app` (role `all`) knows the migration role's password, there the separation protects against SQL injection, not against code in the container (`BACKUP.md`). No superuser (review M9b F2-1): the shipped stacks (Compose with all overlays, Docker server stack, chart with `postgresql.enabled`) connect app, migration and backup as `herd_owner` (only `LOGIN`, owner of the database), created at every start by `python -m app.stack db-owner` (`app/stack/db_owner.py`) as the superuser; so the dump of an archive cannot run `COPY … TO PROGRAM`. The administration refuses restoring as a superuser (409 `restore.superuser_refused`), the command line too without `--allow-superuser` (risk in `BACKUP.md`, "What an archive may run"). `tests/test_database_roles.py::test_the_runtime_role_cannot_alter_the_schema`, `test_the_runtime_role_only_reads_the_recorded_revision`, `tests/test_review2_m9b_dump_allowed_entry.py`, `tests/test_stack_db_owner.py`, `tests/test_docker_server_compose.py::test_the_app_never_connects_as_the_superuser`. |
| V13.2 | V13.2.3 | L2 | No default credentials | met | Compose requires `POSTGRES_PASSWORD` and the bootstrap password without a default value (`deploy/compose/compose.yml`); `HERD_INTERNAL_TOKEN` at least 32 characters (`tests/test_config.py`). |
| V13.2 | V13.2.4 | L2 | Allowlist for targets outside | met | Outside only to targets that admins enter (AI connections, MCP servers, OIDC providers, OAuth clients) or moderators as a calendar subscription, or that every person with `calendar.sync` (every active non-guest person, as long as sync is switched on) names for her CalDAV account (discovery without credentials, connecting and the rounds with PROPFIND, REPORT, GET, PUT and DELETE; at most 30 such requests in 10 minutes, `sync/remote_limit.py`), and only to public addresses (private ones only through an allowlist; an entry in `HERD_CALENDAR_ALLOWED_HOSTS` holds for subscriptions and CalDAV at once): `core/egress.py`, `core/egress_allowance.py`; in the chart additionally NetworkPolicy egress. |
| V13.2 | V13.2.5 | L2 | Server with an allowlist | met | As V13.2.4; files only under `HERD_DATA_DIR`, SPA only from `HERD_STATIC_DIR`. |
| V13.3 | V13.3.1 | L2 | Secret management | met | Secrets from the environment or Kubernetes Secrets (`existingSecret`, `HERD_DATABASE_PASSWORD_FILE`), stored ones as `enc:` under `HERD_SECRET_KEY` (since M11 also IMAP/SMTP passwords and the Google tokens of Drive and Gmail; page cursors of Drive and mail sealed with a key derived from it); nothing in the code or image (`.dockerignore`). `tests/test_secrets.py`, `tests/test_config.py`. |
| V13.3 | V13.3.2 | L2 | Least privilege for secrets | met | `env:` references only to `HERD_AI_*`/`HERD_OIDC_*`, without the app's own settings (`core/secrets.py`); the collab process gets only the internal token, restic only its own environment (`app/ops`). `tests/test_secrets.py::test_env_references_are_limited_to_the_ai_prefix`. |
| V13.4 | V13.4.1 | L1 | No version control data | met | The image contains only released paths (`.dockerignore` with `*` and exceptions), no `.git`. |
| V13.4 | V13.4.2 | L2 | No debug mode | met | FastAPI without `debug`, no Swagger UI in production (`web/public.py`, `tests/test_errors.py::test_swagger_ui_is_not_served_in_production`), errors without a stack trace (V16.5.1). |
| V13.4 | V13.4.3 | L2 | No directory listings | met | The SPA delivers only files, else `index.html` (`web/spa.py`, `tests/test_spa.py`). |
| V13.4 | V13.4.4 | L2 | No TRACE | met | TRACE answers 404/405 and mirrors nothing. `tests/test_spa.py::test_trace_is_not_supported`. |
| V13.4 | V13.4.5 | L2 | Docs and monitoring not open | met | `/metrics` and probes only on the internal port 9090 (`web/internal.py`); Swagger UI not in production. `/api/openapi.json` stays public on purpose (it describes only the interface, no data). |

### V14 Data Protection

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V14.1 | V14.1.1 | L2 | Data classified | met | Section "Data classes". |
| V14.1 | V14.1.2 | L2 | Protection requirements per class | met | Section "Data classes". |
| V14.2 | V14.2.1 | L1 | No sensitive data in URLs | met | Tokens only in cookies or `Authorization`; secrets never in URLs (rule 10). Exception by protocol: `code`/`state` of the OAuth/OIDC callbacks, one-off and short-lived; their paths are excluded from tracing. |
| V14.2 | V14.2.2 | L2 | No caching in servers | met | `Cache-Control: no-store` on all answers under `/api` and `/mcp`; downloads `private, no-cache`. `tests/test_security_headers.py::test_api_answers_are_not_stored_by_browsers`. |
| V14.2 | V14.2.3 | L2 | No data to third parties | met | No trackers, no requests to third parties from the browser (`default-src 'self'`); data to AI providers only by policy and assignment (`ai/policy.py`); an earlier answer of an agent carries the spaces of its run and is left out where their policy does not admit the connection (`agents/carried.py`, `tests/test_history_policy_recheck2.py`); known limit: a page's state (`no_ai`, trash, a move) is not carried along (`docs/AI-AGENTS.md`). |
| V14.2 | V14.2.4 | L2 | Protection by class implemented | met | Retention catalogue (`core/retention.py`, `tests/test_retention.py`), log rules (V16.2.5), encryption of the secrets (V11). |
| V14.3 | V14.3.1 | L1 | Delete client data at sign-out | met | At sign-out the frontend empties the query cache, even without the server (`features/auth/queries.ts` `useLogout`, `onSettled`). |
| V14.3 | V14.3.2 | L2 | Anti-caching headers | met | As V14.2.2. |
| V14.3 | V14.3.3 | L2 | Nothing sensitive in browser storage | met | `localStorage` holds only the language (`frontend/src/lib/i18n.ts`); no content, no tokens. |

### V15 Secure Coding and Architecture

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V15.1 | V15.1.1 | L1 | Deadlines for vulnerable components | met | Section "Dependencies". |
| V15.1 | V15.1.2 | L2 | Inventory of components (SBOM) | met | Locked dependencies with hashes (`backend/uv.lock`, `package-lock.json` of the three packages) from PyPI/npm, licence check `backend/scripts/check_licenses.py`; Trivy checks the image. |
| V15.1 | V15.1.3 | L2 | Expensive functions documented | met | `docs/STECKBRIEF.md` "Functions with run time and costs", section "Inputs and limits". |
| V15.2 | V15.2.1 | L1 | Components within the deadlines | met | As of 2026-11-15: `pip-audit` (runtime dependencies) and `npm audit --audit-level=high` (frontend, collab, e2e) without findings; in the CI on every run (the CI currently starts no jobs because of the account). |
| V15.2 | V15.2.2 | L2 | Protection of availability | met | Time and size limits, hashing queue (429 `server.busy`), budgets, worker time limits, leases (`core/security.py`, `core/uploads.py`, `app/worker/`). `tests/test_hashing_pool.py`, `tests/test_body_limit.py`. |
| V15.2 | V15.2.3 | L2 | No test or development functions | met | Test routes only with `HERD_ENVIRONMENT=test` (`web/public.py`), tests and the e2e clock not in the image (`.dockerignore`). |
| V15.3 | V15.3.1 | L1 | Only necessary fields | met | `response_model` schemas per route (V8.2.3). |
| V15.3 | V15.3.2 | L2 | Do not follow redirects | met | Outgoing clients follow no redirects (`core/egress.py`). Only fetching a calendar subscription and CalDAV (discovery and requests of linked calendars) follow at most three themselves, each checked anew like the first (only https, no private address; `calendars/subscription_fetch.py`, `calendars/sync/caldav/client.py`, `caldav/discovery.py`); CalDAV credentials go only to targets within the confirmed origins (`caldav/hrefs.within`). `tests/test_egress.py::test_redirects_are_not_followed`, `tests/test_calendar_subscription_fetch.py::test_a_redirect_to_a_private_address_is_refused`, `tests/test_caldav_discovery.py::test_discovery_follows_at_most_three_redirects`, `tests/test_caldav_discovery.py::test_discovery_refuses_a_redirect_to_a_private_address`, `tests/test_caldav_provider.py::test_every_request_carries_exactly_basic_and_the_stored_secret_to_confirmed_origins`. |
| V15.3 | V15.3.3 | L2 | Mass assignment | met | Input schemas of their own per action, changes with `extra="forbid"` (`users/schemas.py` and others); services set fields one by one. |
| V15.3 | V15.3.4 | L2 | Real client address | met | As V4.1.3; rate limiting counts IPv6 per /64 (`core/ratelimit.limit_key`). `tests/test_login_limits.py`. |
| V15.3 | V15.3.5 | L2 | Strict types | met | Pydantic, `mypy --strict`, TypeScript strict; no loose comparisons. |
| V15.3 | V15.3.6 | L2 | Prototype pollution | met | No merging of foreign objects (no deep merge, `Object.assign` only with our own objects); input is read with zod/TypeScript types. |
| V15.3 | V15.3.7 | L2 | Parameter pollution | met | FastAPI separates sources (path, query, body, header, cookie) explicitly per parameter. |

### V16 Security Logging and Error Handling

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V16.1 | V16.1.1 | L2 | Log inventory | met | Section "Logs". |
| V16.2 | V16.2.1 | L2 | When, where, who, what | met | JSON lines with time, `service`, `logger`, `trace_id`, route, status, actor (`core/logging.py`, `core/request_log.py`). `tests/test_logging.py::test_request_line_is_json_with_required_fields`. |
| V16.2 | V16.2.2 | L2 | UTC | met | Timestamps in UTC with offset (`core/logging.py`). |
| V16.2 | V16.2.3 | L2 | Only documented targets | met | Only stdout (and optionally OTLP traces); section "Logs". |
| V16.2 | V16.2.4 | L2 | Common format | met | One JSON line per event (`HERD_LOG_FORMAT=json`, default). |
| V16.2 | V16.2.5 | L2 | Log sensitive data by class | met | Never header values, cookies, passwords, bodies, content, tokens (rules 9, 10). `tests/test_logging.py::test_secrets_never_reach_logs`, `tests/test_auth.py::test_password_is_never_logged`, `tests/test_auth_log.py`. |
| V16.3 | V16.3.1 | L2 | Sign-ins logged | met | `auth.sign_in` (way, outcome, address, person on success) and `auth.sign_out` (`auth/sign_in_log.py`). `tests/test_auth_log.py`. |
| V16.3 | V16.3.2 | L2 | Failed authorisations logged | met | Every request has a line `http.request` with status (401/403/404) and actor (`core/request_log.py`). `tests/test_auth.py::test_resolved_user_is_bound_to_log_lines`. |
| V16.3 | V16.3.3 | L2 | Security events and bypass attempts | met | CSRF (403), validation failures (422), rate limiting (429), sign-in attempts (`auth.sign_in`), OIDC outcomes (metric and line), admin inspections in the audit. |
| V16.3 | V16.3.4 | L2 | Unexpected errors | met | `UnhandledErrorMiddleware` logs every exception once (without data, `core/errors.py`); errors outwards as codes (e.g. `oidc.provider_unreachable`, `HerdOidcFailing`). `tests/test_logging.py::test_unhandled_error_is_logged_and_agrees_with_error_body`. |
| V16.4 | V16.4.1 | L2 | Log injection | met | JSON encoding of every line (line breaks and control characters escaped). |
| V16.4 | V16.4.2 | L2 | Logs protected | not applicable | The app writes only to stdout and can neither read nor change logs; protection and immutability lie with operations (B3). |
| V16.4 | V16.4.3 | L2 | Logs in a separate system | not applicable | As V16.4.2, lies with operations (B3). |
| V16.5 | V16.5.1 | L2 | Generic error message | met | Uniform error shape without a stack trace; 422 names only the API's fields, never values or keys sent (`core/validation_message.py`). `tests/test_errors.py::test_error_bodies_never_echo_input`, `test_unhandled_exception_is_500_with_generic_message`. |
| V16.5 | V16.5.2 | L2 | Continue safely on outages | met | Time limits and codes for providers (AI, MCP, OIDC); a failed provider ends a run with a code, not the app; the live hub drops on backlog. |
| V16.5 | V16.5.3 | L2 | Fail closed | met | Exception → rollback of the transaction and 500; checks before the effect (rights, policy, budget before every model call). |

### V17 WebRTC

| Chapter | Number | Level | Topic | Status | Evidence |
|---|---|---|---|---|---|
| V17.1 | V17.1.1 | L2 | TURN | not applicable | No WebRTC. |
| V17.2 | V17.2.1 | L2 | DTLS keys | not applicable | No WebRTC. |
| V17.2 | V17.2.2 | L2 | DTLS suites | not applicable | No WebRTC. |
| V17.2 | V17.2.3 | L2 | SRTP | not applicable | No WebRTC. |
| V17.2 | V17.2.4 | L2 | Malformed SRTP packets | not applicable | No WebRTC. |
| V17.3 | V17.3.1 | L2 | Signalling under load | not applicable | No WebRTC. |
| V17.3 | V17.3.2 | L2 | Malformed signalling | not applicable | No WebRTC. |
