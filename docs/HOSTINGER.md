# Installation on a Hostinger VPS (Docker Manager)

**English** · [Deutsch](de/HOSTINGER.md)

The simplest path to an installation of your own: a Hostinger VPS with the Docker
Manager, the file [`docker-compose.yml`](../docker-compose.yml) from the root folder of
this repository and a few entries in a settings file. No command line needed, no proxy
of your own, no certificates by hand: HTTPS is handled by the Traefik that Hostinger
brings along on the VPS.

The same stack also runs on a server without Hostinger's Traefik: with
`COMPOSE_PROFILES` in the `.env` it brings a Caddy of its own with HTTPS on ports of
your choice, or exposes the app on a port for your own proxy
([Ports](#ports-without-hostingers-traefik)). If you build yourself, want backups off site
(restic) or several API nodes, take the reference under [`deploy/compose/`](../deploy/compose/README.md)
or the Helm chart ([`deploy/helm/to-herd-cats-ai/README.md`](../deploy/helm/to-herd-cats-ai/README.md)).
The three paths are compared in [INSTALLATION.md](INSTALLATION.md), every setting with
its default and effect is in [CONFIGURATION.md](CONFIGURATION.md).

![Hostinger: Traefik in front of the service app, behind it the database db; init generates the secrets, db-owner hands over the database, backup backs up on a schedule into the volume backups](architecture/hostinger.svg)

![After the first deploy: the setup wizard asks for the code from the log of the container app](images/tour/en/01-setup-code.webp)

!["First steps" after the setup: people, sign-in, second factor, AI, backup and demo data](images/tour/en/03-first-steps.webp)

## What you need

- A Hostinger VPS with the **Docker Manager** (operating system template "Docker").
  Memory: at least 2 GB RAM, better 4 GB (app with worker and live editing plus
  PostgreSQL; measurements in the [fact sheet](STECKBRIEF.md) (German)).
- A name for the app: a (sub)domain of your own such as `wiki.my-company.com` whose DNS
  you can change, **or** the VPS's host name (`srvNNNNNN.hstgr.cloud`, shown in hPanel
  with the VPS). That one already has DNS and gets a certificate too.
- An e-mail address and a password for the first person (the owner). You enter them in
  the browser, in the setup wizard; they do not belong in the `.env`.

The image `ghcr.io/janschachtschabel/to-herd-cats-ai` is published since the release
1.1.0 (tag `v1.1.0`, 24 December 2026; see [OPERATIONS.md](OPERATIONS.md#releases-and-updates));
`HERD_IMAGE_TAG` (default `latest`) takes the newest release. What 1.1.0 contains is in
[`RELEASE-1.1.0.md`](RELEASE-1.1.0.md) (German). The text from PDF and Office files and
the search by meaning came after it and need their own services, which this stack does not
run.

## Step by step

### 1. Deploy without values

In hPanel: VPS → **Docker Manager** → **Compose** → **Compose from URL**.

- URL: `https://github.com/janschachtschabel/to-herd-cats-ai-harness`
- Application name: accept the suggestion (it becomes the project name, e.g.
  `to-herd-cats-ai-harness`; below `<project>`).
- **Deploy**.

Hostinger takes the `docker-compose.yml` from the root folder (branch `main`) and
creates `.env.example` as `.env`. The first start needs no values at all: the service
`init` generates the database passwords and the app's keys once and puts them into
volumes of their own; it skips the domain and the first person while they are missing.
After that `db-owner` creates the app's database role. `db`, `app` and `backup` run;
`init` and `db-owner` show as "exited" (exit 0) – that is how it should be.

### 2. Enter `DOMAIN` and redeploy

In the Docker Manager, on the project, **Edit** → `.env`:

```
DOMAIN=wiki.my-company.com
```

`DOMAIN` in lower case, without `https://`. The two fields `ADMIN_EMAIL` and
`ADMIN_PASSWORD` stay empty: you create the first person in the browser in step 4.

Then **redeploy**. `init` checks the values first. If something is wrong, the
deployment fails and the log of `init` says what (see [Diagnosis](#diagnosis)).
**Important:** Docker first stops `app`, `db` and `backup`. They stay stopped until
the value is corrected and redeployed; the app cannot be reached until then. No data
is lost. All fields: [The fields of the `.env`](#the-fields-of-the-env).

### 3. DNS: the name points to the VPS

At your domain provider, create an **A record** for the name from `DOMAIN` that points
to the VPS's IPv4 address (shown in hPanel). With IPv6, an AAAA record as well. As soon
as the record takes effect (minutes to a few hours), Traefik fetches the certificate
from Let's Encrypt by itself. With `srvNNNNNN.hstgr.cloud` this step is not needed.

Check: open `https://wiki.my-company.com`. A page "404 page not found" with a
certificate "TRAEFIK DEFAULT CERT" means: DNS does not take effect yet, or `DOMAIN` does
not fit (see Diagnosis).

### 4. Set up in the browser

Open `https://wiki.my-company.com`. As long as there is nobody in the installation yet,
it shows the **setup** (`/setup`) instead of the sign-in, in German or English:

1. **Language and setup code.** You read the code in the log of the container `app`:
   in the Docker Manager, on the project → container `app` → **Logs** (or in the web
   console `cd /docker/<project> && docker compose logs app | grep "setup code"`). The
   line reads `setup: Einrichtungscode / setup code: XXXXX-XXXXX-XXXXX-XXXXX`; above it
   is `setup: Einrichtung offen / setup is open: https://wiki.my-company.com/setup`.
   Upper and lower case, spaces and dashes do not matter when typing it.
2. **Organisation and account:** the organisation's name, your name, your e-mail
   address, your password (at least 10 characters, not on the list of leaked passwords,
   without your name, your address or the organisation) and your time zone.
3. **Summary** → "Set up". The app creates the organisation, you as the owner, your
   personal space and the space "Allgemein", and signs you in.

After that the setup is **closed for good**: `/setup` leads to the sign-in, the code no
longer counts and appears in no later log. Every restart before then shows the same
code again; whoever does not have it does not get in (wrong codes count per sender
address, at most 30 per minute).

You land on **"First steps"**: inviting people, sign-in through a provider, second
factor, AI connection, backup, demo data, each with a button to the page that does it;
you can skip each card and open it again later through Administration → "First
steps". You add further people under Administration → People → "Add person". If you
want to try things out with example content first:
[Trying it out with demo data](#trying-it-out-with-demo-data).

**No code in the log?** Then the setup is closed, and that is right as soon as there
is a person (also one that `ADMIN_*` created). If the log shows `setup.unavailable` with
`secret_key_missing`, the app's key is missing: `init` could not generate it (see
[Diagnosis](#diagnosis)). The page shows the sign-in and not the setup as long as the
app considers the setup closed.

**Whoever comes first:** the setup is open until someone enters the code and finishes
it. Only whoever can read the log has the code; still, finish the setup soon after
deploying.

### The second way: the first person from the `.env`

Instead of in the browser, the first person can also be created at the start, without
any setup:

```
ADMIN_EMAIL=boss@my-company.com
ADMIN_PASSWORD='a long password of your own'
```

- The password **in single quotes** `'…'`. Only then does it arrive exactly as you
  typed it. Without quotes Docker Compose cuts it silently: from ` #` (space and hash)
  on, the rest counts as a comment, and a `$` is read as a variable. `Green Meadow #7`
  would become `Green Meadow`, and the first person would be created with this
  shortened password. The password itself must not contain a `'`.
- Redeploy and sign in with `ADMIN_EMAIL` and `ADMIN_PASSWORD`. This first person is
  created only while there is nobody yet; changing the two values later creates nobody
  any more.
- **Both at once:** if the two values are in the `.env` at the start and there is
  nobody yet, the person is created from them, and the setup in the browser is closed
  by that (also one that is already open). If someone finished the setup in the
  browser, the values have no effect any more.

After that:

1. Change the password in the app (menu at the top right → "Profile and settings").
2. In the `.env`, **empty** `ADMIN_PASSWORD=` again (the e-mail may stay) and
   redeploy. `init` then also empties the copy of the password in the volume.

**Locked out right after the installation?** If signing in with the password fails
(e.g. because it was cut without quotes), a new `ADMIN_PASSWORD` no longer helps: the
first person already exists. As long as the installation has **no data** yet, simply
start over in the web console:

```bash
cd /docker/<project>
docker compose down -v      # deletes ALL data of this project: database, attachments, backups, keys
```

Then redeploy in the Docker Manager (or `docker compose up -d`) and use the setup in
the browser, or fill in the `.env` correctly (password in `'…'`). If the installation
already has content, do **not** do this: `down -v` would delete it.

## The fields of the `.env`

All fields may be empty; empty means the default named. The values are written without
quotes, **except `ADMIN_PASSWORD`**: put that in single quotes
(`ADMIN_PASSWORD='…'`), otherwise Compose cuts it at ` #` and reads `$` as a variable
(see [the second way](#the-second-way-the-first-person-from-the-env)).

| Field | Meaning | Empty |
|---|---|---|
| `DOMAIN` | The app's name, **only the host name** and **in lower case**: `wiki.my-company.com`, not `https://wiki.my-company.com` or `Wiki.My-Company.com`, without `/` at the end, without a port. No IP address and no name without a dot (there is no certificate for those). A non-ASCII name is written in its `xn--` form (`müller.de` becomes `xn--mller-kva.de`; `init` names it for you). From it come the Traefik rule and the app's public address (`https://<DOMAIN>`, needed for live editing, sign-in over OIDC and OAuth connectors). | the app runs but cannot be reached from outside |
| `ADMIN_EMAIL` | E-mail of the first person (owner, all rights), only for the [second way](#the-second-way-the-first-person-from-the-env). | the first person is created in the browser ([step 4](#4-set-up-in-the-browser)) |
| `ADMIN_PASSWORD` | Her first password, **in single quotes** (`'…'`, without a `'` inside): 10 to 200 characters, not on the list of leaked passwords, without words from the e-mail address or the product name. Empty it after the first sign-in. | the first person is created in the browser |
| `TRAEFIK_NETWORK` | Docker network through which Traefik reaches the app; created when it is missing. | `herd-web` |
| `TRAEFIK_ENTRYPOINT` | Name of the HTTPS entrypoint of Hostinger's Traefik. | `websecure` |
| `TRAEFIK_CERTRESOLVER` | Name of the certificate resolver of Hostinger's Traefik. | `letsencrypt` |
| `COMPOSE_PROFILES` | Only for a server **without** Hostinger's Traefik: `caddy` (HTTPS of its own) or `port` (the app as HTTP for your own proxy), see [Ports](#ports-without-hostingers-traefik). Compose reads this line itself. | none: Traefik serves the app, no port is published |
| `HTTP_PORT`, `HTTPS_PORT` | With `caddy`: the server's ports for HTTP (redirects to HTTPS) and HTTPS. | `80`, `443` |
| `APP_BIND`, `APP_PORT` | With `port`: address and port on which the app can be reached as HTTP. | `127.0.0.1`, `8080` |
| `HERD_IMAGE_TAG` | Version of the image (`ghcr.io/janschachtschabel/to-herd-cats-ai`): empty `latest`, the newest release (every deployment pulls it again); `1.1` follows every `1.1.x`, `1.1.3` stays exactly there. | `latest` |
| `HERD_BACKUP_SCHEDULE` | When backups run, cron with five fields in UTC. | `30 2 * * *` (daily at 02:30 UTC) |
| `HERD_BACKUP_KEEP_DAILY`, `…_WEEKLY`, `…_MONTHLY` | How many backups stay (the newest of each day, week, month). | 7, 4, 6 |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | How large an archive may be that an owner uploads under Administration → Backup (bytes). | 2147483648 (2 GiB) |
| `HERD_BACKUP_ALERT_AFTER_HOURS` | After how many hours without a good backup the alert `HerdBackupTooOld` fires. **Visible only with a Prometheus of your own**, which this stack does not bring; whether the backups succeed is shown here by `backup list` (see [Backups](#backups)). | 26 |
| `HERD_COLLAB_MEMORY_BUDGET_MB` | Memory for pages in live editing; on 2 GB RAM e.g. `200`. | 400 |
| `HERD_RUN_CONCURRENCY` | Runs of AI agents at the same time. | 4 |
| `HERD_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` or `ERROR`. | `INFO` |
| `HERD_FORWARDED_ALLOW_IPS` | Whose statement of the sender address (`X-Forwarded-For`) the app believes: that of the proxy in front. Better set narrower, see [below](#narrowing-the-sender-addresses). | `172.16.0.0/12,10.0.0.0/8,192.168.0.0/16` |

### Narrowing the sender addresses

The app notes the sender's address with sign-ins and changes (log, limits on sign-in
attempts per address). Hostinger's Traefik passes it on. The default, however, believes
this statement from **every container in the network `herd-web`**, not only from
Traefik. If other applications on the VPS share this network, one of them could claim a
false address. Narrower works like this: in the web console, look up the network's
address through which Traefik comes (the "gateway"),

```bash
docker network inspect herd-web --format '{{range .IPAM.Config}}{{.Gateway}}{{end}}'
```

and enter exactly that, e.g. `HERD_FORWARDED_ALLOW_IPS=172.18.0.1`, then redeploy. This
address stays the same as long as the network exists. If it is deleted and created anew
(e.g. after `docker compose down`), it may change; then the app believes no statement
any more and logs Traefik's address. So look it up again briefly afterwards.

### What does not belong in the `.env`

**Not in the `.env`:** the database passwords, `HERD_SECRET_KEY` and the internal token
of live editing. `init` generates them at the first start (256 random bits each) and
puts them into the volumes `<project>_secrets` and `<project>_db-secret`; the services
read them as files (`HERD_*_FILE`, `POSTGRES_PASSWORD_FILE`). The password of the
database's superuser (`db-secret`) is known only to `db` and `db-owner`; the app and the
backup connect as `herd_owner` with `/secrets/db_owner_password`. They stay the same
with every further deployment. **AI keys** and **client secrets** (OIDC, OAuth) you
enter in the app; they are stored encrypted under this `HERD_SECRET_KEY`
([`AI.md`](AI.md)).

## What runs

| Service | Task |
|---|---|
| `init` | once per deployment: generate the secrets (only the first time), check `DOMAIN` and the one-time values; ends with exit 0 |
| `db-owner` | once per deployment, after `init` and `db`: creates the app's database role `herd_owner` (owner of the database, no superuser) and hands the database and everything in it over to it; ends with exit 0 |
| `db` | PostgreSQL 17 with pgvector; only in the project's internal network |
| `app` | the whole app in one container (`HERD_ROLE=all`): at the start the migrations, then API and interface, worker (notifications, agents, automations) and live editing (under `/collab` through the API); as long as there is nobody, it writes the setup code into its log at every start |
| `backup` | backups after `HERD_BACKUP_SCHEDULE` into the volume `<project>_backups` |

No service takes a port of the VPS; Traefik reaches the app through the network
`herd-web` (labels on the service `app`, router and service `herd-app`). The two
services `caddy` and `port` run only when `COMPOSE_PROFILES` names them (next
section).

## Ports without Hostinger's Traefik

On Hostinger `COMPOSE_PROFILES` stays empty: Hostinger's Traefik holds the ports 80 and
443, and the stack publishes no port. On another server without Traefik, one line in the
`.env` switches on one of two services (both take the image `caddy`, Apache-2.0, without
a configuration file):

| `COMPOSE_PROFILES` | What runs | Values |
|---|---|---|
| `caddy` | Caddy in front of the app fetches a Let's Encrypt certificate for `DOMAIN` by itself and serves `https://DOMAIN`. The DNS record of `DOMAIN` must point to the server, and the ports 80 and 443 must be reachable from outside (otherwise the certificate fails; if a router forwards other ports, enter their numbers here). The certificates stay in the volume `caddy-data`. | `HTTP_PORT` (80), `HTTPS_PORT` (443) |
| `port` | The app as plain HTTP on `APP_BIND:APP_PORT`, for a reverse proxy of your own (nginx, Apache, a tunnel) that serves `https://DOMAIN`. The proxy must pass WebSockets under `/collab/` through and pass `/api/stream` on unbuffered with a read timeout of at least one hour ([`deploy/compose/README.md`](../deploy/compose/README.md)). | `APP_BIND` (`127.0.0.1`: only this server), `APP_PORT` (8080) |

`DOMAIN` stays required in both cases: the app knows itself as `https://DOMAIN`
(sign-in, live editing, redirects back). `APP_BIND=0.0.0.0` makes the app reachable
without HTTPS on the whole network; the sign-in needs HTTPS (secure cookies), except in
the browser on the same machine under `http://localhost`. Never `caddy` while another
proxy on the same server holds 80 and 443: the deployment then fails on the taken port.

## Updates

1. Back up first (see below): `docker compose exec backup python -m app.ops backup run`.
2. With an empty `HERD_IMAGE_TAG` (default `latest`): redeploy the project in the
   Docker Manager (or in the web console `cd /docker/<project> && docker compose up -d`).
   Every deployment pulls the image again (`pull_policy: always`), so the newest
   release. If you want to hold a version, enter it: `1.1` pulls only `1.1.x`, `1.1.0`
   stays exactly there; for a newer one, change the value and redeploy. If the registry
   (GHCR) cannot be reached right now, the deployment fails; the running app stays as
   it is. Try again later.
3. The app migrates by itself at the start. Back to an older version only with the
   backup from step 1 ([OPERATIONS.md](OPERATIONS.md#releases-and-updates)).
   A stack of 1.0.0 in which the app was still connected as a superuser moves over
   without a manual step: `init` generates `db_owner_password`, `db-owner` creates
   `herd_owner` and hands everything over to it, and the app then connects as
   `herd_owner`.
4. The setup in the browser stays closed on an update as soon as there is a person:
   the migration remembers that, no start writes a code, the sign-in is as before. Only
   a stack in which there is nobody yet shows the setup after the update
   ([step 4](#4-set-up-in-the-browser)).

## Backups

The service `backup` backs up the database and attachments after
`HERD_BACKUP_SCHEDULE` as a verified archive into the volume **`<project>_backups`**,
on the VPS under `/var/lib/docker/volumes/<project>_backups/_data/`. Every backup
consists of **two files**: the archive `herd-<time>-<version>.tar` and its description
`herd-<time>-<version>.manifest.json`. It clears away old backups according to the
`HERD_BACKUP_KEEP_*` values. It is simpler in the app: **Administration → Backup**
(owners only) shows the backups, backs up at the press of a button, downloads and
uploads archives, checks and restores them ([`BACKUP.md`](BACKUP.md#in-the-administration)).
In the web console:

```bash
cd /docker/<project>
docker compose exec backup python -m app.ops backup run    # back up now
docker compose exec backup python -m app.ops backup list   # the latest backups
ls -l /var/lib/docker/volumes/<project>_backups/_data/     # the files
```

**Do the backups succeed?** This stack brings no alert that notifies you. So look with
`backup list` now and then: in the column `state` the newest row must show `ok`, and its
date (`started`, UTC) must not be older than a day. `failed` means: the backup failed;
the reason is given by the column `error` and `docker compose logs --tail 50 backup`.

### Backups and keys off site

The archives are on the same VPS. If the VPS is lost, they are gone with it. So copy
them regularly to your own computer, **always both files** of each backup (`.tar` and
`.manifest.json`; without the description the archive cannot be restored). On your
computer (Linux, macOS or Windows with PowerShell), with the VPS's IP address from
hPanel:

```bash
mkdir herd-backups
scp 'root@<VPS-IP>:/var/lib/docker/volumes/<project>_backups/_data/herd-*' herd-backups/
```

Also keep the key `HERD_SECRET_KEY` **once**, separately from the archives (e.g. in
your password manager). Without it, after a restore on a new server the stored AI keys
and client secrets are unreadable. Show it in the web console:

```bash
docker compose exec app cat /secrets/secret_key   # keep it safe, do not pass it on
```

The archives are not encrypted and hold all content; the volume is readable only by
root. Treat the copies accordingly. This stack offers no backups off site with restic;
for that, take the reference under `deploy/compose/`.

### Restore

**On the same VPS, while the app runs,** it is simplest in the app:
**Administration → Backup**, on the archive "Restore …" (owners only; type the
organisation's name to confirm). The app first backs up the current state
(`pre_restore`), shows everyone the maintenance page, replaces database and attachments
and signs everyone out afterwards. The same in the web console:

```bash
docker compose exec app python -m app.ops restore apply /backups/<archive>.tar \
  --replace --confirm '<organisation name>'
```

The details are in [`BACKUP.md`](BACKUP.md) ("Restoring into a running installation",
"In the administration").

**On a new VPS** (or when the app no longer starts) the restore goes into an **empty**
database; the steps below empty it. The details and all messages are in [`BACKUP.md`](BACKUP.md)
("Restore"). In the web console, `<project>` is the project name, `<archive>` the
backup's file name (e.g. `herd-20261116T023000Z-1.0.2`):

1. **On a new VPS:** first deploy the stack as in step 1 above (without values). Then,
   from your computer, copy both files of the backup into the volume and give them to
   the app's user (10001):

   ```bash
   scp herd-backups/<archive>.tar herd-backups/<archive>.manifest.json \
     'root@<VPS-IP>:/var/lib/docker/volumes/<project>_backups/_data/'
   ```

   ```bash
   chown 10001:10001 /var/lib/docker/volumes/<project>_backups/_data/herd-*
   ```

   **On the same VPS** the archives are already there; then first back up the current
   state as a way back:
   `docker compose exec backup python -m app.ops backup run`.

2. Stop the app and the backup (the database keeps running):

   ```bash
   cd /docker/<project>
   docker compose stop app backup
   ```

3. **Only on a new VPS:** put the kept key back. The command asks for it; paste it and
   press Enter (the input stays invisible):

   ```bash
   docker compose run --rm --no-deps init set-secret-key
   ```

   It answers with `HERD_SECRET_KEY written (key id …)`. A key shorter than 32
   characters or with spaces is refused, and nothing changes.

4. Check. Exactly one message is expected now, `restore.target_not_empty` (the database
   is not empty yet). If `restore.secret_key_mismatch` appears too, the key does not
   fit: repeat step 3 with the right key.

   ```bash
   docker compose run --rm --no-deps -v <project>_backups:/backups \
     --entrypoint "python -m app.ops" app restore check /backups/<archive>.tar
   ```

   What matters is `<project>_backups` before the colon, with the project name in
   front. With only `backups` Docker mounts a new, empty volume, and the check reports
   `archive.format_unknown`.

5. Empty the database, check once more (now: `ok`), then restore:

   ```bash
   docker compose exec db psql -U herd -d postgres \
     -c 'DROP DATABASE herd WITH (FORCE)' -c 'CREATE DATABASE herd OWNER herd_owner' \
     -c '\connect herd' -c 'CREATE SCHEMA herd_vector' \
     -c 'CREATE EXTENSION vector SCHEMA herd_vector' -c 'GRANT USAGE ON SCHEMA herd_vector TO PUBLIC'
   docker compose run --rm --no-deps -v <project>_backups:/backups \
     --entrypoint "python -m app.ops" app restore check /backups/<archive>.tar
   docker compose run --rm --no-deps -v <project>_backups:/backups \
     --entrypoint "python -m app.ops" app restore apply /backups/<archive>.tar
   ```

6. Start again: `docker compose up -d` (or redeploy in the Docker Manager). Everyone
   signs in anew, with their passwords from the backup.

Restore only archives that come from your own installation: an archive runs as a script
with the app's database role when restored. In this stack that is `herd_owner`, no
superuser: even a manipulated archive starts no programs on the database server this
way, but it can change the app's data ([What an archive may
run](BACKUP.md#what-an-archive-may-run)).
The check refuses a dump with more than the app's schema
(`archive.dump_foreign`).

If the restore fails (`failed <code>`), the database stays empty. Then repeat from
step 4 with another backup (on the same VPS e.g. with the one from step 1).

## Diagnosis

The web console in the Docker Manager is a root shell.

```bash
cat /docker/<project>/.build.log                     # the real cause of "deployment failed"
cd /docker/<project> && docker compose config -q && echo CONFIG-OK
docker compose ps -a                                 # init: exited (0), the others: running
docker compose logs init                             # what init checked and skipped
docker compose logs db-owner                         # role herd_owner created/kept: owns database herd …
docker compose logs --tail 50 app                    # start, migrations, errors of the app
docker network ls                                    # herd-web is there
ss -tlnp | grep -E ':(80|443) '                      # Traefik holds 80/443 (host mode)
cat /docker/traefik/docker-compose.yml               # names of entrypoint and resolver
docker logs $(docker ps -q --filter name=traefik) --tail 40 2>&1   # router and certificate errors
```

Messages of `init`. On exit 2 the deployment stops. Docker has then already stopped
`app`, `db` and `backup`, and they stay stopped until the value in the `.env` is
corrected and redeployed. The data is kept. What `init` reported is shown by
`docker compose logs init`.

| Message | Meaning, remedy |
|---|---|
| `DOMAIN must be a bare host name …` | `DOMAIN` holds an address instead of a name (`https://…`, `/` at the end, port, spaces). Enter only the host name. With non-ASCII letters the message names the `xn--` form that belongs there instead. |
| `DOMAIN must be written in lower case …` | Capital letters in the name. Write it in lower case as the message suggests; otherwise live editing never connects. |
| `DOMAIN must be a full name with a dot …` | A name without a dot (e.g. `localhost`). Enter the full name, e.g. `srvNNNNNN.hstgr.cloud`. |
| `DOMAIN must be a name, not an IP address …` | There is no certificate for an IP address. Enter the VPS's host name or your own domain. |
| `ADMIN_PASSWORD is set but ADMIN_EMAIL is empty` | Set both together (or leave both empty). |
| `ADMIN_EMAIL must be an e-mail address …` | A typo in the address. |
| `ADMIN_PASSWORD must be 10 to 200 characters long` | Choose a longer password. |
| `ADMIN_PASSWORD is easy to guess (auth.password_common)` | The password is on a list of leaked passwords: choose another one. |
| `ADMIN_PASSWORD is easy to guess (auth.password_context)` | It contains a word from the e-mail address or the product name: choose another one. |
| `… is empty: the volume is broken` (exit 1) | A secret file in the volume is empty. Bring it back from a copy; a new database password would lock the app out of its database. |
| `db-owner: cannot reach herd on db:5432 as herd: …` (exit 1) | The database did not answer within 60 seconds, or its password in the volume `db-secret` no longer fits the database volume. Redeploy; if that does not help, read `docker compose logs db`. |
| `/secrets/secret_key: Permission denied. The stack's secret files must be files of user 10001 …` (exit 1) | The key file was put into the volume by hand (as root). Write it anew with `docker compose run --rm --no-deps init set-secret-key` (see [Restore](#restore)), then redeploy. |

Notes (exit 0): `DOMAIN is empty: skipped` is right at the first start.
`ADMIN_PASSWORD is empty: the setup wizard at https://<DOMAIN>/setup makes the first
person if nobody has been set up yet (code: log of app)` appears with every deployment
without `ADMIN_PASSWORD`, also on an installation set up long ago: `init` runs before
the database and does not know whether someone is set up already. Once that has
happened, the wizard is closed and the line means nothing.

Common cases:

- **"404 page not found" with "TRAEFIK DEFAULT CERT":** DNS does not point to the VPS
  yet, `DOMAIN` does not fit the address called, or entrypoint/resolver have other
  names in `/docker/traefik/docker-compose.yml` (then set `TRAEFIK_ENTRYPOINT` or
  `TRAEFIK_CERTRESOLVER`). The Traefik log names the reason.
- **Sign-in does not work:** `docker compose logs app | grep -E "bootstrap|setup"`.
  If the line `setup code` is there, there is nobody yet: open `https://<DOMAIN>` and
  set up ([step 4](#4-set-up-in-the-browser)). If there is a person already, neither
  the start nor the setup creates anyone. If the password of the
  [second way](#the-second-way-the-first-person-from-the-env) was in the `.env` without
  quotes, it may have been cut: see "Locked out right after the installation?" there.
- **Live editing does not connect:** `DOMAIN` must be exactly the name under which the
  app is opened in the browser (in lower case).
- **The app is gone after a change of the `.env`:** `docker compose ps -a` shows
  `init` with exit 2 and the others stopped. `docker compose logs init` names the
  value; correct it and redeploy.

## Calendar

For the calendar you enter **nothing** in the `.env`: all its settings have defaults
and cannot be changed in this stack (subscriptions every 60 minutes, connected
calendars every 5 minutes, imports up to 5 MiB;
[`CALENDAR.md`](CALENDAR.md#operation)). Subscriptions, feeds and connected calendars
work, because `init` generated `HERD_SECRET_KEY` and the public address follows from
`DOMAIN`. Their loops run along in the service `app` (role `all`).

- **Google Calendar:** the administration creates a Google app in the app under
  Administration → Calendar settings ([`CALENDAR.md`](CALENDAR.md), "For
  administration: setting up a Google app"). The redirect URI to enter at Google is
  `https://<DOMAIN>/api/ai/oauth/<ID der App>/callback`; the app shows it after
  creating it, with a button to copy it. If `DOMAIN` changes later, this address
  changes too: then enter the new one at Google.
- **CalDAV servers and subscriptions** are reached by the app only at public addresses
  over `https://`. A server in your own network (a private address or `http://`) is
  allowed only by `HERD_CALENDAR_ALLOWED_HOSTS`, which this stack does not offer; for
  that, take the reference under `deploy/compose/` or the chart.
- The calendar's **alerts** exist only with Prometheus (chart); here failed
  subscriptions report to their moderators and accounts to their people in the
  activity.

## Limits

- A second copy of this stack on the same VPS would need other names for the Traefik
  router (`herd-app` is fixed); for that, take the reference under `deploy/compose/`.
- Attachments are in the volume `app-data`; this stack does not offer S3 storage
  (`HERD_STORAGE=s3`, [`BACKUP.md`](BACKUP.md), "Attachments in S3"): its key would be
  a value in the `.env`, and the service `backup` has no way out. For that, take the
  reference under `deploy/compose/` (`compose.s3.yml`) or the chart.
- **The search goes by words here** (full text over pages, tickets, messages and files).
  The search by meaning ([AI.md](AI.md#the-semantic-index)) needs a model that is
  fetched once and a setting that names its place, and this stack does without both; nor
  is there anything to switch it on in the administration. Text, Markdown, CSV and HTML
  attachments are turned into text here too, and the search finds their words. PDF and
  Office attachments stay files to download, without text.
- **What a bigger server would need** for them, under `deploy/compose/` or with the chart:
  for the search by meaning about 4 GiB of memory for the service `app` alone (the peak
  while indexing was measured at 2,828 MiB for the model, the rest is reckoned) and 1.2
  GiB of disk; for PDF and Office about 5 GiB of memory more, an image of about 2 GB and
  365 MiB of models. With both, PostgreSQL and the system: a VPS with 16 GB of memory
  (reckoned, not tried on one).
- This stack does not offer changing the key `HERD_SECRET_KEY`: the tool for it
  (`scripts.rotate_secrets`, [OPERATIONS.md](OPERATIONS.md)) is not in the image, needs
  `HERD_SECRET_KEY_PREVIOUS` and a way to the database, and this stack has neither. If
  the key has become known, all that remains here is to write a new one with
  `set-secret-key` and then set up again everything that was encrypted under the old
  one (AI keys, client secrets, connected accounts, second factors: these values are
  then unreadable), or to switch to the reference under `deploy/compose/` (whole-app
  review G5-8).
- The protection layers from M9b are on with their defaults and cannot be set in this
  stack: sessions end after 24 hours without use (`HERD_SESSION_IDLE_HOURS`), at most
  120 writes and 30 uploads per person and minute (`HERD_WRITE_RATE_PER_MINUTE`,
  `HERD_UPLOAD_RATE_PER_MINUTE`). Without a counterpart here: the virus scan
  (`HERD_CLAMAV_ADDRESS`), TLS to the database (`HERD_DATABASE_SSLMODE`; the database
  is in the project's internal network here) and separate database roles
  (`HERD_MIGRATE_DATABASE_URL`). If you need them, take the reference under
  `deploy/compose/` or the chart ([INSTALLATION.md](INSTALLATION.md)).
- Very large uploads (up to 25 MB per attachment, 100 MB per import) over a slow line
  may fail at time limits of Hostinger's Traefik; its settings belong to
  `/docker/traefik`, not to this stack.
- The Compose file is kept plain for web editors (no tabs, anchors or nested
  variables); `backend/tests/test_hostinger_compose.py` checks this and the other
  rules, and CI starts the stack (`deploy/scripts/hostinger-smoke.sh`).

## Trying it out with demo data

If you want to see the app with content first, load the demo data after step 4: three
people and the space "Team Nord" with pages, channels, messages, tickets, sprints and a
calendar. Only the owner can do this (the first person, from the setup or from
`ADMIN_EMAIL`), in the app, without the web console (also through the card
"Demo data" of "First steps"):

1. Sign in as the owner, open **Administration → Backup**.
2. In the section "Demo data", click **"Load demo data …"**.
3. Type a password for the three demo people (at least 10 characters; it holds for all
   three and is stored nowhere except as a hash on the accounts) and click
   **"Load demo data"**.

On a fresh installation (no ticket yet, no message, no further space, no further
person) that is enough. If the installation already has content, the dialog also asks
for the word `demo.example` as confirmation; the demo data are then added to what is
there.

**What happens:** first the app backs up the installation into the volume
`<project>_backups` (this stack has one; the archive also appears under
`docker compose exec backup python -m app.ops backup list`). Then it creates people and
content; the page shows the step (Backup, People, Pages, Messages, Tickets, Sprints,
Calendar, Agents). This takes a few minutes. The work is done by the service `app`
itself (role `all`: API and worker in one container); nothing needs to be started in
addition.

**Afterwards sign in** with the password you just typed:

| Person | Sign-in | Role in "Team Nord" |
|---|---|---|
| Anna Nord | `anna.nord@demo.example` | Moderator |
| Ben Berg | `ben.berg@demo.example` | Author |
| Clara Klein | `clara.klein@demo.example` | Reader |

The addresses under `demo.example` receive no mail; that is on purpose. Two agents
(Hilda and Otto, without a run, with two skills from the bundled library) are created
only when an AI model was assigned to everyone beforehand (Administration → AI →
Assignments, "Organisation standard"); otherwise the page says "Agents skipped". There
are no agent runs, connections to the outside or switches turned.

**Getting rid of them again:** there is no targeted deletion of the demo data. The same
page offers two ways:

- **"Restore the state before the demo data …"** restores the backup from before;
  everything that happened in the installation since is lost.
- **"Lock demo people"** locks Anna, Ben and Clara (their content stays; they can be
  unlocked again under Administration → People).

**When it gets stuck:**

- If loading stops with "no worker" (`demo.worker_missing`), the worker in the service
  `app` does not run properly: `docker compose logs --tail 50 app` shows why. What was
  made until then stays; the page offers the backup from before.
- If the page shows "running" for longer than an hour, the service `app` was restarted
  in the middle of loading (such as by redeploying); afterwards it says "interrupted".
- The option cannot be switched off in this stack (`HERD_DEMO_ENABLED` is not in the
  `.env`); only the owner sees it. If you want to switch it off, take the reference
  under `deploy/compose/` or the chart.

All rules in detail (when loading is allowed, states, codes) are in
[`BACKUP.md`](BACKUP.md#demo-data). CI plays exactly this sequence through on the
stack (`deploy/scripts/hostinger-smoke.sh`).
