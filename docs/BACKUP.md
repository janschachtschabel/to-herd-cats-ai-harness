# Backup and restore

**English** · [Deutsch](de/SICHERUNG.md)

Status: M9a (archive and backup from the command line, restore into an empty
installation with a rehearsal, schedule, retention, offsite with restic, alerts, retention
per table) and M9b (completed 19.11.2026): maintenance mode with restoring into a
**running** installation from the command line and from the administration (Administration →
Backup, owners only; [below](#in-the-administration)), attachments in S3
([below](#attachments-in-s3)), optional separate database roles, and, from the reviews, the
protective layers when restoring ([What an archive may run](#what-an-archive-may-run)).
What changes compared with 1.0.0: [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md) (German).

**In short for operations:**

1. The backup runs by itself: every night at 02:30 UTC (Compose service `backup`,
   the CronJob in the chart). Check: `python -m app.ops backup list` (below).
2. Keep `HERD_SECRET_KEY` and, with offsite, the restic password **separate** from the
   archives (password manager). Without the key, stored AI keys and client secrets,
   subscription addresses and the access of connected calendars stay unreadable after a
   restore.
3. For a copy off site, set `HERD_BACKUP_OFFSITE_REPOSITORY` and
   `HERD_BACKUP_OFFSITE_PASSWORD` (restic, encrypted), or connect a Google account in the
   administration ([Copies in Google Drive](#copies-in-google-drive)).
4. Watch the alerts `HerdBackupTooOld`, `HerdBackupFailing` and `HerdOffsiteBackupFailing`
   (Prometheus, chart).
5. Restore: most simply **while running** with
   `restore apply ARCHIVE --replace --confirm "<name of the organisation>"`
   ([below](#restoring-into-a-running-installation-maintenance-mode)): first a
   safety archive of the current state, maintenance mode in between. On a new
   machine into an **empty** database (procedure for [Compose](#procedure-in-compose) and
   [Kubernetes](#procedure-in-kubernetes)). Rehearse once a year.
6. Without the command line: **Administration → Backup** (only the role `owner`) shows the
   backups, backs up at the press of a button, downloads and uploads archives, checks them
   and restores one ([below](#in-the-administration)).

![Backup: back up, check, keep a good archive and copy it offsite, load demo data only afterwards; when restoring, first a safety archive, then maintenance, afterwards back in service or rolled back](architecture/backup.svg)

![Administration → Backup after loading the demo data: the backup made before it and the demo people](images/tour/en/05-demo-loaded.webp)

## What is backed up

An archive holds the **whole data** of the installation: the database as
`pg_dump -Fc` (schema and data, with triggers, indexes and generated columns) and
every file an attachment row points to. Both come from **one** database snapshot: the
backup opens a `REPEATABLE READ` transaction, exports its snapshot, runs
`pg_dump --snapshot` on it and reads the row counts and the storage keys of the
attachments in the same snapshot. Exactly these files go into the archive; what is
uploaded during the backup is not part of it, what is deleted is (the file stays for 48
hours, see [`WIKI.md`](WIKI.md#versions-trash-tags-attachments-search)). A backup that
takes longer than 48 hours is not provided for.

The calendar's tables (M10) are included like all others: calendars, events with
exceptions, attendees and reminders, feeds (only the hash of their token),
subscriptions (the address only as `enc:`), connected accounts, links, sync marks and
kept conflicts, proposals by agents. Their periods are listed below under
"Retention per table". What a connected calendar holds at Google or on a CalDAV
server lies there and not in the archive; after a restore the next sync brings both
sides together again (see "Without the key" for the case without `HERD_SECRET_KEY`).

From Drive and mail (M11) these are included: the connections to Google Drive
(`drive_account`, the Google id only as an HMAC, the tokens as `enc:` in the access)
and their links (`drive_link`: file id, title and type at the time of attaching, never
the content of a file; a file taken over as a page is a page like any other), the
mailboxes (`mailbox`: server, user name, address, state, the intake's position; the
password or the Gmail tokens as `enc:` in the access), drafts (`mail_draft`, with
recipients and text), the send attempts of the daily limit (`mail_send_attempt`) and
the references of mails taken over (`mail_ref`; the mail's text is in the ticket or
the message that took it over). The system never stores a mail itself: it lies on the
mail server or at Gmail, files lie at Google, and neither is in the archive. After a
restore the intake fetches, from its backed-up position, what has arrived since; it
recognises a mail already taken over by its reference and does not take it over twice.
A draft that was being sent at the time of the backup shows afterwards as "Outcome
unknown" and is only sent again by hand.

The semantic index (M5, [AI.md](AI.md#the-semantic-index)) is included as data: its
generations (`embedding_index`), the chunks with their vectors (`search_chunk`) and the
waiting jobs (`index_job`). The model itself lies in its own directory
(`HERD_MODEL_DIR`, else `HERD_DATA_DIR/embedding-model`) and is not in the archive; where
it is missing, install it again.
The extension `vector` (in schema `herd_vector`) is not in the archive either: the
target database must have it before a restore (`restore.vector_missing`, below), and
`python -m app.stack db-owner` makes it; a replace keeps it, as the swap only replaces
the schema `public`.

## Archive format 1

An uncompressed tar file `herd-<UTC YYYYMMDDThhmmssZ>-<version>.tar` (mode 0600; a
newly created directory 0700), members in this order:

| Member | Content |
|---|---|
| `herd/FORMAT` | `1` |
| `herd/db.dump` | `pg_dump -Fc` (compressed in itself) |
| `herd/files/<storage key>` | one per stored file, e.g. `attachments/<org_id>/<sha256>` |
| `herd/manifest.json` | the manifest (last) |

Beside it lies `<name>.manifest.json`: the same manifest plus `archive_sha256`, the
checksum of the whole tar file. The manifest holds figures only, never content:
format, app version, Alembic revision, creation time (UTC), major version of the server,
version of `pg_dump`, storage kind (`local` or `s3`), rows per table, files (count,
bytes), SHA-256 and size per member, the **key id** of `HERD_SECRET_KEY`, the number of
`enc:` values per secret column (every text column `*_ref`) and the names of the `env:`
references.

Uncompressed, because the dump is already compressed and attachments mostly are too, and
because a deduplicating offsite tool (restic) saves space across archives that way.

## Secrets and keys

The archive holds the stored secrets **unchanged**: `enc:` values (encrypted with
`HERD_SECRET_KEY`) and `env:` references (names only). The key itself is nowhere in
the archive; the manifest names only its id (the first 16 hex characters of
HKDF-SHA256 with `info="herd-key-id"`). Whoever wants to restore an archive needs the
same `HERD_SECRET_KEY` (or it as `HERD_SECRET_KEY_PREVIOUS`):
**Keep the key separate from the archive.**

The archives themselves are **not encrypted** and hold all content, direct messages
included. Protect the backup volume like the database (access for operations only,
encrypted disk).

## Command line

In the image (or in the development checkout under `backend/` with `uv run`), with the
same `HERD_*` settings as the app (database, `HERD_DATA_DIR`, `HERD_SECRET_KEY`;
with attachments in S3 also `HERD_STORAGE` and `HERD_S3_*`, see
[Attachments in S3](#attachments-in-s3)):

```bash
python -m app.ops backup create [--dir DIR]   # writes an archive, prints its path
python -m app.ops backup verify ARCHIVE       # "ok" or one problem code per line
python -m app.ops backup list [--limit N]     # the backups from backup_run, newest first
```

| Setting | Default | Meaning |
|---|---|---|
| `HERD_BACKUP_DIR` | `/backups` | target directory of the archives (a volume of its own) |

Further commands for the schedule (below): `python -m app.ops backup run` (one backup
with retention and offsite; by hand with trigger `cli`, the CronJob in the chart calls
`backup run --scheduled` and records `schedule`) and `python -m app.ops backup
schedule` (runs permanently and calls `run` at each scheduled time, trigger `schedule`,
the Compose service `backup`).

Exit status 0 on success, 1 on an error, 2 on a wrong invocation. The command line acts
as `system`: a successful backup is recorded in the audit log as `backup.created`
(archive name, bytes, `via` = trigger).

Before anything else a run checks the database and whether a backup is already running;
if so, it ends without a row in `backup_run`, with exit status 1 and a code (never with a
traceback):

| Code | Meaning |
|---|---|
| `backup.database_unavailable` | the database cannot be reached |
| `backup.no_schema` | the database is not migrated |
| `backup.no_organization` | the database has no organisation yet |
| `backup.schema_behind` | the database is at an older revision than the code: migrate first |
| `backup.schema_ahead` | the database is at a revision the code does not know (a newer version migrated): back up with the image of that version |
| `backup.already_running` | another backup (or a restore) is running right now (it holds the advisory lock `herd.backup` on a connection of its own while it runs) |

The lock belongs to the connection's session, not to a transaction: during the backup
the connection is in the state `idle`, never `idle in transaction`. An
`idle_in_transaction_session_timeout` of the server or the role (common with managed
PostgreSQL services) therefore does not end it. If the connection is lost anyway (server
restarted, network), the lock goes with it; the backup runs to its end, logs
`backup.lock_release_failed` (code `backup.lock_lost`) and keeps its result: cleanup and
offsite run as after any successful backup.

Rows still `running` while nobody holds the lock belong to backups whose process died
(ended, for instance, by the CronJob's time limit, 6 hours): the next backup and the
worker's due loop (once a minute) set them to `interrupted` with code
`backup.interrupted` (end time = the moment of marking); that counts as a failed backup
(`HerdBackupFailing`). A restore sets the rows that were still running in the archive
(among them the backup that wrote the archive) to `interrupted` with
`backup.in_restored_archive`; those do not count as failures. These are only rows that
began at the latest in the second of the archive (`created_at` in the manifest); a later
`running` row stays as it is. The refusals above (`backup.already_running`,
`backup.schema_*`, `backup.database_unavailable`) write no row: only `HerdBackupTooOld`
reports them, once the last successful backup is too old (and the job's exit status 1).

The hidden files of a backup that died (`.herd-*.part`: archive, companion file and
dump, up to a whole archive in size) are removed by the next backup while it holds the
lock (log `backup.leftovers_removed` with the count); it leaves other files in the
directory alone.

A run first writes a `backup_run` row (`running`), then the dump into a hidden work file
beside the archive (`.<archive>.db.dump.part`, mode 0600, on the backup volume, never in
`/tmp`) and the dump and files into a hidden `.part` file that is renamed only at the
end; the work file is gone afterwards. On the volume a backup therefore briefly needs
room for the dump twice plus the attachments. Then it reads the archive back completely
and checks it. Only then is the run `ok`. If something fails, everything written is
removed and the run is `failed` with a code:

| Code | Meaning |
|---|---|
| `backup.tool_missing` | `pg_dump` is missing from the `PATH` |
| `backup.tools_too_old` | `pg_dump` is older than the server (major version) |
| `backup.dump_failed` | `pg_dump` ended with an error (connection, rights) |
| `backup.file_missing` | a file of the snapshot is missing from the storage |
| `backup.io` | writing failed (space, rights, name already taken) |
| `backup.verify_failed` | the archive read back does not match |
| `backup.failed` | something else |

`pg_dump` gets the database password only through `PGPASSWORD` in an environment built
for it (never as an argument or in a URL); its output is not logged.

`verify` reports: `archive.checksum` (the checksum of the companion file does not match),
`archive.format_unknown` (also: a manifest over 64 MiB, which is not read at all),
`archive.member_missing`, `archive.member_checksum` (a member differs from the
manifest, is not listed in it or is "sparse"), `archive.truncated` (also: a member
whose stated size does not fit into the file). Without a companion file (an archive
copied on its own) it checks the members against the inner manifest.

**Tools:** The image comes with `postgresql-client-17`; servers from PostgreSQL 16 on
are supported. `pg_dump` must have at least the server's major version.

## In the administration

![Administration → Backup: the schedule, the backups, the archives with download and check, and the demo data](images/tour/en/47-backup.webp)

Only people with the right `backup.manage` (the role `owner`) see **Administration →
Backup**; to everyone else every route under `/api/backups` answers like an unknown
archive (404 `backup.not_found`), and the menu item is missing.

- **Backups**: the runs from `backup_run`, newest first, page by page (trigger,
  state with error code, size, archive, offsite). The list follows the event
  `backup.changed` live (only the run's id; to every active owner, directly through
  `NOTIFY`, because the command line and the CronJob run without a worker).
- **"Back up now"** creates a run with `trigger=admin` in the state `running`
  ("waiting for the background service", audit `backup.requested`). The worker looks every 3 seconds,
  takes up the oldest request and backs up like `backup run` (lock `herd.backup`: one
  backup at a time; if another is running, the request waits; in maintenance mode too).
  A request that found nobody for 10 minutes counts like an interrupted run
  (`backup.interrupted`); a request that the schema check refuses beforehand ends
  `failed` with that check's code. An archive that is restored does not bring its open
  requests back: they become `backup.in_restored_archive`.
- **Archives**: the files `herd-*.tar` and `upload-*.tar` in the backup directory
  (page by page; links and other files stay invisible).
  **Download** streams the archive (`Cache-Control: private, no-store`, audit
  `backup.downloaded`). **Upload** takes an archive as raw data up to
  `HERD_BACKUP_UPLOAD_MAX_BYTES` (default 2 GiB; beyond that 413
  `backup.upload_too_large`), writes it as a part file (0600) into the backup directory,
  checks it like `backup verify` and refuses it on any problem (422
  `backup.archive_invalid` with the codes; the file is removed). A good one is then named
  `upload-<UTC time>-<8 characters>.tar` with a companion file of its own (audit
  `backup.uploaded`). Retention only cleans up `herd-*.tar`: uploaded archives stay until
  someone deletes them in the directory. An uploaded archive runs as a script when it is
  restored ([What an archive may run](#what-an-archive-may-run)): upload only
  archives of your own installations. A configured virus scanner
  (`HERD_CLAMAV_ADDRESS`) does not check uploaded archives: only owners upload them, they
  are a database dump with the files that the app never delivers to others, and scanning
  an archive of up to 2 GiB would need the scanner's limits far beyond those of the
  imports ([`SECURITY.md`](SECURITY.md), J11). Part files older than a day (interrupted
  uploads) are removed by the next upload. A proxy in front must let such large requests
  through (ingress-nginx: `proxy-body-size`).
- **"Check"** reads the archive completely (like `verify`) and puts archive and
  installation side by side: version, database revision, PostgreSQL and
  `pg_dump`/`pg_restore`, storage, tables, rows, files and their size, and also whether
  the key matches (`match`, `mismatch`, `missing`, `not_needed`), what prevents the
  restore and the notes (the same codes as `restore check`, audit `backup.checked`). A
  tampered archive shows `archive.checksum`.
- **"Restore …"** is offered only when the check reports nothing. It is confirmed by
  typing the name of the organisation (the dialog names it; 422
  `backup.confirm_mismatch` otherwise). If the app connects as a **superuser**, the
  administration refuses the restore (409 `restore.superuser_refused`, [What an archive
  may run](#what-an-archive-may-run)); the shipped stacks never do that. Then the
  same runs as `restore apply ARCHIVE --replace` (`via=admin`, audit
  `backup.restore_requested`): first the safety archive, then maintenance mode. Every
  page that makes a request after that shows the **maintenance page** and asks
  `GET /api/maintenance` every 3 seconds; once maintenance is over, it reloads and lands
  at the login (all sessions are invalid). The restore runs in the API process that
  accepted the request, and at most once (no stored request that could come back from
  an archive); one at a time (409 `backup.restore_running`, or
  `restore.already_running` when the command line or a migration holds the lock), not
  during a backup (409 `backup.already_running`). Two requests at once ("Back up now" or
  "Restore", say from two tabs) start only one; the other gets 409 `backup.busy` (or one
  of the codes above). If it fails before maintenance mode (the safety archive, for
  instance), everything stays as it was; the page names the reason (audit
  `backup.restore_failed` with `via=admin`).
- **Single spaces**: a pointer to the
  [export per space](#supplement-export-per-space).

For this, the API and the worker need the backup directory (`HERD_BACKUP_DIR`, `/backups`)
with write access: in Compose, `app` (or `api-a`, `api-b` and `worker`) mount the
volume `backups`, in the Docker server stack `app`. In the chart, API and worker pods mount
the PVC `<release>-backups` only when it can be shared: with
`backup.persistence.accessModes: [ReadWriteMany]` or a claim of your own
(`backup.persistence.existingClaim`, then ReadWriteMany or reachable in some other way
for every API and worker pod). The PVC the chart has created with ReadWriteOnce since
1.0 stays with the CronJob alone (the access modes of a PVC cannot be changed): the page
then shows the backups but no archives, and "Back up now" ends with `backup.io`. To
switch: create a ReadWriteMany PVC, copy the archives over with a helper pod and name it
as `backup.persistence.existingClaim`. The upload limit is `backup.uploadMaxBytes` (API
pods only).

## Demo data

Under **Administration → Backup** the owner (right `backup.manage`) loads the demo data
into the installation, to try the app out with content. Whoever lacks the right learns
nothing of it: every route under `/api/admin/demo` answers like an unknown archive (404
`backup.not_found`), admins included.

**Where to find it:** also as the card "Demo data" of "First steps". The setup wizard leads
there by itself; whoever made the first owner through environment variables signs in and
finds "First steps" at the top of **Spaces** as long as the installation is empty, and
always under **Administration**.

**In which language:** the dialog asks for it, German or English, preset to the language of the
owner's profile (`language` `de` or `en` in the request; without it the profile's). It
applies to everything the demo writes and cannot be changed afterwards. In English the
spaces are called "Team North" and "Customer Service".

**What is made:** a small company with six people with addresses under `demo.example`
(Anna, Ben, Clara, David, Eva and Farid; the owner types their password in the dialog, the
app's password rules apply) and two teams:

- **"Team Nord"** runs projects for customers. Its space holds a handbook with sub-pages
  (leave, meetings, expenses, information security and more), the pages of a project,
  minutes and decisions, three channels, a page discussion, an epic with tickets in every
  status, sprints, a whiteboard with ideas and a calendar with a weekly series, answers and a reminder. Two files
  hang on the page "Leave" (a table and a text file, which the worker converts to
  Markdown), one on a project page.
- **"Kundenservice"** answers customers. Only David, Eva and Anna see its space, so that
  the difference between roles shows: sign in as Clara and it is not there. It holds its own
  pages, a channel, tickets and a duty calendar.

Everyone has a profile with position and introduction. In the pages, tickets and messages
people mention one another and name tickets, so that activity, search and links have
something to show. If an AI model is assigned to everyone (the default assignment), three
agents are added, **without a run**: Hilda (answers from the handbook) and Otto (writes
minutes) in "Team Nord", Selma (sorts requests) in "Kundenservice". Each has instructions of
its own and two or three skills from the shipped library that suit its work, adopted
organisation-wide in the language of the demo data; if a skill of that name exists already,
it is taken as it is, never overwritten. Without a model the result shows "Agents skipped".
**What is not made:** no agent runs, no MCP token, no
connection to the outside (OIDC, TOTP, Drive, mail, CalDAV), no switch is turned.

**Try the search with it** (demo data in English; in German the words are in
[SICHERUNG.md](de/SICHERUNG.md#demo-daten)): `out-of-office` finds the text file, in any
installation. "I want time off: what do I sort out with my colleagues first?" finds the page "Leave" and that
file, although neither says it in these words: this needs the
[embedding model](AI.md#the-semantic-index). Without it the same question finds nothing.

**When loading is allowed:**

- On a **fresh** installation the password is enough. Fresh means: no ticket, no
  message by a person, no team or open space but "Allgemein", no page or whiteboard
  outside personal spaces, **no person but the first owner and no agent**. AI connections, groups,
  sign-in providers, skills, mailboxes or calendar events do not count. Without a backup
  directory a fresh installation is loaded **without a backup**: then there is no
  automatic way back, only locking the demo people.
- On an installation already in use, only with the typed word `demo.example`
  (else 422 `demo.confirm_required`) **and** a backup right before; without a backup
  directory (`HERD_BACKUP_DIR`) 409 `demo.backup_required`.
- Never when the demo is there already (a demo person exists or a load has finished:
  409 `demo.exists`), while a load is running (409 `demo.running`; also on a double
  click and across several API nodes: one row per organisation decides) and never in
  maintenance (503).

"Backup directory present" means: `HERD_BACKUP_DIR` (set empty counts as `/backups`)
exists in the API process and is writable. In the chart with the ReadWriteOnce PVC it
has created since 1.0, the API pods do not mount the directory: there only a fresh
installation loads, without a backup; one with content answers 409
`demo.backup_required`. **Administration → System** shows "present" or "not present"
for the backup directory.

If a backup directory is present, the worker backs up before every load, also on a fresh
installation; the page remembers the archive. If no worker takes up the backup within
60 seconds (nobody holds the lock `herd.backup`, the request is still standing), the load
ends with `demo.worker_missing`; if the request waits behind another backup, the load
waits with it. If a backup is running right now, the load answers 409
`backup.already_running` (try again later). If the backup fails, nothing is loaded
(`demo.backup_failed`).

**Limit: backups that take longer than 15 minutes.** The load waits at most 15 minutes
for the backup before it. If a backup takes longer (large database, many attachments,
slow storage), the load ends with `demo.backup_failed`, although the backup succeeds
afterwards and is in the list; a second attempt backs up again and ends the same way. On
such an installation the demo data cannot be loaded from the administration. What works
then: load the demo in a trial installation of its own (for instance the rehearsal from
[Restore](#restore-into-an-empty-installation), restored from an archive of
this installation) or on a fresh installation without a backup directory. A load that
shows `running` for longer than 60 minutes counts as interrupted (`interrupted`); the
task then writes nothing more into its row, even if it is still working.

**The procedure:** The load runs in the API process that accepted the request, through
the public API of the same app (the same rights, checks, audits and events as in the
browser), at most one per process. It acts with a session of the owner's own (device
"Demo-Daten"), which is ended at the end. The demo people's password lives only in the
memory of this task and as a hash on the six accounts, never in a row, a log, an audit
or an answer. The page shows the step (People, Pages, Messages, Tickets, Sprints,
Whiteboard, Calendar, Agents). States:

| State | Meaning |
|---|---|
| `running` | loading right now |
| `done` | finished; the demo people sign in with the password |
| `failed` | stopped with code and step: `demo.worker_missing` (no worker took up the backup before it within 60 s, or it did not write the entries of the page discussion or task within 60 s: is it running?), `demo.backup_failed`, `demo.step_failed`, `demo.exists` |
| `interrupted` (`demo.interrupted`) | the process ended in the middle of the load (restart; visible 60 minutes after the start), or since then an archive was restored that was made during the load |
| `restored` | the backup from before was restored (its row still stands at the step "Backup"): nothing of the demo data is left; the page says "State before the demo data restored" |

What was made up to the stop stays. After `failed`, `interrupted` or `restored` loading
is allowed again as long as no demo person exists.

**The ways back:** There is no targeted deletion of the demo data.

- **"Restore the state before the demo data …"**: the archive of the backup before,
  through "Restore …" ([above](#in-the-administration)); everything that happened since is
  lost. Retention leaves this archive standing, even when further backups follow on the
  same day; if you delete it by hand, the page no longer offers the way.
- **"Lock demo people"** deactivates the active demo people (their sessions end; audit
  `demo.people_locked` with the count); reversible in the people administration. Their
  content stays.

Audits: `demo.load_requested` (the owner, whether fresh, the backup's id),
`demo.loaded` or `demo.load_failed` (step and code), both as the system.

**The switch:** `HERD_DEMO_ENABLED` (default `true`, API only). `false` takes the
option away entirely: the section is missing, the routes answer 404
`backup.not_found`. In both Compose files and in the chart (`demo.enabled`); the
Docker server stack does not pass it through, the default applies there. All settings of
backup and demo data are listed with default and effect in
[CONFIGURATION.md](CONFIGURATION.md#backup) and
[CONFIGURATION.md](CONFIGURATION.md#demo-data).

## Schedule, retention, offsite

A run (`backup run`): write the archive → read it back and check it → only then `ok` →
retention in the volume → offsite with restic. A failed backup deletes nothing.
Exit status 0 only when the backup and (if switched on) offsite succeeded; the row
in `backup_run` says which part failed (`state`, `offsite_state` `off|ok|failed`).

| Setting | Default | Meaning |
|---|---|---|
| `HERD_BACKUP_SCHEDULE` | `30 2 * * *` | times of `backup schedule` (cron, five fields, UTC); in the chart the CronJob has `backup.schedule`, and the API pods get the same value |
| `HERD_BACKUP_KEEP_DAILY` | `7` | this many days: the newest archive per day |
| `HERD_BACKUP_KEEP_WEEKLY` | `4` | then this many ISO weeks: the newest per week |
| `HERD_BACKUP_KEEP_MONTHLY` | `6` | then this many months: the newest per month |
| `HERD_BACKUP_OFFSITE_REPOSITORY` | empty (off) | restic repository, e.g. `s3:https://s3.example/bucket/herd`, `b2:bucket:herd`, `sftp:backup@host:/srv/herd` |
| `HERD_BACKUP_OFFSITE_PASSWORD` | – | password of the restic repository (secret; required with a repository) |
| `HERD_BACKUP_ALERT_AFTER_HOURS` | `26` | from this age of the last successful backup on, `HerdBackupTooOld` fires (the worker reports the value as a metric) |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | `2147483648` (2 GiB) | largest archive an owner uploads in the administration (API; in the chart `backup.uploadMaxBytes`) |

**What the administration shows of this:** **Administration → Backup** shows the schedule
and the retention as the API process reads them; that is why in Compose, in the
Docker server stack and in the chart `app` or the API pods also get `HERD_BACKUP_SCHEDULE` and
the three `HERD_BACKUP_KEEP_*` (with the same values as the backup service). Whether a
copy goes off site is read only by the backup service (`backup` in Compose, the CronJob
in the chart): the page says that operations set this there, and never claims "no copy
off site". **Administration → System** names, for each setting, who reads it, and shows
values only for what the API reads.

**Retention** (grandfather-father-son, UTC): the newest successful archive always
stays; in addition the newest per day for the last 7 days with an archive, before that
the newest per ISO week for 4 further weeks, before that the newest per month for 6
further months (with the default values 17 archives). Retention leaves alone archives
without a readable companion file (put there by hand), and so too the archive of the
backup before the demo data was loaded: it stays beside the 17 as long as the
administration names it as the way back (whole-app review G3-1; restic counts it
offsite like any other).

**Offsite** (switched on with `HERD_BACKUP_OFFSITE_REPOSITORY`): after every successful
backup `restic backup` of the archive and the companion file (host and tag `herd`), then
`restic forget --group-by host,tags --prune --keep-last=1
--keep-daily/--keep-weekly/--keep-monthly` with the same numbers across all snapshots of
the repository, and on the first of every month `restic check --read-data-subset=5%`.
restic counts the periods overlapping (the 4 weeks include the 7 days, the 6 months the
weeks): offsite therefore reaches **less far back** than the volume, with the default
values 15 snapshots back to about 5 months instead of 17 back to about 6½ months. If you
need offsite to reach further, set the numbers higher (they apply to both). A repository
not yet created is created by the first run (`restic init`). Every later run begins with
`restic unlock`: a restic that was killed (a redeploy, no memory left) leaves a lock that
would refuse the thinning out from then on. Only stale locks go, never those of a restic
still running; a lock from another container counts as stale after 30 minutes, so a run
within that time can still fail once (`HerdOffsiteBackupFailing`; the next one heals it).
If `unlock` itself fails, the log says `backup.offsite_unlock_failed` and the copy goes
ahead. restic encrypts on the
client with the repository password: **without this password the offsite copy is
worthless**; like `HERD_SECRET_KEY` it must be kept separately.

restic gets an environment built for it: `PATH`, `HOME`, repository and password from
the settings and, from the environment of the backup process, **only** the storage's
variables (`AWS_*`, `B2_*`, `AZURE_*`, `GOOGLE_*`, `OS_*`, `ST_*` and `RESTIC_*` except
repository and password, e.g. `RESTIC_COMPRESSION`). The database password, the secret key
and AI keys never reach restic; the password is never in an argument list. restic's
output is not logged, only the step and the exit status (`backup.offsite_failed`).

## Copies in Google Drive

In addition to the archives in the volume (and to restic, if operations set it up), the app
can copy every new backup into a Google account by itself. The owner sets this up under
**Administration → Backup**, "Copies in Google Drive"; no setting of the installation is
needed, and in the root `docker-compose.yml` and the Compose reference nothing has to be
prepared. With the Helm chart two things have to hold: the worker reaches the backup
directory (a claim that can be shared, as for [Backup in the
administration](#in-the-administration)), and, with `networkPolicy.enabled`, Google is
reachable through `networkPolicy.aiEgress`. Without a connected account nothing changes and
nothing is sent.

**What Google sees.** Files the app encrypted before sending them (AES-256-GCM), in a folder
"To Herd Cats Backups": their names (with the time and the app's version) and their sizes,
never their content. Only the **recovery key** opens them. The app asks Google for
`drive.file` alone: it sees and changes only files it made itself, nothing else in the Drive.

### Setting it up

It takes about 15 minutes, once.

1. At Google, follow [Setting up Google](GOOGLE.md) up to step 3: a project, the **Google
   Drive API** enabled, the consent screen, a client of the type **Web application**. As
   the scope add `https://www.googleapis.com/auth/drive.file`. Google does not count it as
   sensitive, so no security assessment is needed. Set the audience to **Internal**, or
   **External** and **In production**: in testing Google ends the access after seven days,
   and the copies stop. A client for the backups alone is best: see
   [The client](GOOGLE.md#3-the-client).
2. In the app: **"Enter the Google app …"** with the client ID and the client secret. Then
   **"Copy redirect address"** and add it at Google to the client's **Authorised redirect
   URIs**.
3. **"Connect Google"** and give consent at Google. The newest backup is copied right away.
4. **"View key …"**: keep the recovery key outside this installation (password manager,
   on paper), never in the same Google Drive, and press **"I have kept it"**. Until then
   the page keeps reminding you.

**Keep together, away from the server:** the recovery key, the client ID and client
secret of the Google app, and `HERD_SECRET_KEY` ([Secrets and keys](#secrets-and-keys)).
Google shows a copy only to the app that made it, so a new installation finds the copies
only with the same client ID.

### What then happens by itself

- The worker looks for a new backup every 5 minutes and copies the newest good one. If
  several were made meanwhile, only the newest goes. **"Copy now"** does not wait.
- After every copy the oldest ones go: the newest 14 stay ("Copies kept", 1 to 90).
  Cleared are only copies this installation made with its present recovery key; those of
  another installation, those from before a restore into another one, and those under an
  earlier recovery key stay until you delete them in Google Drive. Google
  deletes cleared copies for good, not into the trash.
- A broken line goes on where it broke. A restart of the worker begins the copy anew.
- If a copy fails, the app tries again after 5 minutes, then less and less often, at most
  every 6 hours. After the fifth failure in a row, or when Google refuses the access, every
  owner is told in the activity, and the page names the reason. A full Drive is said, and
  nothing is deleted to make room.
- Maintenance mode pauses copying.

**"Disconnect …"** ends the access and leaves the copies and the recovery key as they are.
Google revokes the access of this account for the whole client: if calendars, Drive or Gmail
use the same client with the same account, they have to be connected again too.

**After a restore into the running installation** copying goes on when the archive holds the
connection. An archive from before Google was connected does not: the owners are told in the
activity, and the app and the connection have to be set up again. The **recovery key** goes
from the app with it. The new setup gets a new one; the copies made before open only with the
old one and stay in Google Drive until you delete them there. So look at the key **before**
such a restore ("View key …") and keep it. If it has happened already, the backup the app
made before the restore helps: restore that one, and connection and key are back.

**If connecting fails** although you consented at Google, the client secret is usually wrong:
**"Change client secret …"** enters it anew; client ID and redirect address stay.

### Fetching a copy back

- **In this installation:** "Fetch copies back" → **"Show copies"** → **"Fetch back"**. The
  copy is decrypted, checked and then stands among the archives above, as uploaded and with
  the time it was fetched; there you check and restore it like any other. Fetching itself
  restores nothing.
- **In a new installation, after losing the server:** [step by step
  below](#server-lost-copies-in-google-drive).
- **Without the Google app:** [with the command line](#decrypting-a-copy-by-hand).

**If the recovery key can no longer be read here** (the page says so; `HERD_SECRET_KEY` is
another one than before), put the old `HERD_SECRET_KEY` back or press **"Make a new key
…"**. New copies then use the new key; the old ones still need the old one.

### Server lost, copies in Google Drive

You need what you kept away from the server: the old `HERD_SECRET_KEY`, the recovery key, and
the client ID and client secret of the Google app. The commands are for the root
`docker-compose.yml`, in the project's folder.

1. **Deploy the app on the new server** as the first time
   ([Installation with Docker](DOCKER-SERVER.md)), best under the same domain. Do not set up
   anything in the browser yet.
2. **Put the old `HERD_SECRET_KEY` back.** The command asks for it; the input stays
   invisible:

   ```bash
   docker compose stop app backup
   docker compose run --rm --no-deps init set-secret-key
   docker compose up -d
   ```

   Restoring in the administration needs this key: with another one it stops with
   `restore.secret_key_mismatch`. If the old key is lost, take the way
   [by hand](#decrypting-a-copy-by-hand) and restore with `--without-secrets`
   ([Without the key](#without-the-key)).
3. **Open the app and go through the setup wizard.** Name and password are only for the way
   there: the restore replaces them with those from the backup.
4. **Administration → Backup, "Copies in Google Drive":** "Enter the Google app …" with **the
   same client ID and client secret** as before. Another client does not see the copies.
5. **"Copy redirect address"** and add it at Google to the client's Authorised redirect URIs.
   Leave the old address there: it is needed again in step 8.
6. **"Connect Google"** with the same Google account. Then "Fetch copies back" → **"Show
   copies"** → **"Fetch back …"** at the newest one, and enter the old recovery key.
7. **Restore the copy** once it stands among the archives above (as uploaded, with the time it
   was fetched): "Restore …" ([In the administration](#in-the-administration)). Afterwards
   everybody signs in with the password from the backup.
8. **"Connect again"** at "Copies in Google Drive". The page asks for it so that two
   installations never clear each other's copies. The app is now the one from the backup, with
   its old redirect address. If Google refuses it (`redirect_uri_mismatch`), the domain is
   another one than before: copy the address shown now and add it at Google. You can remove the
   address of step 5 at Google. If the page shows no app at all, the backup is from before
   Google was connected (the very first copy): enter the app and connect as in steps 4 to 6.

### Decrypting a copy by hand

Without the Google app, or if you do not want to connect anything: download the file
(`….tar.enc`) in the browser from Google Drive and decrypt it on the command line. The
recovery key is asked for and never on the command line; no database is needed.

In the project's folder, with the file in a new folder `copies` beside it (the app's user,
10001, writes the result there):

```bash
sudo chown 10001:10001 copies
docker compose run --rm --no-deps -v "$PWD/copies:/copies" \
  --entrypoint "python -m app.ops" app \
  backup decrypt /copies/herd-….tar.enc --out /copies/herd-….tar
sudo chown "$USER" copies/*.tar
```

The last line makes the archive yours, so that you can upload it: it is readable by its owner
only, as it is no longer encrypted. Then upload it under Administration → Backup and restore it
there, or restore it on the command line ([Restore](DOCKER-SERVER.md#restore)).

## Retention per table

Every table has a rule in the catalogue `backend/app/core/retention.py`; a test
(`tests/test_retention.py::test_every_table_has_a_retention_rule`) fails as soon as a
new table has none. Three kinds:

- **Stays** (`Keep`, with a reason): the organisation's content (pages, messages,
  tickets, skills, attachments), settings (connections, agents, automations, providers,
  connectors, servers) and everything that goes with its parent (versions, mentions,
  reactions, memberships). Notifications stay too: "read" and "done" are states, one is
  deleted only with its message, its conversation, its proposal or its account (so the
  table grows with use); only calendar reminders go after a period (next point). People
  are deactivated, not deleted; only a rejected, never active self-registered account is
  deleted ([`SIGN-IN.md`](SIGN-IN.md)). Records stay as well: `audit_log`, `usage_record`, `run`/`run_event`
  (with questions, approvals, cancellations), `dm_inspection`, `backup_run` (one row per
  backup), `demo_load` (one row per organisation: whether the demo data was loaded). Deleting them is a decision of the operator (retention duties,
  data protection), not of the code; if you want to trim, delete with SQL in a
  maintenance window and back up first.
- **Due loop** (`Upkeep`, with a period): `automation_event` (7 days after its term),
  `automation_firing` and `mcp_call` (90 days), notifications `event_reminder` (30 days
  after the start of their occurrence; checked at most hourly), events deleted from the
  calendars (M10) (`calendar_event`, tombstones 30 days after deletion; one whose
  deletion a connected calendar has not yet sent stays until then), revoked feeds
  (`calendar_feed`, 30 days), sync conflicts (`calendar_sync_conflict`, 30 days),
  deletions of copies not yet sent (`calendar_remote_deletion`, 30 days) and event
  proposals by agents (`calendar_event_proposal`, 30 days after their expiry; open ones
  expire after 14 days), from mail (M11) sent and discarded drafts (`mail_draft`, 30 days
  after) and send attempts (`mail_send_attempt`, two days), `storage_tombstone` (48 h,
  then the file if it is unused; for this the worker mounts the attachments, in
  `compose.nodes.yml` the volume `app-data`, in the chart the attachments PVC, with
  ReadWriteOnce beside an API pod; on ReadWriteOncePod such files stay behind; with S3 it
  uses the store), and the expired rows: `user_session` (1 h after its end),
  `oauth_flow` and `oidc_flow` (at expiry), `collab_grant` (1 h after expiry),
  `rate_limit_hit` (10 min, the longest window of a limit), `ai_rate_window` (1 h).
  All other calendar tables stay (`Keep`) and go with their calendar, event or account.
  An archived calendar (also an ended subscription) keeps only its row: archiving
  already deletes its events with everything that hangs on them (review M10c-C-2); an
  event written into it at the same instant goes with the worker's next cleanup round
  (re-check RC-M10c-C-1). A backup from before still holds them.
- **Cleans up itself** (`Cleans`): the outbox (`event_outbox` 7 days after delivery,
  with `event_delivery`; failed events stay for the operator, `herd_outbox_failed`) and
  `event_lane` (as soon as the handler had the event).

## Monitoring

Every worker reads the backup runs from `backup_run` every 10 s (a short-lived job cannot
be scraped) and reports:

| Metric | Meaning |
|---|---|
| `herd_backup_last_success_timestamp_seconds` | end of the last successful backup (0: none yet) |
| `herd_backup_last_failure_timestamp_seconds` | end of the last failed one (`failed`, or `interrupted` with `backup.interrupted`) |
| `herd_backup_last_bytes` | size of the last successful archive |
| `herd_backup_offsite_last_success_timestamp_seconds` | last successful backup that reached the restic repository |
| `herd_backup_offsite_last_failure_timestamp_seconds` | last successful backup whose offsite step failed |
| `herd_backup_drive_last_success_timestamp_seconds` | the last copy that reached Google Drive (0: none yet) |
| `herd_backup_drive_failing` | connections whose copies no longer get through (five failures in a row, or no access) |
| `herd_backup_alert_after_seconds` | `HERD_BACKUP_ALERT_AFTER_HOURS` in seconds |

Alerts (the chart's `files/prometheus-rules.yaml`, `metrics.prometheusRule.enabled`;
checked with `promtool test rules` and `scripts/check_alert_metrics.py`):

| Alert | When | Severity |
|---|---|---|
| `HerdBackupTooOld` | the last successful backup is older than `HERD_BACKUP_ALERT_AFTER_HOURS` (`backup.alertAfterHours`, 26), for 10 minutes | critical |
| `HerdBackupFailing` | the last backup failed (more recent than the last successful one); gone with the next successful one | warning |
| `HerdOffsiteBackupFailing` | the last successful backup did not reach the restic repository | warning |
| `HerdBackupDriveFailing` | the copies have not reached Google Drive for an hour after five failures in a row, or Google refuses the access | warning |
| `HerdBackupNeverRan` | no successful backup for 26 hours since a worker has reported the metric (job missing, schedule does not fire) | critical |

## Operations: Compose and Helm

**Compose** (`deploy/compose/compose.yml`, also with `compose.nodes.yml`): the service
`backup` (the same image, `python -m app.ops backup schedule`) backs up according to
`HERD_BACKUP_SCHEDULE` into the volume `backups` (`/backups`), reads the attachments
read-only and opens no port. `HERD_SECRET_KEY` comes from `ai.env` (only for the key id
in the archive), repository, password and storage access for restic from
`backup.env` (template `backup.env.example`). By hand:
`docker compose exec backup python -m app.ops backup run` (or `list`, `verify`).
The service's `/tmp` is a tmpfs (memory) with a limit of 1 GiB: only restic's cache lies
there, the dump goes into the volume `backups`.
`smoke.sh` backs up in the service, restores the archive into a second database and copies
a backup with the real restic into a repository in the container.

**Helm**: a CronJob `<release>-backup` (on by default, `backup.enabled`) with
`backup.schedule` (time zone Etc/UTC), `concurrencyPolicy: Forbid`, `backoffLimit: 0`
(a failure is not retried, `HerdBackupFailing` reports it) and at most 6 hours of run
time, on a PVC of its own `<release>-backups` (kept on uninstall;
`backup.persistence.*`). The attachments PVC is mounted read-only: if the chart creates
it with ReadWriteOnce, it sets a pod affinity of the job pod to the node of an API pod
(where the claim is mounted); ReadWriteOncePod cannot be shared and is refused with
`backup.enabled`; a claim of your own (`persistence.existingClaim`) should be
ReadWriteMany, otherwise the job has to reach the right node some other way. Offsite: `backup.offsite.existingSecret` names a Secret with
`HERD_BACKUP_OFFSITE_REPOSITORY`, `HERD_BACKUP_OFFSITE_PASSWORD` and the storage
credentials; it reaches only the backup job, which gets from `ai.existingSecret` only
`HERD_SECRET_KEY`. With `networkPolicy.enabled` the job may reach only DNS, the database
and `backup.offsite.egress`. The worker gets `HERD_BACKUP_ALERT_AFTER_HOURS` from
`backup.alertAfterHours`. The job pod's `/tmp` (emptyDir, only restic's cache) is limited
to `backup.tmpSizeLimit` (2Gi); during the backup the dump lies beside the archive on the
PVC `<release>-backups`, which therefore needs room for one more dump beside the archives
kept. The image comes with restic 0.19.1, built from source (source archive with the
checksum from the release's `SHA256SUMS`, Go 1.27.4, modules with security fixes from
`deploy/restic/go.mod` and `go.sum`; see `Dockerfile`), because the published binaries
are built with an older Go.

## Separate database roles (since M9b, optional)

The default is **one** database role: it owns the schema and serves the requests at the
same time. That is enough for small installations. If you want it tighter (ASVS V13.2.2),
separate two roles:

- The **migration role** owns the schema. The migration, the backup (`pg_dump`) and the
  restore (`pg_restore`, `psql`) connect with it, through
  `HERD_MIGRATE_DATABASE_URL` (without a password) and `HERD_MIGRATE_DATABASE_PASSWORD`
  or `HERD_MIGRATE_DATABASE_PASSWORD_FILE`. All commands of `python -m app.ops` take it
  when it is set.
- The **runtime role** is the role of `HERD_DATABASE_URL` and is named in
  `HERD_DATABASE_RUNTIME_ROLE`. At the end of every migration it gets `SELECT`, `INSERT`,
  `UPDATE` and `DELETE` on all tables, `USAGE`, `SELECT` and `UPDATE` on all sequences,
  and through `ALTER DEFAULT PRIVILEGES` the same on everything later migrations create.
  It may not alter, create or drop tables; `CREATE` in the schema `public` is revoked
  from `PUBLIC` (`core/db_roles.py`). The table `alembic_version` (the state of the
  migrations) it may only read, for `/ready`; only the migration role may write it.
  `HERD_MIGRATE_DATABASE_URL` without `HERD_DATABASE_RUNTIME_ROLE` is a start error.
- Operations create the roles (the runtime role with `LOGIN` and a password, nothing
  else). If the runtime role is named only later, one migration is enough
  (`HERD_ROLE=migrate` or a restart in role `all`); the rights are granted anew on every
  run.
- **Restoring into the running installation from the administration** does not work with
  separate roles: the check reports `restore.not_schema_owner`, because the app has only
  the runtime role (it checks that the role owns the schema `public` or owns the
  database; `CREATE` in the schema is not enough, because the swap drops it). The
  restore then happens on the command line with the migration role
  (`python -m app.ops restore apply --replace --confirm NAME`, in the container of the
  backup service or job, which knows it). Backing up from the administration ("Back up
  now") remains possible: the worker reads everything with the runtime role.

**Compose:** `deploy/compose/compose.roles.yml` on top of `compose.yml`
(`docker compose -f compose.yml -f compose.roles.yml up -d`, `HERD_APP_DB_PASSWORD` in
`.env`): the service `db-roles` creates the role `herd_app` once and sets its password on
every start; the app serves requests as `herd_app` and migrates as `herd_owner` (the role
of `db-owner`, not a superuser), the service `backup` backs up as `herd_owner`. With
`compose.nodes.yml` the service `migrate` takes the three variables; you set the nodes'
runtime role there through an overlay of your own of `HERD_DATABASE_URL` and
`HERD_DATABASE_PASSWORD`.

**What the separation in `compose.roles.yml` protects and what it does not:** the service
`app` runs there in role `all` and migrates at start, so it knows the migration role's
password (`HERD_MIGRATE_DATABASE_PASSWORD`) as long as it runs. The separation prevents a
request, say through an SQL injection, from changing the schema, dropping tables or
rewriting the state of the migrations: requests run over the runtime role's connections.
It does **not** prevent code executed in the app's container (a hole that lets someone
run commands or Python) from reading the environment and connecting as the migration
role. Against that case, the only help is to keep the migration role's credentials out of
the serving processes: the chart does that (only the migration and backup jobs get
them), and so does `compose.nodes.yml` (only the service `migrate` and the backup
service).

**Helm:** `database.migrate.url`, `database.migrate.existingSecret` (key
`password`) and `database.migrate.runtimeRole` (only together, only with an external
database). Only the migration job and the backup job get the migration role; API and
worker pods connect with `database.url`, that is, as the runtime role.

## Restoring into a running installation (maintenance mode)

Replaces the whole state of a **running** installation with an archive, without stopping
the app. With the installation's `HERD_*` settings (database, `HERD_DATA_DIR` or
`HERD_STORAGE` and `HERD_S3_*`, `HERD_SECRET_KEY`, `HERD_BACKUP_DIR`):

```bash
python -m app.ops restore check ARCHIVE        # expected: restore.target_not_empty, nothing else
python -m app.ops restore apply ARCHIVE --replace --confirm "<name of the organisation>" [--without-secrets] [--allow-superuser]
python -m app.ops maintenance status           # "off" or "on restore since <time>"
python -m app.ops maintenance off              # only after an abort (below)
```

Connected as a superuser, the command ends with `restore.superuser_refused` before it
does anything; `--allow-superuser` lifts that ([the risk](#what-an-archive-may-run)).
`--confirm` requires the name of the organisation of the **running** installation,
exactly (upper and lower case count): a guard against restoring into the wrong
installation. It is the name from `HERD_BOOTSTRAP_ORG_NAME` at the first start (default
"Meine Organisation"); signed in, `/api/auth/me` shows it in the browser (`org.name`).
Without `--confirm` the command ends with `restore.confirm_missing`.

**What happens** (all under the advisory lock `herd.schema`, no migration and no second
restore in between):

1. the checks from [`restore check`](#restore-into-an-empty-installation)
   except "empty", plus the name;
2. a **safety archive** of the current state into `HERD_BACKUP_DIR` (an ordinary backup
   with trigger `pre_restore`, it counts for retention and alerts like any other); if it
   fails, nothing goes further. After that the command holds the lock `herd.backup`: no
   other backup reads the database while it is swapped;
3. **maintenance mode on** (audit `maintenance.started`); 10 seconds of run-down, in
   which every process learns of it (at once through `NOTIFY herd_maintenance`, after 5
   seconds at the latest) and running requests end. A process that starts only after
   that (a new pod, a restart) counts as in maintenance until it has read the state once;
4. the archive's files that are not yet in the storage (local or in S3, as
   `HERD_STORAGE` says; [below](#attachments-in-s3)), then the database in
   **one** transaction (`psql`): `DROP SCHEMA public CASCADE`, `CREATE SCHEMA public`
   (owned by the restoring role),
   the archive's dump (from `pg_restore --file=-`, without an intermediate file),
   maintenance mode in the restored state, `COMMIT`. The `COMMIT` goes out only once
   `pg_restore` has run through without error; on any error `psql` is ended before it
   reads a `COMMIT`, and the transaction rolls back. Of the dump only what belongs to this
   software's schema runs (see [What an archive may run](#what-an-archive-may-run));
   right before the `COMMIT` the swap checks that its transaction is still the same
   one. After the swap the storage is looked at once more: a file of the archive that a
   cleanup still under way removed meanwhile is put back. If the storage refuses one, the
   others are put back all the same; after five failures in a row it is not asked again.
   What is then missing, or could not be looked at, is named by the output (`warning: …
   files …`), the audit (`files_missing`) and the log (`backup.restore_files_missing`
   with the keys): once the storage answers, restore the archive again;
5. `alembic upgrade head` (an older archive is brought up to date) in one transaction
   with maintenance mode (no migration commits in between; even an archive of 1.0.0
   without the maintenance table does not leave maintenance mode; if it fails, the
   restored state stays with maintenance mode on), then as with the empty
   installation: all sessions, open sign-in flows and live grants deleted, audit
   `backup.restored` (with `replaced`, `safety_archive` and `via: cli`); the safety
   archive is listed afterwards in `backup list` of the restored installation too;
   files that only the old state needed get a tombstone and disappear after 48 hours if
   nothing needs them again (also those whose attachment was deleted shortly before, and
   those uploaded after the safety archive). One narrow gap remains: an upload that begins
   to store its file in the moment after the replace has read the old state's files and
   before the swap leaves a file nobody needs and nothing removes (it only takes space);
6. **maintenance mode off** (audit `maintenance.ended`).

The output names revisions, tables, files and the safety archive:
`replaced by <archiv>: revision … -> …, 70 tables, 3 files; safety archive herd-….tar`.
The duration is that of a backup plus that of a restore plus 10 seconds (measured with
10,000 pages and 1 GiB of attachments: backup 10–11 s, restore 8–9 s,
[fact sheet](STECKBRIEF.md) (German)).

**What people notice:** in maintenance mode the API answers everything with 503
`maintenance.active` and `Retry-After: 30`, except `GET /api/maintenance` (says since
when and why) and the interface's files; `/health`, `/ready` and `/metrics` on the
internal port stay reachable. Live connections (`/api/stream`) end and reconnect (then
503); live editing closes with 4503 and saves nothing more (what was typed in the last
seconds belongs to the state being replaced). Afterwards every person is signed out and
signs in again. Access through `/mcp` answers 503 as well; access tokens stay valid if
the archive holds them.

**What the worker does:** the loops pause (no events, no due terms, no cleanup; a
cleanup under way stops before its next file or batch of rows); agent
runs in progress are cancelled as on a stop and continued from their journal after
maintenance, provided the archive holds them. A paused worker stays `ready` (no
`HerdWorkerStalled`).

**Requirements:** `psql` and `pg_restore` in the `PATH` (included in the image), at least
16.10 or 17.6 (else `restore.tools_too_old`: only these versions block meta-commands in
a dump's script with `\restrict`); the app's database role must be allowed to drop the
schema `public` (owner of the database or of the schema; check with managed databases);
room on the backup volume for one more archive. A transaction left hanging open somewhere
holds up the `DROP SCHEMA` for at most 60 seconds (`lock_timeout`), then the swap fails.

It is refused (nothing changes at the target) with the check's codes and:

| Code | Meaning |
|---|---|
| `restore.confirm_missing` | `--replace` without `--confirm` |
| `restore.confirm_mismatch` | the name does not match (or the database has no organisation: then restore into an empty installation) |
| `restore.safety_backup_failed:<code>` | the safety archive failed, `<code>` from the backup's table above (`backup.schema_behind`: migrate first) |
| `backup.already_running` | a backup has just begun; try again |

If the swap fails (`failed <code>`) or the restore is aborted between maintenance mode and
swap (Ctrl-C or a stop of the process during the run-down), the **old state is
complete**: the files just written are removed, maintenance mode is off, the audit has
`backup.restore_failed` (archive, code). The safety archive stays `ok` in
`backup list`. Codes: `restore.swap_failed` (an SQL error in the swap, such as missing
rights for `DROP SCHEMA` or the lock timeout), `restore.pg_restore_failed`,
`restore.tool_missing`, `archive.member_checksum`, `archive.dump_foreign`,
`restore.failed` (something else). The command does not assume that the old state is
there: after every error it asks the database (after a rollback the schema `public`
still has the same id, after a successful swap a mark of that swap).

**Unclear state** (`failed restore.swap_broken` or `restore.swap_unknown`, should never
happen): the archive's script ended the transaction itself (a `COMMIT` in a
definition), or the database could not be reached afterwards. Then the old state is
possibly **no longer** there; maintenance mode stays on as far as the database still
allows (audit `backup.restore_failed` with the code). Restore the safety archive from
step 2 with `restore apply … --replace` (with `swap_broken` the database may have no
organisation any more: then as with an
[empty installation](#restore-into-an-empty-installation), after emptying it),
and do not use the foreign archive again.

**Abort after the swap** (`failed restore.finish_failed`, rare: the migration or the
connection broke off, for instance): the database already has the archive's state,
maintenance mode stays **on** (the app serves nobody with a half-finished state). Fix the
cause in the log, migrate the database if needed (`HERD_ROLE=migrate`, in the chart the
migration job), and run the same command again: it takes a new safety archive and runs
all the way through. Use `maintenance off` only if you deliberately carry on without
restoring again (the sessions from the archive then still apply). If the command itself
ends in the middle of the swap (process ended), the database rolls back; maintenance mode
stays on until `maintenance off` or a new attempt ends it. If the command (or the API
process) is interrupted after the `COMMIT` has gone out, it first asks the database: if
it already has the archive's state, it ends as above with `restore.finish_failed` (the
archive's files stay, maintenance mode stays on); otherwise like a failed swap.

### What an archive may run

A dump in `pg_dump`'s format is a script: every definition is in it as text and runs on
restore as it stands, with the role that restores (with
[separate roles](#separate-database-roles-since-m9b-optional) the migration role,
otherwise the app's database role). An
archive that someone uploads or puts into the backup directory is therefore as
trustworthy as an operator's shell. Three protective layers limit what a foreign or
altered archive can do:

1. **Only our schema.** Every check (`restore check`, "Check") and every restore reads
   the dump's table of contents (`pg_restore --list`) and admits only tables, their
   data, sequences, defaults, indexes and constraints in the schema `public`, functions
   and triggers only with the names from our migrations. Rights (`ACL`), the schema
   `public` itself and its comment (whoever owns it) as well as the extension `plpgsql`
   with its comment, the schema `herd_vector` and the extension `vector` with its comment
are left out: the swap creates `public` itself, owned by the
   restoring role, every installation has `plpgsql`, `vector` lives outside `public` and must be there
before (`restore.vector_missing`), and the migration grants the
   runtime role's rights anew after the restore. That is also why every backup of an
   installation that was replaced once can be restored again (its dump names `public`
   with its owner). Anything else (another schema, another extension, a comment, a view,
   a rule, an event trigger, a foreign function) makes the archive refused:
   `archive.dump_foreign`. A database with a further extension (such as
   `pg_stat_statements` or `pg_trgm`, as some managed databases create) or a further
   schema therefore yields backups that cannot be restored this way: the app needs none
   of them; remove them before the first backup or put them into a database of their own. Exactly the checked list
   is restored (`pg_restore --use-list`).
2. **No meta-commands.** `pg_restore` from 16.10/17.6 encloses the script with
   `\restrict` and a key that the swap chooses at random; `psql` runs no commands such
   as `\!` inside it.
3. **One transaction.** If the script ends the transaction itself, the check before our
   `COMMIT` fails (`restore.swap_broken`, above).

A file of the archive must lie under the key that names its SHA-256
(`attachments/<org>/<sha256>`), else `archive.member_checksum`.

The definitions of admitted entries remain text from the archive: an admitted entry can
call an admitted function, from a `CHECK` constraint for instance. That is why only a
**role without superuser right** restores (review M9b F2-1): the owner of the database
and of its schema `public`, with separate roles the migration role. Even with a tampered
entry it cannot start programs on the database server (`COPY … TO PROGRAM`) or read the
server's files; what it can do stays within its own database.

- **The shipped stacks** never connect the app as a superuser. A shipped PostgreSQL
  creates only its superuser (`POSTGRES_USER`, in the chart `herd`); so before the app,
  on every start, `python -m app.stack db-owner` runs as that superuser
  (`app/stack/db_owner.py`): it creates the role `herd_owner` (`LOGIN`, nothing else; an
  existing role of that name is reset to exactly that), sets its password from a file
  generated once at random (256 bits, mode 0400; set as a SCRAM verifier, so the clear
  text never reaches the server's log), and hands it the database, the schema `public`
  and every object in it. Compose (`deploy/compose/compose.yml` and the overlays
  `nodes`, `s3`, `roles`): service `db-owner`, password in the volume `secrets`
  (`db_owner_password`). Docker server stack (`docker-compose.yml`): service `db-owner`, the
  password is generated by `init`. Chart with `postgresql.enabled`: an init container
  `db-owner` in the migration job, the password in the generated Secret under
  `owner-password` (with `database.existingSecret`, create it there by hand). The stacks
  do not change an external database: operations create its role, without superuser
  right.
- **Existing installations** move over at their next start without a manual step:
  `db-owner` creates the role and hands it everything the superuser had created until
  then (tables, sequences, functions, types), and the app connects afterwards as
  `herd_owner`. Whatever an operator later creates as a superuser is handed over by the
  next start in the same way.
- **The administration** refuses the restore if the app is connected as a superuser
  after all (409 `restore.superuser_refused`, with text in the interface).
- **The command line** (`restore apply --replace`) refuses a superuser as well
  (`restore.superuser_refused`, exit 1), unless `--allow-superuser` is given.
  **The risk:** with `--allow-superuser` an archive's dump runs with all of the
  superuser's rights; a tampered archive can then, through an admitted entry, start
  programs on the database server and read or write its files, as the database server's
  user. Only for archives that demonstrably come from your own installation and have not
  been in other hands since (straight from your own backup directory, for instance), and
  only when no role of its own is possible. Better: create a role like `herd_owner` and
  restore with it.

The right `backup.manage` (backups and restoring in the administration, M9b) belongs only
to the role `owner`, not `admin`: an archive holds direct messages, which admins read only
through the logged inspection. The command line acts as `system` (`via=cli`).

### While running with Compose

Not run in this environment (no Docker); the commands follow `compose.yml`. The app keeps
running; the restore runs from a one-off container of the app service (the service
`backup` mounts the attachments read-only):

```bash
docker compose exec backup python -m app.ops backup list   # choose the archive
docker compose run --rm --no-deps -v backups:/backups --entrypoint "python -m app.ops" \
  app restore check /backups/<archive>.tar          # expected: restore.target_not_empty
docker compose run --rm --no-deps -v backups:/backups --entrypoint "python -m app.ops" \
  app restore apply /backups/<archive>.tar --replace --confirm "Meine Organisation"
```

The same with `compose.nodes.yml`; all nodes go into maintenance mode together.

### While running with Kubernetes

Not run in a cluster. Derive a job from the CronJob as in step 4
[below](#procedure-in-kubernetes), but with `command` `["/usr/bin/tini", "--", "python",
"-m", "app.ops", "restore", "apply", "/backups/<archive>.tar", "--replace", "--confirm",
"<name of the organisation>"]`; on the volume and on the mount `data` remove every
`readOnly: true`, **keep** the `affinity` block (the API pods are running, and a
ReadWriteOnce PVC of the attachments requires the same node). With `s3.enabled` the
CronJob has no attachments volume and no `affinity`; the job then writes the files into
the bucket. Do not stop the app
and do not suspend the CronJob (the restore holds the lock `herd.backup`; a CronJob
that starts just then ends with `backup.already_running`).

## Attachments in S3

Instead of in the directory `HERD_DATA_DIR`, the attachments can lie in an S3-compatible
store (AWS S3, SeaweedFS, Ceph, Garage, MinIO …): `HERD_STORAGE=s3`. Then Kubernetes needs
no ReadWriteMany volume for them; `HERD_DATA_DIR` holds only temporary files (uploads,
import, export, copying).

| Setting | Meaning |
| --- | --- |
| `HERD_STORAGE` | `local` (default) or `s3` |
| `HERD_S3_ENDPOINT` | address of the store, `scheme://host[:port]` without a path (path-style requests, `/<bucket>/<key>`) |
| `HERD_S3_REGION` | region of the signature, default `us-east-1` |
| `HERD_S3_BUCKET` | the bucket; it must exist |
| `HERD_S3_ACCESS_KEY_ID` | access key |
| `HERD_S3_SECRET_ACCESS_KEY` or `HERD_S3_SECRET_ACCESS_KEY_FILE` | secret key, as a value or as a file (one of the two) |
| `HERD_S3_PREFIX` | optional: all keys under this prefix (several installations in one bucket) |

The app speaks S3 itself (signature AWS SigV4 over httpx, no SDK). Every request goes
through the egress check (`core/egress.py`): exactly the endpoint's host is allowed,
even if it is private; metadata and link-local addresses stay blocked, redirects are not
followed, a proxy from the environment is not used. The secret key never appears in logs,
errors or URLs; on an error, logs name only the operation, the code (`s3.denied`,
`s3.unreachable`, `s3.no_bucket` …) and the HTTP status. If the store cannot be reached,
uploads and downloads answer 503 `storage.unavailable`. Every file is uploaded with its
SHA-256 (`x-amz-content-sha256`, the store checks it, and so does the app before the last
part); the checksum is also attached to the object as the metadata `x-amz-meta-sha256`.
The worker removes deleted attachments after the period of 48 hours, as in the directory.

```bash
python -m app.ops storage check            # "ok s3" or "failed <code>": write, read, delete a probe
python -m app.ops storage copy --to s3     # attachments from HERD_DATA_DIR into the bucket
python -m app.ops storage copy --to local  # and back
```

**Moving** an existing installation: `storage copy --to s3` while the app is running
(reads `HERD_S3_*`, even while `HERD_STORAGE` is still `local`), then set
`HERD_STORAGE=s3` and restart, then `storage copy --to s3` once more for what has been
uploaded meanwhile. Copying can be repeated: keys are content-addressed, what lies at
the target with the same size is skipped
(`copied N, present M, gone G, B bytes`; `gone` are files whose deletion period expired
during the copy). Every file is checked at the target against its size and SHA-256.

**Backup and restore** read and write through the same store: the backup fetches the
files from the bucket into the archive (archive format unchanged, the manifest names
`storage`), `restore check` checks the target storage in the bucket for keys with other
content, `restore apply` writes the files there (by the archive's size and SHA-256; if
one differs, `archive.member_checksum`, if it cannot be reached:
`restore.storage_unavailable`). An archive from an installation with a directory can be
restored into one with S3 and the other way round. As before, the archive holds exactly
the files the database snapshot points to; versioning or replication of the bucket does
not replace a backup.

**Compose**: `compose.s3.yml` starts SeaweedFS (Apache-2.0) beside the app, creates the
bucket and switches `app` and `backup` over ([`deploy/compose/README.md`](../deploy/compose/README.md#attachments-in-s3)).
**Helm**: `s3.enabled` with `s3.endpoint`, `s3.bucket`, `s3.region`, `s3.prefix` and
`s3.existingSecret` (keys `access-key-id` and `secret-access-key`; the secret key is
mounted as a file); the settings reach only the API, the worker and the backup job. With
`s3.enabled` the backup job mounts no attachments PVC and needs no pod affinity;
`persistence.enabled=false` is then possible. With `networkPolicy.enabled`, `s3.egress`
opens the way to the store for exactly these pods.

## Restore (into an empty installation)

The restore runs from the command line, with the `HERD_*` settings of the **target**
installation (database, `HERD_DATA_DIR`, `HERD_SECRET_KEY`; with S3 `HERD_STORAGE` and
`HERD_S3_*`):

```bash
python -m app.ops restore check ARCHIVE                      # "ok" or problem codes, plus warnings
python -m app.ops restore apply ARCHIVE [--without-secrets]  # only into an empty installation
```

**Empty** means: no table in the schema `public` (a freshly created database, not yet
migrated, no app process has started on it) and in the storage no key of the archive
with other content (same key = same content, checked by SHA-256). A running
installation is replaced by `--replace`
([below](#restoring-into-a-running-installation-maintenance-mode)).

It is refused with a code; nothing changes at the target then:

| Code | Meaning |
|---|---|
| `archive.*` | the archive itself does not match (see `verify` above) |
| `restore.archive_newer` | the archive has an Alembic revision this code does not know (a newer version): first deploy the matching or a newer app version |
| `restore.target_not_empty` | the target database already has tables |
| `restore.backup_running` | a backup is running at the target right now (it holds the lock `herd.backup`): stop it or suspend the CronJob, then again |
| `restore.file_conflict` | a key of the archive lies in the storage with other content |
| `restore.server_too_old` | the target server has a lower major version than the source server |
| `restore.vector_missing` | the target database lacks the extension `vector` in schema `herd_vector` (a superuser makes it: `python -m app.stack db-owner`, or by hand, [Installation](INSTALLATION.md)) |
| `restore.tools_too_old` | `pg_restore` is older than the archive's `pg_dump` (or missing); when restoring into a running installation also: `pg_restore` or `psql` older than 16.10 or 17.6 |
| `archive.dump_foreign` | the dump holds more than this software's schema ([above](#what-an-archive-may-run)) |
| `restore.secret_key_mismatch` | the archive has `enc:` values, and neither `HERD_SECRET_KEY` nor `HERD_SECRET_KEY_PREVIOUS` has the id from the manifest |
| `restore.secret_key_missing` | the same, without any key at the target |

Warnings do not hold it up: `restore.env_missing:<NAME>` (an environment variable for an
`env:` reference is missing at the target) and, with a key problem,
`restore.secrets_unreadable:<table.column>=<count>`.

**Without a matching key**, `--without-secrets` restores anyway: the `enc:` values stay
unreadable. AI connections, connectors and OAuth clients then report "secret not
available" until an admin enters the value anew.

The procedure, under the advisory lock `herd.schema` (every migration takes the same one;
so an app process starting in role `all` waits instead of migrating in between) and the
backup lock `herd.backup` (until the end no backup starts, one started ends with
`backup.already_running`, and the due loop marks nothing):

1. the checks above;
2. the archive's files into the storage (each checked against the manifest while
   writing; existing ones with the same content stay);
3. the database with `pg_restore --no-owner --no-privileges --single-transaction
   --exit-on-error` (all or nothing; if it fails, the files just written are removed
   again), only the entries that belong to this software's schema
   (`--use-list`, [What an archive may run](#what-an-archive-may-run)); the dump
   goes from the archive straight into `pg_restore` (standard input), without an
   intermediate file;
4. `alembic upgrade head` in one transaction, if the archive has an older known
   revision;
5. in one transaction: all sessions and open OAuth flows deleted (after a restore every
   sign-in is invalid), backup runs in the state `running` become `interrupted`
   (`backup.in_restored_archive`, no failure for the alert), an audit entry `backup.restored` (`system`, archive name,
   revisions).

Then start the app as usual. `restore apply` prints revisions, tables and files; if a
step fails, it ends with `failed <code>` (`restore.pg_restore_failed`,
`restore.tool_missing`, `archive.member_checksum`; if the archive changed after the
checks: `archive.truncated`, `archive.member_missing`, `archive.unreadable`). The
database then stays empty, files just written are removed again.

What step 5 clears is listed in `CLEARED_AFTER_RESTORE` (`backend/app/ops/restore_after.py`):
`collab_grant`, `oidc_flow`, `user_session`, `oauth_flow`. So every person signs in
again, open sign-ins at an OIDC provider or OAuth server start over, and open live
editing sessions reconnect.

### Without the key

The archive has `enc:` values in these columns (the manifest counts them per column):
`ai_connection.secret_ref` (AI connections), `connector.secret_ref` and
`connector.refresh_token_ref` (connectors of the MCP servers), `oauth_client.client_secret_ref`
(OAuth clients), `oidc_provider.client_secret_ref` (sign-in providers),
`user_totp.secret_ref` (second factor), `calendar_subscription.url_ref` (addresses
of calendar subscriptions) and `backup_drive.key_ref` (the recovery key of the copies in
Google Drive); connectors and OAuth clients include the access of connected
calendars (CalDAV app passwords, Google tokens) and the calendar's Google apps.
Without a matching
`HERD_SECRET_KEY`, `restore check` refuses with `restore.secret_key_mismatch` or
`restore.secret_key_missing` and lists
`restore.secrets_unreadable:<table.column>=<count>`. With `--without-secrets`,
`restore apply` restores anyway; then:

- all other data (pages, messages, tickets, attachments, people, rights) is
  completely there, signing in with a password works;
- AI connections, connectors, OAuth clients and sign-in providers with a stored
  secret report "secret not available" (`SecretUnavailable`): agent runs over these
  connections fail, signing in through these providers does not work;
- an admin enters each secret anew in the administration (AI connection, connector,
  OAuth client, provider under Administration → Sign-in); people reconnect their
  personal connectors;
- `env:` references are not affected, they need only the variable at the target
  (`restore.env_missing:<NAME>` warns if it is missing).

For the [copies in Google Drive](#copies-in-google-drive) this means: nothing is copied until
an owner enters the app's client secret anew with **"Change client secret …"**, presses **"Make
a new key …"** and connects again. The copies made so far need the old recovery key.

In the calendar ([`CALENDAR.md`](CALENDAR.md)) this means:

- **Subscriptions** fail when fetched with `subscription.secret_unavailable` and pause
  themselves after five failures (their moderators see it in the activity). The
  events stay as they last were. A moderator enters the address anew under "Manage
  subscription …"; it is then fetched at once.
- **Connected accounts** show "Needs to be connected again" after their next round
  (code `calendar_sync.credential_unreadable`); their people see in the activity "Your
  … calendar needs to be connected again: its stored access can no longer be read
  because the installation's key changed." For CalDAV the person enters her app
  password anew on the calendar page under **"Connected calendars …"** with
  **"New app password …"**. For Google an admin first enters the Google app's client
  secret anew (**"Change …"** under Administration → Calendar settings → Google apps),
  then the person presses **"Connect again"** on the account and consents at Google.
  After that syncing resumes; the linked calendars and their events stay. (Entirely
  without `HERD_SECRET_KEY` the rounds fail instead with
  `calendar_sync.secret_key_missing` until the key is set.)
- **An account's identity** (the checksum `identity_digest`) is learned anew by the first
  sync under the new key, which writes `calendar.account_identity_relearned` to the
  audit for it.
- **Feeds** carry on, because their tokens are stored only as a hash. A "busy only"
  feed answers 503 as long as `HERD_SECRET_KEY` is missing; with a new key, private
  events in it get new identifiers (UIDs), so a calendar program shows them once as new
  events. The same holds for exports.
- **A person's second factor** (TOTP) is unreadable; an admin resets it
  ([`SIGN-IN.md`](SIGN-IN.md)).

A new key at the target is then right: set `HERD_SECRET_KEY` anew, enter the secrets
anew; `HERD_SECRET_KEY_PREVIOUS` is not needed.

### Procedure in Compose

The commands follow `compose.yml`; the same steps for the Docker server stack (with its
volume and project names) are in [`DOCKER-SERVER.md`](DOCKER-SERVER.md#restore) and
were played through there with Docker. In the directory `deploy/compose`, with the same
`.env` and `ai.env` (same `HERD_SECRET_KEY`) as the installation backed up.

The backup volume is called **`to-herd-cats-ai_backups`** (project name `to-herd-cats-ai`
from `compose.yml`, with `-p <name>` accordingly `<name>_backups`; `docker volume ls`
shows it). With `docker compose run -v` exactly this name must stand before the colon:
a bare `backups` mounts a new, empty volume, and the check reports
`archive.format_unknown`.

Going back to an older version follows the order in
[OPERATIONS.md](OPERATIONS.md#going-back-to-the-previous-version).

Check first, then back up, and only after that delete anything: if the check refuses
(`restore.secret_key_mismatch`, `restore.tools_too_old`, `archive.*`), nothing is lost
yet.

```bash
docker compose exec backup python -m app.ops backup list   # choose the archive (name)
docker compose exec backup python -m app.ops backup verify /backups/<archive>.tar
# Check while the old database is still there: a one-off container of the app service
# with the backup volume. Exactly one problem is expected, restore.target_not_empty
# (the database is still full, after all); fix any other first.
docker compose run --rm --no-deps -v to-herd-cats-ai_backups:/backups \
  --entrypoint "python -m app.ops" app restore check /backups/<archive>.tar
# A way back: the current state as a backup of its own (stays in the volume)
docker compose exec backup python -m app.ops backup run
docker compose stop app backup             # with compose.nodes.yml: api-a api-b worker collab backup
# Empty the database (the volume stays; only the database herd is created anew, owned
# by the app's role, herd_owner, which db-owner created; never OWNER herd)
docker compose exec db psql -U herd -d postgres \
  -c 'DROP DATABASE herd WITH (FORCE)' -c 'CREATE DATABASE herd OWNER herd_owner' \
  -c '\connect herd' -c 'CREATE SCHEMA herd_vector' \
  -c 'CREATE EXTENSION vector SCHEMA herd_vector' -c 'GRANT USAGE ON SCHEMA herd_vector TO PUBLIC'
# check once more (now: ok), then restore
docker compose run --rm --no-deps -v to-herd-cats-ai_backups:/backups \
  --entrypoint "python -m app.ops" app restore check /backups/<archive>.tar
docker compose run --rm --no-deps -v to-herd-cats-ai_backups:/backups \
  --entrypoint "python -m app.ops" app restore apply /backups/<archive>.tar
docker compose up -d --wait                # the app starts on the restored state
```

If the restore fails anyway (`failed <code>`), the database stays empty
(`pg_restore` runs in one transaction): go back to the old state with the backup just
made (the same steps from "Empty the database", with its archive).

The app service has the attachments (`app-data`) mounted writable and reads
`HERD_SECRET_KEY` from `ai.env`; the service `backup` mounts them read-only and is
therefore no good for restoring. If the archive comes from the offsite copy, first fetch
it back with restic (`restic -r <repository> restore latest --tag herd --target /tmp/r`,
password from `RESTIC_PASSWORD`/`--password-file`) and copy the `.tar` file together with
its `.manifest.json` into the volume `to-herd-cats-ai_backups`
(`docker compose cp <file> backup:/backups/`).

Onto a **new machine**: take `.env`, `ai.env` (the key!) and `backup.env` along,
`docker compose up -d db` (only the database, which is then empty), copy the archive
together with its `.manifest.json` into the volume `to-herd-cats-ai_backups`, then from
"check once more, then restore" as above. Do not run `docker compose up` before the
restore: the app service (role `all`) migrates at start, and the database is then no
longer empty (`restore.target_not_empty`).

### Procedure in Kubernetes

Not run in a cluster; the names follow the chart (`<f>` is the full name, such as
`herd-to-herd-cats-ai`). With the release whose image matches the archive's revision or
is newer (going back to an older version: exactly with that one,
[OPERATIONS.md](OPERATIONS.md#going-back-to-the-previous-version)):

1. Check and back up while the app is still running (because of the pod affinity the job
   pod needs a running API pod): derive a job from the CronJob with `command`
   `["/usr/bin/tini", "--", "python", "-m", "app.ops", "restore", "check",
   "/backups/<archive>.tar"]` (as in step 4, but the affinity and `readOnly` stay) and
   read its log: exactly `restore.target_not_empty` is expected, fix any other problem
   first. Then back up the current state as a way back and wait:
   ```bash
   kubectl create job <f>-backup-before-restore --from=cronjob/<f>-backup
   kubectl wait --for=condition=complete --timeout=6h job/<f>-backup-before-restore
   ```
2. Stop the app (with an autoscaler `scale` is enough too: an HPA does not scale up from 0)
   and suspend the nightly backup:
   ```bash
   kubectl scale deployment/<f>-api deployment/<f>-worker deployment/<f>-collab --replicas=0
   kubectl patch cronjob/<f>-backup -p '{"spec":{"suspend":true}}'
   ```
3. Empty the database. Shipped PostgreSQL:
   `kubectl exec <f>-postgresql-0 -- psql -U herd -d postgres -c 'DROP DATABASE herd WITH (FORCE)' -c 'CREATE DATABASE herd OWNER herd_owner' -c '\connect herd' -c 'CREATE SCHEMA herd_vector' -c 'CREATE EXTENSION vector SCHEMA herd_vector' -c 'GRANT USAGE ON SCHEMA herd_vector TO PUBLIC'`
   (the app's role, which the init container `db-owner` created);
   an external database is emptied by its operators (created anew, owned by the role from
   `database.url`).
4. Derive a job from the CronJob that restores instead of backing up:
   ```bash
   kubectl create job <f>-restore --from=cronjob/<f>-backup --dry-run=client -o yaml > restore.yaml
   ```
   In `restore.yaml`: set `command` to `["/usr/bin/tini", "--", "python", "-m", "app.ops",
   "restore", "apply", "/backups/<archive>.tar"]` (first, if you like, with `"check"`),
   on the volume and on the mount `data` remove every `readOnly: true` (the restore
   writes the attachments) and delete an `affinity` block (it binds the job to an
   API pod, and none is running). The job gets `HERD_SECRET_KEY` like the CronJob from
   `ai.existingSecret`; without a matching key append `"--without-secrets"` (above).
   Then `kubectl apply -f restore.yaml` and `kubectl logs -f job/<f>-restore`.
5. Start the app again: `helm upgrade` with the same values (sets the replicas and runs
   the migration job; after the restore the database is at the head) or
   `kubectl scale` to the previous numbers; switch the CronJob back on with
   `{"spec":{"suspend":false}}` and `kubectl delete job <f>-restore`.

The archive lies on the PVC `<f>-backups`. One from outside (offsite, another
installation) gets there with a helper pod that mounts this PVC, and `kubectl cp`
(archive and `.manifest.json`).

## Supplement: export per space

Independent of the backup, every person with read access exports a space as a
Markdown ZIP (the space's header → "Actions for this space" (the three dots), [`WIKI.md`](WIKI.md)): all pages
as `.md` with attachments, importable again into a space of the same or another
installation. It does not replace the backup: messages, tickets, versions, rights,
agents and settings are missing from it. It is suited to single spaces, to passing
knowledge on and as a readable copy without the app.

### Rehearsal

`deploy/scripts/restore-rehearsal.sh` plays the whole way through: installation A with
demo data and an attachment, a backup while A runs, a restore into an empty database B,
comparison of all tables (`scripts/compare_databases.py`: rows and a checksum of the
content), signing in to B, A's old cookie is not valid, the attachment has the same
checksum; then the running B (with a new page) is replaced by the same archive
(`--replace`): B answers 503 in between, afterwards B's session is invalid, the new page
gone, the attachment there and the safety archive listed; then the replaced B is backed
up, this backup restored into an empty database C (sign-in and attachment on C) and B
replaced once more by it, whose safety archive passes the check too; finally a tampered
archive is refused. Without Docker, against a
PostgreSQL server through `PGHOST`/`PGPORT`/`PGUSER`/`PGPASSWORD` (default
`localhost:5433`, `herd`); output of the last rehearsal in
[`demo/m9.md`](demo/m9.md) (German). In CI it runs as the job `restore` against PostgreSQL 17.
With `HERD_STORAGE=s3` and `HERD_S3_*` in the environment (a local SeaweedFS, for instance,
`weed server -s3`) the attachments of A and B lie in the bucket, each database under a
prefix of its own (`rehearsal/<database>`), and no attachment may get into a data
directory. The same SeaweedFS serves `tests/test_s3_compatible_store.py`
(`HERD_TEST_S3_ENDPOINT`, `HERD_TEST_S3_ACCESS_KEY_ID`, `HERD_TEST_S3_SECRET_ACCESS_KEY`);
otherwise the tests check against a stub (`tests/support/s3_stub.py`) that recomputes
signatures itself.
