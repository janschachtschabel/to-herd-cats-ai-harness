# to-herd-cats-ai

**English** · [Deutsch](README.de.md)

**One place for what a small team knows and does, with AI agents as colleagues.**
to-herd-cats-ai is a work system you run yourself, for a single person or a
small team: a wiki, tickets and boards, channels and direct messages, a calendar, your
mailboxes and Google Drive, all in shared spaces under one set of rights. AI agents work
in the same spaces as the people, with the same rights and with your release before
anything leaves the house. It runs on one server with Docker, in English and German.

![The board of the space "Team North" from the demo data: tickets in the columns New, In progress, Blocked and In review](docs/images/tour/en/15-board.webp)

The app at a glance: [`docs/FEATURES.md`](docs/FEATURES.md); every view in 49 pictures:
[`docs/TOUR.md`](docs/TOUR.md). The documents are also a website:
[janschachtschabel.github.io/to-herd-cats-ai-harness](https://janschachtschabel.github.io/to-herd-cats-ai-harness/).

## What it does

### Knowledge in a wiki

Every space has a wiki: pages in a tree, written in Markdown or edited together live,
with versions, a trash, tags and a discussion per page. Attached files become text the
search can find: text, Markdown, CSV and HTML always, **PDF, Word, Excel and PowerPoint**
with the optional conversion role (Docling, with OCR for scans, on your own server). A
file from Google Drive can be taken over as a page or copied as an attachment.

![A page in the wiki of "Team North" with the page tree, a linked ticket, Drive files and attachments](docs/images/tour/en/08-page.webp)

### Tickets, boards and sprints

Epics, stories, tasks and bugs with keys such as `HC-12`, statuses per space, a board
you move cards on, sprints with a backlog, a daily view of who changed what since the
last working day, and "my board" across all spaces. A ticket has its own thread;
nothing about a ticket is ever posted into a channel.

### Messages, a calendar, mail and Drive

- **Channels and direct messages** with threads, mentions, reactions and live delivery;
  every page and ticket has its discussion.
- **A calendar per space** with recurring events, invitations and answers, free and busy
  times, reminders, `.ics` import and export, feeds and subscriptions, and two-way sync
  with Google Calendar or any CalDAV server (Nextcloud, iCloud, Radicale …).
- **Your own mailboxes** over IMAP and SMTP or Gmail: read, search, write and answer in
  the app; a team mailbox can turn incoming mail into tickets. Nothing of a mail is
  copied, the app asks the mailbox each time.
- **Google Drive** files and folders linked to pages, tickets and spaces, searchable from
  the app, without copying them.

![A ticket the mail intake made from a customer's mail, with the original under "From e-mail"](docs/images/tour/en/27-ticket-from-mail.webp)

### One search

Ctrl+K searches pages, tickets, messages, converted files and mail taken over, only
within what you may read. With the optional local search model (no cloud) a question in
your own words also finds what says it differently.

### AI agents as colleagues

- **Any language model with the OpenAI protocol:** OpenAI, a provider in the EU, or a
  model on your own machine with Ollama or LM Studio. The administration decides who
  uses which model; people without AI work as before.
- **Agents** are members of spaces like people. You mention them in a channel, assign
  them a ticket or hand a thread over. Each has a level (read, propose, write) and a list
  of tools: 38, from reading pages and tickets to writing calendar events and mail
  drafts. Sending a mail, inviting outsiders and calling outside tools always wait for
  the release of the person who asked.
- **Skills** (instructions in the SKILL.md format) and a **library of 40 ready skills**,
  memory pages per agent and space, and personal agents for each person.
- **Automations:** one-off and recurring tasks, heartbeats and rules on events, with
  budgets per organisation, person and agent.
- **The AI policy per space** decides which data may go to which kind of provider
  (external, EU, local); single pages and files can be locked for AI.
- **MCP:** Claude Code, Codex and other clients use the app's tools with an access token,
  and agents use the tools of outside MCP servers (GitHub, GitLab and others).

![The agent Hilda: her autonomy level and, below, each tool with what it may do](docs/images/tour/en/32-agent.webp)

### Running it

A setup wizard in the browser for the first person; roles for owners, administrators,
members and guests and per space; sign-in with password, optional second factor and
Google or any OIDC provider; backups with schedule, offsite copies and restore from the
administration; demo data to try it out; an audit log; Docker Compose, a Hostinger VPS
or Kubernetes (Helm). Light and dark, usable on a phone.

![The administration's overview: a card for each area a person may open](docs/images/tour/en/34-administration.webp)

## Try it on your computer

You need Docker with Compose, 4 GB of memory (2 GB will do) and a few GB of disk. The
image is built from this repository:

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness/deploy/compose
cp .env.example .env        # replace every value, e.g. with `openssl rand -hex 24`
cp ai.env.example ai.env    # set HERD_SECRET_KEY, e.g. with `openssl rand -hex 32`
docker compose up -d --build --wait
```

Open <http://127.0.0.1:8080> and sign in with `HERD_BOOTSTRAP_ADMIN_EMAIL` and
`HERD_BOOTSTRAP_ADMIN_PASSWORD` from `.env`. Then load the demo data under
**Administration → Backup** and connect a language model. Step by step, with a model on
the same computer: [Trying it on your own computer](docs/INSTALLATION.md#trying-it-on-your-own-computer).

## Install on a server

| Path | Suits | Guide |
|---|---|---|
| **Hostinger VPS** | the simplest start: enter a domain, then set up in the browser, no command line | [`docs/HOSTINGER.md`](docs/HOSTINGER.md) |
| **Docker Compose** | a server of your own with Docker | [`docs/INSTALLATION.md`](docs/INSTALLATION.md#your-own-server-with-docker) |
| **Helm** | a Kubernetes cluster | [Chart README](deploy/helm/to-herd-cats-ai/README.md) |

Which path suits you and what each needs: [`docs/INSTALLATION.md`](docs/INSTALLATION.md).
Every setting with its default: [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md).

## First steps

1. **The first person.** A fresh installation opens the **setup** in the browser: the
   setup code from the start's output, the organisation's name and your own account. You
   are the owner. Once someone exists the setup is closed for good, and its address
   answers "not found" ([`docs/SIGN-IN.md`](docs/SIGN-IN.md#the-first-person)).
2. **Your profile.** Everyone sets their own language, time zone, password, second
   factor, sessions, linked sign-in accounts, calendars, Drive, mailboxes and access
   tokens under **Profile and settings** (menu at the top right). Name, e-mail address
   and role are set by an administrator.
3. **More people and their roles.** Under **Administration → People** you add colleagues
   with a role in the installation (**Administrator**, **Member** or **Guest**); in each
   space they get a role of their own (**Reader**, **Author**, **Moderator** or
   **Manager**). What each may do: [Who may do what](docs/ADMINISTRATION.md#who-may-do-what).
4. **A language model.** Under **Administration → AI** you set up a connection, fetch its
   models and choose one as "Organisation standard". OpenAI with `gpt-6-luna`, Ollama
   and LM Studio step by step: [Connecting a language model](docs/AI.md#connecting-a-language-model).
5. **Demo data** (only for trying it out): **Administration → Backup → Demo data** makes
   three example people and the space "Team North" with pages, tickets, messages and a
   calendar ([`docs/BACKUP.md`](docs/BACKUP.md#demo-data)).

The whole setup for a team, area by area with pictures:
[`docs/ADMINISTRATION.md`](docs/ADMINISTRATION.md); a tour for everyone who uses the app:
[`docs/USAGE.md`](docs/USAGE.md).

## Releases

**1.1.0** is the first published release, as the image
`ghcr.io/janschachtschabel/to-herd-cats-ai:1.1.0` (also `1.1` and `latest`): what it
contains and its known limits in [`docs/RELEASE-1.1.0.md`](docs/RELEASE-1.1.0.md)
(German). The conversion of PDF and Office files and the search by meaning came after
it and are on `main`, so far only in an image you build yourself; they are collected in
[`docs/RELEASE-NEXT.md`](docs/RELEASE-NEXT.md) (German) until the next release.
Calendars, Drive and Gmail are proven against stand-ins for Google; a check against real
Google accounts is still open.

## Documentation

- **Start:** [at a glance](docs/FEATURES.md), [the tour in pictures](docs/TOUR.md),
  [using the app](docs/USAGE.md), [installation](docs/INSTALLATION.md),
  [Hostinger](docs/HOSTINGER.md), [setting up for a team](docs/ADMINISTRATION.md).
- **Using it:** [wiki](docs/WIKI.md), [messaging](docs/MESSAGING.md),
  [tickets](docs/TICKETS.md), [calendar](docs/CALENDAR.md), [Google Drive](docs/DRIVE.md),
  [mail](docs/MAIL.md), [AI connections](docs/AI.md), [agents and automations](docs/AI-AGENTS.md),
  [MCP](docs/MCP.md).
- **Operating it:** [sign-in](docs/SIGN-IN.md), [Google](docs/GOOGLE.md),
  [configuration](docs/CONFIGURATION.md), [operations and updates](docs/OPERATIONS.md),
  [backup and restore](docs/BACKUP.md), [security](docs/SECURITY.md),
  [architecture](docs/architecture/README.md), [development](docs/DEVELOPMENT.md).
- **More:** the [fact sheet](docs/STECKBRIEF.md) with measured resources (German), the
  [Compose reference](deploy/compose/README.md), the demos per milestone in
  [`docs/demo/`](docs/demo/) (German) and the
  [specification](docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md) (German).

## Architecture

A modular monolith on PostgreSQL: one image runs the API, the worker (outbox, agent
runs, schedules, sync and mail intake) and the live editor, as one process or as
separate roles. Everything that goes out passes one guard.

![Overview: browser and reverse proxy in front of the API; API, worker and collab with PostgreSQL, files and backups; model providers, MCP, Google, IMAP/SMTP and OIDC only through the egress guard](docs/architecture/overview.svg)

In the code: router → service → repository; events go through the outbox to the
worker's handlers and through NOTIFY and SSE into the browser; only `app/runtime/`
talks to Pydantic AI.

![Layers: router, service, repository and PostgreSQL; outbox, worker handlers, NOTIFY and SSE back to the browser; the run loop calls models only through app/runtime/](docs/architecture/layers.svg)

Drive, mail, calendar and MCP: what lies with us and what stays with the provider.

![Integrations: Drive files and mails stay with the provider and are asked on every request, only links and what was taken over are stored; calendars are mirrored; MCP results are in the journal](docs/architecture/integrations.svg)

All seven diagrams and how they are made: [`docs/architecture/README.md`](docs/architecture/README.md).

## Development

Python 3.13 with FastAPI and SQLAlchemy, React 19 with TypeScript, a Node process for
live editing. Running it from a checkout, the demo data, trying AI without a provider and
every check command: [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md). Rules for
contributions: [`CLAUDE.md`](CLAUDE.md).

## Licence

Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

The bundled skill library (`backend/app/skill_library/`) is derived from
[knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) by
Anthropic, pinned to one commit, also under Apache-2.0. Every file is changed and names
its source at its end; the list with source paths is in
[`backend/app/skill_library/NOTICE`](backend/app/skill_library/NOTICE).
