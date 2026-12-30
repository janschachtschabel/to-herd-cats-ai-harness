# Installation guide

**English** · [Deutsch](de/INSTALLATION.md)

This guide takes you from an empty server to a running installation of
To Herd Cats, with HTTPS, a first owner account and daily backups. If you have
never run a server before, take the way with a Docker manager and follow the numbered steps. If
you run servers already, the sections on your own server, updates and troubleshooting
serve as a reference.

Every way uses the same image (`ghcr.io/janschachtschabel/to-herd-cats-ai`) and the
same database (PostgreSQL). They differ in how much you set up yourself and how far the
installation can grow.

![The stack on a server: Traefik in front of the service app, behind it the database db; init generates the secrets, db-owner hands over the database, backup backs up on a schedule into the volume backups](architecture/docker-server.svg)

![The setup wizard's second step: the organisation and the first owner's account](images/tour/en/02-setup-account.webp)

## Choose your way

| Way | For whom | What it needs | Guide |
|---|---|---|---|
| **On your own computer** (to try it) | trying the app alone, without a domain | Docker with Compose v2, git | [Trying it on your own computer](#trying-it-on-your-own-computer) |
| **A server with a Docker manager** (the simplest) | a team without its own IT that wants to start quickly | a server at a hosting provider whose panel deploys Compose from a Git address, with a Traefik in front, and a domain; no command line | [With a Docker manager, step by step](#with-a-docker-manager-step-by-step) |
| **Your own server with Traefik** | a server where a Traefik already serves ports 80 and 443 | Docker with Compose v2, the root `docker-compose.yml` | [a) An existing Traefik](#a-an-existing-traefik) |
| **Your own server without Traefik** (profile `caddy`) | a server with nothing on ports 80 and 443 | Docker with Compose v2; ports 80 and 443 reachable from the internet | [b) Caddy with its own certificate](#b-caddy-with-its-own-certificate-profile-caddy) |
| **Behind your own proxy** (profile `port`) | a server where nginx, Apache or another proxy already serves HTTPS | Docker with Compose v2, your proxy with a certificate for the domain | [c) Your own reverse proxy](#c-your-own-reverse-proxy-profile-port) |
| **Docker Compose reference** (`deploy/compose/`) | operators who build the image themselves, want offsite backups with restic, S3 storage or several API nodes | Docker with Compose v2, a checkout of the repository, a TLS proxy for real use | [The Compose reference variant](#the-compose-reference-variant) |
| **Helm (Kubernetes)** | organisations with a cluster that want several nodes, autoscaling and failover | a Kubernetes cluster, a PostgreSQL database, an ingress with TLS | [Helm](#helm-kubernetes) |

The first four ways use the same file, the root
[`docker-compose.yml`](../docker-compose.yml). It takes the published image, generates
every secret on its first start and backs up daily. Only how HTTPS reaches the app
differs.

You can change ways later: back up the old installation and restore the archive into
an empty new one ([BACKUP.md](BACKUP.md)). The key `HERD_SECRET_KEY` must move with
it, or stored credentials can no longer be read.

Every release publishes the image `ghcr.io/janschachtschabel/to-herd-cats-ai` under its
number, for 1.4.0 as `1.4.0` and `1.4`, and the newest as `latest`. What a release
contains is in its note: [RELEASE-1.4.0.md](RELEASE-1.4.0.md) and
[RELEASE-1.1.0.md](RELEASE-1.1.0.md), the first one published (both German). Two things in
1.4.0 are off until you switch them on, because they need more memory: the text from PDF
and Office files, which has its own image `to-herd-cats-ai-convert`
([WIKI.md](WIKI.md#pdf-and-office-files-the-role-convert)), and the search by meaning, whose
model you install in the administration ([AI.md](AI.md#the-semantic-index)).

## Trying it on your own computer

To try the app on a laptop or a desktop computer, without a domain or HTTPS, take the
Compose reference: it builds the image from the checkout, so it holds everything that is
on `main`. You need Docker with Compose v2 (Docker Desktop on Windows and macOS, Docker
Engine on Linux), git, 4 GB of free memory (2 GB will do) and about 10 GB of disk for
the image and its build.

1. **Get the files and fill in the two files of settings.**

   ```bash
   git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
   cd to-herd-cats-ai-harness/deploy/compose
   cp .env.example .env
   cp ai.env.example ai.env
   ```

   In `.env` replace every `replace-with-random-hex` with a random value
   (`openssl rand -hex 24`; `HERD_INTERNAL_TOKEN` at least 32 characters, `openssl rand
   -hex 32`), and put your own address into `HERD_BOOTSTRAP_ADMIN_EMAIL` and a password
   of at least 10 characters into `HERD_BOOTSTRAP_ADMIN_PASSWORD`: that is the first
   owner. In `ai.env` set `HERD_SECRET_KEY` (`openssl rand -hex 32`); without it the app
   runs, but cannot store an AI provider's key or set up a Google app. Keep both files:
   the key is needed to read what was stored with it.

2. **Build and start.** `docker compose up -d --build --wait`. The first build takes
   several minutes; `--wait` returns once the app answers.

3. **Sign in.** Open <http://127.0.0.1:8080> and sign in with the address and password
   from `.env`. The setup wizard does not open here, as the owner exists already. Then,
   in the menu at the top right, **Profile and settings**: language, time zone and, if
   you like, a second factor.

4. **Load the demo data** under **Administration → Backup → Demo data**: a small
   company with six people and two teams, with pages, tickets, conversations and calendars
   ([BACKUP.md](BACKUP.md#demo-data)).

5. **Connect a language model** under **Administration → AI settings**: an OpenAI key, or a model
   on the same computer with Ollama or LM Studio, reached from the container as
   `http://host.docker.internal:11434/v1` ([AI.md](AI.md#connecting-a-language-model)).

To stop it: `docker compose down` (the data stays in the volumes); to start again: `docker
compose up -d --wait`; to throw everything away: `docker compose down -v`. Text from PDF
and Office files needs `compose.convert.yml`
([The Compose reference variant](#the-compose-reference-variant)); the search by meaning is
switched on in the app, under Administration → AI settings → Semantic index. This trial serves
plain HTTP on `127.0.0.1` only; for others to use it, take one of the ways above.

## Requirements

- **Server:** Linux on 64-bit x86. The image exists for `linux/amd64` only.
- **Memory:** at least 2 GB RAM, better 4 GB (the app with worker and live editing plus
  PostgreSQL). On 2 GB set `HERD_COLLAB_MEMORY_BUDGET_MB=200` in `.env`. Measured
  values are in the [Steckbrief](STECKBRIEF.md) (German).
- **Disk:** the image is about 540 MB unpacked (about 126 MB compressed). On top come
  the database, the attachments (up to 25 MiB each) and the backups, which stay on the
  same server (by default the newest of the last 7 days, 4 weeks and 6 months).
- **A name for the app:** a domain or subdomain such as `wiki.my-company.com` whose DNS
  you can change. Create a DNS **A record** for this name that points to the server's
  IPv4 address, and an AAAA record if the server has IPv6. A host name your hosting
  provider gave the server works instead, if it already has DNS. An IP address alone
  does not work: there is no certificate for it.
- **Docker with Compose v2** (`docker compose`, not `docker-compose`). Many hosting
  providers offer a server template with Docker that brings both.
- **Ports:**

  | Way | Ports on the server |
  |---|---|
  | A Traefik on the server | Traefik holds 80 and 443; the stack publishes no port |
  | Profile `caddy` | `HTTP_PORT` and `HTTPS_PORT` (default 80 and 443), reachable from outside |
  | Profile `port` | `APP_BIND:APP_PORT` (default `127.0.0.1:8080`), plus 80 and 443 for your proxy |

- **Outgoing:** the server must reach the registry `ghcr.io` to fetch the image, and
  Let's Encrypt to fetch a certificate.
- **PostgreSQL with pgvector:** every shipped stack brings a pgvector image
  (`pgvector/pgvector:pg17`) and creates the extension `vector` itself. With a database
  of your own (Helm with `postgresql.enabled=false`), the server needs pgvector and a
  superuser must create the extension once in the app's database (statements in
  [AI.md](AI.md#the-semantic-index)); without it the migration stops with
  `migrate.vector_missing`.
- **An email address and a password** for the first person, the owner. You type them
  in the browser during setup; they do not belong in a file.

## With a Docker manager, step by step

Many hosting providers offer a Docker manager in their panel that deploys a Compose
file from a Git address, with a Traefik in front of it. Then you need no command line,
no proxy of your own and no certificates by hand: that Traefik provides HTTPS.

1. In the Docker manager, create a project from a Git address (often called "Compose
   from URL"). URL: `https://github.com/janschachtschabel/to-herd-cats-ai-harness`.
   Keep the suggested name; it becomes the project name (below `<project>`). Deploy.
   The first start needs no values. `db`, `app` and `backup` run; `init` and `db-owner`
   show "exited" with code 0, which is correct.
2. Edit the project's `.env` (if the manager did not create it from `.env.example`,
   create it with that content) and enter the name of the app:

   ```
   DOMAIN=wiki.my-company.com
   ```

   Only the host name, in lower case, without `https://`, without a slash, without a
   port. Leave `ADMIN_EMAIL` and `ADMIN_PASSWORD` empty.
3. **Deploy again.** `init` checks the values first. If one is wrong, the deployment
   fails and the log of `init` names it ([Troubleshooting](#troubleshooting)).
4. At your domain provider, create the **A record** for the name from `DOMAIN` that
   points to the server's IPv4 address (your provider names it). With a host name that
   already has DNS this step is not needed. Once the record works (minutes to a few hours), Traefik
   fetches the certificate by itself.
5. Open `https://wiki.my-company.com` and set up the installation in the browser with
   the setup code from the log of the container `app` ([First sign-in](#first-sign-in)).

Every field of `.env`, backups, restore, demo data, limits and troubleshooting in
detail: [DOCKER-SERVER.md](DOCKER-SERVER.md).

<a id="docker-compose-auf-einem-eigenen-server"></a>

## Your own server with Docker

The root `docker-compose.yml` runs on any Linux server with Docker. It starts these
services:

| Service | Task |
|---|---|
| `init` | once per start: generates the secrets (the first time only), checks `DOMAIN` and the one-time values; ends with code 0 |
| `db-owner` | once per start, after `init` and `db`: makes the app's database role `herd_owner` (owner of the database, no superuser); ends with code 0 |
| `db` | PostgreSQL 17, only in the project's internal network |
| `app` | the whole app in one container: migrations at the start, then API and web interface, the worker and live editing |
| `backup` | backups on `HERD_BACKUP_SCHEDULE` into the volume `backups` |
| `caddy`, `port` | optional, only when `COMPOSE_PROFILES` names them (step 3) |

### 1. Get the files

Choose a directory whose name becomes the project name (here `herd`); the volumes are
called after it, e.g. `herd_backups`. Either download the two files:

```bash
mkdir herd && cd herd
curl -fsSLo docker-compose.yml https://raw.githubusercontent.com/janschachtschabel/to-herd-cats-ai-harness/main/docker-compose.yml
curl -fsSLo .env https://raw.githubusercontent.com/janschachtschabel/to-herd-cats-ai-harness/main/.env.example
```

or clone the repository and work in its main folder:

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness
cp .env.example .env
```

Every field in `.env` may stay empty; empty means the default named there. Write
values without quotes. The database password, `HERD_SECRET_KEY` and the internal token
never go into `.env`: `init` generates them on the first start into the volumes
`secrets` and `db-secret`.

### 2. Set DOMAIN

Open `.env` and enter the name of the app:

```
DOMAIN=wiki.my-company.com
```

Only the host name, in lower case: no `https://`, no slash at the end, no port, no IP
address, no name without a dot. A name with umlauts goes in its `xn--` form; `init`
tells you which. The app knows itself as `https://DOMAIN` (sign-in, live editing,
return addresses), so every way below must serve exactly that address over HTTPS.

### 3. Choose how HTTPS reaches the app

#### a) An existing Traefik

Leave `COMPOSE_PROFILES` empty. The container `app` carries Traefik labels (router and
service `herd-app`, rule `Host(DOMAIN)`), which a Traefik with the Docker provider reads.
The stack publishes no port. Three fields match the labels to your Traefik:

| Field | Meaning | Empty |
|---|---|---|
| `TRAEFIK_NETWORK` | the Docker network Traefik reaches the app on; created when missing, shared when it exists | `herd-web` |
| `TRAEFIK_ENTRYPOINT` | the name of Traefik's HTTPS entrypoint | `websecure` |
| `TRAEFIK_CERTRESOLVER` | the name of Traefik's certificate resolver | `letsencrypt` |

Look the names up in your Traefik's configuration. Your Traefik must reach the network
`TRAEFIK_NETWORK` (or run in the host's network, as most hosting providers' Traefik does).

#### b) Caddy with its own certificate (profile `caddy`)

For a server without any proxy. In `.env`:

```
COMPOSE_PROFILES=caddy
```

A Caddy of the stack then fetches a Let's Encrypt certificate for `DOMAIN` by itself
and serves `https://DOMAIN`; HTTP redirects to HTTPS. Let's Encrypt needs:

- the DNS record of `DOMAIN` pointing to this server, and
- ports 80 and 443 reachable from the internet (open them in the firewall).

`HTTP_PORT` and `HTTPS_PORT` (default 80 and 443) are the ports on the server. Change
them only when a router forwards the outside ports 80 and 443 to other ports of this
server; then enter those numbers. The certificates stay in the volume `caddy-data`.
Never use `caddy` while another proxy holds 80 and 443 on the same server: the start
fails at the taken port.

#### c) Your own reverse proxy (profile `port`)

For a server where nginx, Apache or a tunnel already serves HTTPS. In `.env`:

```
COMPOSE_PROFILES=port
```

The app then answers as plain HTTP on `APP_BIND:APP_PORT`, default `127.0.0.1:8080`
(only this server reaches it). `APP_BIND=0.0.0.0` opens it to every network without
HTTPS; avoid that. Sign-in needs HTTPS (secure cookies), except in a browser on the
same machine at `http://localhost`, so your proxy must serve `https://DOMAIN` with a
certificate for that name.

Your proxy must:

- pass WebSocket upgrades (headers `Upgrade` and `Connection`, HTTP/1.1 to the app);
  live editing is a WebSocket on `/collab/`;
- pass `/api/stream` (live updates as Server-Sent Events) unbuffered, with a read
  timeout of at least an hour;
- let request bodies through up to 100 MiB (attachments up to 25 MiB, imports up to
  100 MiB);
- send the `Host` header and `X-Forwarded-For` and `X-Forwarded-Proto`.

The small proxy of the profile keeps your `X-Forwarded-For` and adds the address the
request came from, so the app limits sign-in attempts per visitor, not for everyone at
once. It believes such statements only from the addresses in
`HERD_FORWARDED_ALLOW_IPS` (by default the private networks, which include Docker's).

A minimal nginx example (the `map` belongs in the `http` context, e.g. in a file under
`/etc/nginx/conf.d/`):

```nginx
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 443 ssl;
    http2 on;
    server_name wiki.my-company.com;

    ssl_certificate     /path/to/fullchain.pem;
    ssl_certificate_key /path/to/privkey.pem;

    client_max_body_size 100m;

    # Live updates: unbuffered, long read timeout
    location /api/stream {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        gzip off;
        proxy_read_timeout 1h;
    }

    # Everything else, including the live editor's WebSocket on /collab/
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
```

`http2 on` (nginx 1.25.1 and later) matters: over HTTP/1.1 a browser opens only six
connections per host, and every tab holds one for its live updates. The headers and
timeouts come from [WIKI.md](WIKI.md) and [MESSAGING.md](MESSAGING.md); more on
proxies in [OPERATIONS.md](OPERATIONS.md).

### 4. Start

```bash
docker compose up -d
```

The first start downloads the image and takes a few minutes. Compose reads
`COMPOSE_PROFILES` from `.env` by itself.

### 5. Check

```bash
docker compose ps -a        # init and db-owner: exited (0); db, app, backup: running
docker compose logs init    # what init checked and skipped
docker compose logs app     # start, migrations, the setup code
```

With the profile `caddy`, `caddy` runs as well; with `port`, `port`. Then open
`https://DOMAIN`.

## First sign-in

While nobody exists in the installation, `https://DOMAIN` shows the **setup**
(`/setup`) instead of the sign-in, in German or English. There are two ways to the
first person, the owner with all rights.

**The setup in the browser (recommended).** Leave `ADMIN_EMAIL` and `ADMIN_PASSWORD`
empty.

1. Read the setup code in the log of the container `app`: in a Docker manager at the
   project → container `app` → logs; on the command line with

   ```bash
   docker compose logs app | grep "setup code"
   ```

   The two lines read:

   ```
   setup: Einrichtung offen / setup is open: https://wiki.my-company.com/setup
   setup: Einrichtungscode / setup code: XXXXX-XXXXX-XXXXX-XXXXX
   ```

   Case, spaces and dashes do not count when you type it. Every restart before the
   setup shows the same code.
2. **Language and code:** choose the language, enter the **Setup code**, **Next**.
3. **Organisation and account:** name of the organisation, your name, your email
   address, your password (at least 10 characters, not on the list of leaked
   passwords, without your name, your address or the organisation) and your time zone.
4. **Summary:** check and click **Set up**. The app creates the organisation, you as
   its owner, your personal space and the space "Allgemein" (General), and signs you
   in.

After that the setup is **closed for good**: `/setup` leads to the sign-in, and the
code is no longer valid and appears in no later log. Wrong codes count per sender
address, at most 30 per minute. Whoever has the code can set up the installation, so
finish the setup soon after the first start.

**From `.env` instead.** Fill in both fields; the password in single quotes:

```
ADMIN_EMAIL=owner@my-company.com
ADMIN_PASSWORD='a long password of your own'
```

Without the quotes Compose cuts the password silently: from ` #` on the rest counts as
a comment, and `$` is read as a variable. The password must not contain a `'`; it needs
10 to 200 characters, not on the list of leaked passwords and without words from the
email address. Deploy again (own server: `docker compose up -d`) and sign in. The person
is created only while nobody exists. Afterwards change the password in the app (menu at
the top right → **Profile and settings**), empty `ADMIN_PASSWORD=` again in `.env` and
deploy once more.

**Then: First steps.** After the setup you land on **First steps**: invite people,
sign-in through a provider, second factor, AI connection, backup, demo data, each with
a button to the page that does it. You can skip any card and open them again later
under **Administration** → **First steps**. Further people are created under
**Administration** → **People** → **Add person**. More on the first person and
sign-in: [SIGN-IN.md](SIGN-IN.md).

## Updates

**What `latest` means.** With `HERD_IMAGE_TAG` empty, the stack runs the image
`latest`, the newest release. Every service pulls the image on every deployment
(`pull_policy: always`), so a redeployment brings the newest release. The app migrates
the database at its start by itself.

**How to update:**

1. Back up first:

   ```bash
   docker compose exec backup python -m app.ops backup run
   ```

2. Update:
   - **Docker manager:** redeploy the project.
   - **Own server:** in the project directory

     ```bash
     docker compose pull && docker compose up -d
     ```

   If the registry (GHCR) cannot be reached, the deployment fails and the running app
   stays as it is. Try again later.

**Pin a version.** Enter it in `.env` and deploy again:

```
HERD_IMAGE_TAG=1.4
```

`1.4` follows every `1.4.x`, `1.4.0` stays exactly there. For a newer
version, change the value and deploy again.

**Going back.** Migrations are only expanding from one release to the next, so a
process of the previous version keeps running on the new schema while an update rolls
out. Going back to an older version for good works only with the backup from step 1,
restored into an empty database ([BACKUP.md](BACKUP.md)). An archive of a newer version
cannot be restored into an older one. The steps in their order:
[OPERATIONS.md](OPERATIONS.md#going-back-to-the-previous-version).

When nobody exists yet, the setup opens after an update as before; once there is a
person, it stays closed.

## Backups and restore

The service `backup` backs up the database and the attachments together, daily at
02:30 UTC (`HERD_BACKUP_SCHEDULE`), as a checked archive into the volume
`<project>_backups`, on the server under `/var/lib/docker/volumes/<project>_backups/_data/`.
Each backup is **two files**: the archive `herd-<time>-<version>.tar` and its
description `herd-<time>-<version>.manifest.json`. It keeps the newest of the last 7
days, 4 weeks and 6 months (`HERD_BACKUP_KEEP_*`).

In the app: **Administration** → **Backup** (owners only) lists the backups, backs up
on request (**Back up now**), downloads and uploads archives, checks them and restores
them. On the command line:

```bash
docker compose exec backup python -m app.ops backup run    # back up now
docker compose exec backup python -m app.ops backup list   # the last backups
```

In `backup list` the newest line must say `ok` in the column `state`, and its date
(`started`, UTC) must not be older than a day. This stack brings no alert of its own,
so look now and then.

Two things to do once:

- **Copy the archives off the server** regularly, always both files of each backup. If
  the server is lost, the archives on it are lost too.
- **Keep the key `HERD_SECRET_KEY`** apart from the archives, e.g. in a password
  manager. Without it, stored AI keys and client secrets cannot be read after a restore
  on a new server. Show it with

  ```bash
  docker compose exec app cat /secrets/secret_key
  ```

The archives are not encrypted and hold all content; treat copies accordingly. How to
restore into the running installation or onto a new server, step by step:
[DOCKER-SERVER.md](DOCKER-SERVER.md) and
[BACKUP.md](BACKUP.md).

## The Compose reference variant and Helm

### The Compose reference variant

`deploy/compose/` builds the image from the checkout and is the reference for operators:
offsite copies of the backups with restic, attachments in S3 (`compose.s3.yml`), several
API nodes (`compose.nodes.yml`), separate database roles (`compose.roles.yml`) and text
from PDF and Office attachments, scans included (`compose.convert.yml`; about 5 GiB of
memory more, [WIKI.md](WIKI.md#pdf-and-office-files-the-role-convert)). The search by
meaning is installed in the app (Administration → AI settings → Semantic index; about 1 GB of
free memory, 330 MB of disk). With `compose.nodes.yml`, or without a way to
huggingface.co from the app, fetch its model by command instead: `docker compose
--profile embedding run --rm fetch-embedding-model`, then `HERD_MODEL_DIR=/models` in
`.env` and `docker compose up -d --wait` ([AI.md](AI.md#the-semantic-index)).

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness/deploy/compose
cp .env.example .env          # replace every value, e.g. with `openssl rand -hex 24`
docker compose up -d --build --wait
```

Then open <http://127.0.0.1:8080> and sign in with `HERD_BOOTSTRAP_ADMIN_EMAIL` and
`HERD_BOOTSTRAP_ADMIN_PASSWORD` from `.env`. This variant requires the password, so the
setup in the browser never opens here. It serves plain HTTP for trials; behind a TLS
proxy set `HERD_PUBLIC_URL`, `HERD_FORWARDED_ALLOW_IPS` and `HERD_COOKIE_SECURE=true`.
An update builds the release's sources (`git checkout vX.Y.Z`, then
`docker compose up -d --build --wait`); `docker compose pull` alone brings nothing new.
Everything else: [deploy/compose/README.md](../deploy/compose/README.md).

### Helm (Kubernetes)

The chart under `deploy/helm/to-herd-cats-ai` installs API, worker, the live-editing
process, a migration job and, if wanted, a backup CronJob:

![Cluster: ingress and service in front of the API pods with HPA and PDB, collab, worker, migration job, backup CronJob, PostgreSQL, secrets, network policies and ServiceMonitor](architecture/cluster.svg)

```bash
helm install herd deploy/helm/to-herd-cats-ai \
  --set postgresql.enabled=false \
  --set database.url=postgresql+asyncpg://herd@db.example:5432/herd \
  --set database.existingSecret=herd-db \
  --set secrets.existingSecret=herd-env
```

The first person comes from `HERD_BOOTSTRAP_ADMIN_*` in the Secret, or, without them,
from the setup in the browser, which needs `HERD_SECRET_KEY` (`ai.existingSecret`). The
setup code stands in the log of every API pod (`kubectl logs`, line `setup code`). The
attachments volume needs `ReadWriteMany` for more than one API pod. The semantic
index's model comes from a claim of your own (`embedding.existingClaim`,
[AI.md](AI.md#the-semantic-index)). `convert.docling.enabled=true` adds the pod that
turns PDF and Office attachments into text. Everything else:
[the chart's README](../deploy/helm/to-herd-cats-ai/README.md).

## Troubleshooting

Work in the project's directory on the server (a Docker manager often offers a web
console for it). These commands show most problems:

```bash
docker compose ps -a              # init: exited (0), the others: running
docker compose logs init          # what init checked
docker compose logs --tail 50 app # start, migrations, errors of the app
```

| Problem | Cause and fix |
|---|---|
| The deployment fails at once, `init` exited with code 2 | A value in `.env` is wrong; `docker compose logs init` names it. Docker has already stopped `app`, `db` and `backup`; they stay stopped until the value is fixed and deployed again. No data is lost. |
| `DOMAIN must be a bare host name …` | `DOMAIN` holds an address (`https://…`, a `/` at the end, a port, a space). Enter only the host name. |
| `DOMAIN must be written in lower case …` | Write the name in lower case, as the message suggests; otherwise live editing never connects. |
| `DOMAIN must be a full name with a dot …` or `… not an IP address …` | Enter the full name, e.g. `wiki.my-company.com`. |
| "404 page not found" with the certificate "TRAEFIK DEFAULT CERT" | DNS does not point to the server yet, `DOMAIN` does not match the address you opened, or Traefik's entrypoint or resolver is named differently (set `TRAEFIK_ENTRYPOINT` or `TRAEFIK_CERTRESOLVER`). Traefik's log names the reason: `docker logs $(docker ps -q --filter name=traefik) --tail 40`. |
| No certificate with the profile `caddy` | DNS of `DOMAIN` must point to this server, and ports 80 and 443 must be reachable from outside (firewall, router). `docker compose logs caddy` names the reason. |
| Starting `caddy` or `port` fails because a port is already in use | Another program holds the port. With `caddy`: another proxy holds 80 or 443; use the profile `port` behind it, or Traefik. With `port`: choose another `APP_PORT`. `ss -tlnp` shows who holds which port. |
| The setup asks for a code you cannot find | The code stands in the log of `app` only while nobody exists: `docker compose logs app \| grep "setup code"`. No code in the log means the setup is closed, which is correct once a person exists. `setup.unavailable` with `secret_key_missing` means `init` could not create the key. |
| Sign-in fails right after the installation with `ADMIN_PASSWORD` | The password was probably cut because it stood without single quotes. A new `ADMIN_PASSWORD` no longer helps once the person exists. As long as the installation holds no data, start over with `docker compose down -v` (this deletes **all** data of the project) and `docker compose up -d`. |
| Live editing does not connect | `DOMAIN` must be exactly the name the app is opened under, in lower case. Behind your own proxy: the WebSocket upgrade on `/collab/` does not come through. |
| A Docker manager reports a failed deployment without a clear reason (for example "Docker project not found") | The manager's build log, if it keeps one, names the real cause. `docker compose config -q && echo CONFIG-OK` in the project's directory checks the file. |

More messages of `init` and their fixes: [DOCKER-SERVER.md](DOCKER-SERVER.md).

## Next steps

- Using the app, area by area: [USAGE.md](USAGE.md)
- Every setting with its default: [CONFIGURATION.md](CONFIGURATION.md)
- Operations, proxies, releases and updates: [OPERATIONS.md](OPERATIONS.md)
- Backup and restore in detail: [BACKUP.md](BACKUP.md)
- Sign-in, second factor and OIDC providers: [SIGN-IN.md](SIGN-IN.md)
- Security review and what the operator must provide: [SECURITY.md](SECURITY.md)
