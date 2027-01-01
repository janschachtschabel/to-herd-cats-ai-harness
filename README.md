# To Herd Cats

**English** · [Deutsch](README.de.md)

**One place for what a small team knows and does, with AI agents as colleagues.**
A work system you run yourself, for a single person or a small team: a wiki, tickets and
boards, chat, a calendar, your mailboxes and Google Drive, all in shared spaces under one
set of rights. AI agents work in the same spaces as the people, with the same rights,
and, unless you allow otherwise, ask before anything leaves the house. In English and German, light and dark, on the
desktop and on the phone.

![The board of the space "Team North" from the demo data: tickets in the columns from New to Done and Discarded](docs/images/tour/en/15-board.webp)

## Features

### Knowledge and documents

- A **wiki** in every space: pages in a tree, written together in a visual editor or in
  Markdown, with versions, a trash, tags and a discussion per page.
- **Order without effort**: drag pages to their place in the tree, start from a template,
  make any page a template, and watch a page to hear when it changes.
- **Attachments become searchable text**: PDF, Word, Excel, PowerPoint, text,
  Markdown, CSV and HTML; scans too with the optional conversion service on your own
  server. A converted file can become a page of its own.
- **Works with Obsidian**: bring a whole vault in, take a space along as a vault, or keep a
  folder of your vault and a space in step, both ways, with the plugin that comes with it.
- **Import and export** of whole spaces as Markdown or in the Open Knowledge Format (OKF),
  which other AI tools read; review reminders for pages that
  should stay up to date.

![A page in the wiki of "Team North" with the page tree, a linked ticket, Drive files and attachments](docs/images/tour/en/08-page.webp)

### Tasks and projects

- **Tickets** as epics, stories, tasks and bugs, with keys such as `HC-12`, statuses per
  space, people assigned, tags, due dates and a thread per ticket.
- A **board** to move and order cards on by hand; a ticket opens beside it, so the board
  stays in view. **Sprints** with a backlog, a **daily view** of what
  changed since the last working day and **my board** across all spaces.
- **Whiteboards** for collecting ideas together: sticky notes, pictures, frames and
  arrows, changed live by several people at once, with voting and a presentation frame by
  frame; agents read them and suggest notes
  ([Whiteboards](docs/WHITEBOARDS.md)).

![A ticket opened beside the board, with its fields and its thread; the board stays in view](docs/images/tour/en/59-ticket-beside-board.webp)

### Communication

- **Channels and direct messages** with threads, mentions, reactions and live delivery;
  every page and ticket has its own discussion.
- An **activity view** with everything that concerns you: mentions, invitations,
  answers, reminders.

### Calendar

- A **calendar per space** and your own: recurring events, invitations with answers,
  free and busy times, finding a time for several people, reminders.
- **`.ics` import and export**, feeds for other calendar apps, subscriptions to outside
  calendars, and **two-way sync** with Google Calendar or a CalDAV server (Nextcloud,
  iCloud, Radicale …).

### Mail and Google Drive

- **Your mailboxes** over IMAP and SMTP or Gmail: read, search, write and answer in the
  app. A **team mailbox** turns incoming mail into tickets; any mail can become a ticket
  or a message in a thread.
- **Google Drive**: link files and folders to pages, tickets and spaces, search them
  from the app, take a document over as a page.

![A ticket the mail intake made from a customer's mail, with the original under "From e-mail"](docs/images/tour/en/27-ticket-from-mail.webp)

### Search and quick access

- **One search** (Ctrl+K) over pages, tickets, messages, converted files and mail taken
  over, always only within what you may read. With the optional local search model a
  question in your own words also finds what says it differently.
- **At the top of every page**: the search, "New" for a ticket, page, event, message or
  whiteboard, and a star with what you saved and what you opened last.

### AI agents as colleagues

- **Any language model with the OpenAI protocol**: OpenAI, a provider in the EU, or a
  model on your own computer with Ollama or LM Studio. The administration decides who
  may use which model; people without AI keep working as before.
- **An AI chat for everyone**: ask about the knowledge, documents, tickets, calendars and
  mail without setting anything up, and get Word and Excel files made. What it may do is set per area; spaces, pages and files
  can be locked for AI ([AI chat](docs/CHAT.md)).
- **Agents are members of spaces** like people: mention them in a channel, assign them
  a ticket or hand a conversation over. They read and write pages, tickets, messages,
  calendar events and mail drafts, each step within the rights of the person who asked.
- **You keep control**: each agent has a level (read, propose, write) and an allowed
  list of tools; inviting outsiders and calling outside tools that change something always
  wait for your release, and so does sending a mail, unless you allow it for your mailbox. Each space decides which data may go to which kind of provider,
  and single pages and files can be locked for AI.
- **Skills and memory**: instructions in the SKILL.md format, a library of 40 ready
  skills, memory pages per agent and space, and a personal agent for each person.
- **Automatic tasks**: one-off and recurring tasks for agents, rules on events, with budgets
  per organisation, person and agent. With a switch of its own, an agent
  [works by itself](docs/AI-AGENTS.md#agents-that-work-on-their-own) and does not ask each time.
- **A wiki that AI keeps**: put sources into a space, and an agent writes linked pages from
  them or suggests them, and checks the wiki every week ([AI care](docs/WIKI-CARE.md)).
- **MCP** both ways: Claude Code, Codex and other clients use the app with an access
  token, and agents use the tools of outside MCP servers such as GitHub or GitLab.

![The agent Hilda: instructions, knowledge areas, skills, autonomy level and how many tools it may use](docs/images/tour/en/32-agent.webp)

![The AI chat: an answer that names its page, and an Excel file made on request](docs/images/tour/en/62-ai-chat.webp)

### People and their own space

- **Profiles**: everyone introduces themselves to the team with a picture, name, position
  and a few sentences; the page "People" lists everybody, and a click on the name at a
  message leads to the profile.
- **A space of your own**: each person has "My space" for notes, pages and files. Only
  they and the administrators can see it.
- **All files of a space in one list**, newest first, with a search by name; new files are
  added right there.

![Ben's profile as the team sees it: name, position and introduction](docs/images/tour/en/52-team-profile.webp)

### Security and operation

- **Roles** in the installation (owner, administrator, member, guest) and in each space
  (reader, author, moderator, manager); personal, team and open spaces.
- **Teams** such as "IT" or "Marketing": people and their space made in one step.
- **Sign-in** with a password, an optional second factor, Google or any OIDC provider;
  self-registration only with an administrator's approval.
- **Backups** on a schedule, encrypted copies in Google Drive or at another place, restore from the administration; an
  **audit log**; **demo data** to try everything out.

![The administration's overview: a card for each area a person may open](docs/images/tour/en/34-administration.webp)

Every view in 65 pictures: [the tour](docs/TOUR.md); the app at a glance:
[`docs/FEATURES.md`](docs/FEATURES.md).

## Installation

### Try it on your computer

You need Docker with Compose, at least 2 GB of memory, better 4 GB, and a few GB of disk:

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness/deploy/compose
cp .env.example .env        # replace every value, e.g. with `openssl rand -hex 24`
cp ai.env.example ai.env    # set HERD_SECRET_KEY, e.g. with `openssl rand -hex 32`
docker compose up -d --build --wait
```

Open <http://127.0.0.1:8080> and sign in with `HERD_BOOTSTRAP_ADMIN_EMAIL` and
`HERD_BOOTSTRAP_ADMIN_PASSWORD` from `.env`. Step by step:
[Trying it on your own computer](docs/INSTALLATION.md#trying-it-on-your-own-computer).

### On a server

| Way | Suits | Guide |
|---|---|---|
| **A server with Docker** | the simplest start: the ready image, a domain, the setup in the browser | [`docs/DOCKER-SERVER.md`](docs/DOCKER-SERVER.md) |
| **Docker Compose, built yourself** | your own image, several nodes, backups off site | [`docs/INSTALLATION.md`](docs/INSTALLATION.md#your-own-server-with-docker) |
| **Kubernetes (Helm)** | a cluster | [Chart README](deploy/helm/to-herd-cats-ai/README.md) |

Which way suits you: [`docs/INSTALLATION.md`](docs/INSTALLATION.md); every setting:
[`docs/CONFIGURATION.md`](docs/CONFIGURATION.md).

## First setup

### The first administrator

A fresh installation opens the **setup** in the browser. Enter the setup code from the
start's output (the log of the container `app`), the organisation's name and your own
account: you are the owner. Once someone exists, the setup is closed for good and its
address answers "not found" ([The first person](docs/SIGN-IN.md#the-first-person)).

![The setup: the language and the setup code from the start's output](docs/images/tour/en/01-setup-code.webp)

### More people and their roles

Under **Administration → People** you add colleagues and give each a role in the
installation:

| Role | May |
|---|---|
| **Administrator** | everything but backups and demo data: people, spaces, AI, sign-in, integrations |
| **Member** | work in the spaces they belong to, read open spaces, make spaces of their own |
| **Guest** | only the spaces they are invited to |

In each space a person also gets a role of their own: **Reader** reads and chats,
**Author** writes pages and tickets, **Moderator** publishes and organises, **Manager**
manages the space and its members. Details: [Who may do what](docs/ADMINISTRATION.md#who-may-do-what).

### Each person's profile

Everyone sets up their own profile under **Profile and settings** (menu at the top
right): at the top the picture, name, position and introduction the team sees, below that
language, time zone, password and second factor, sessions, linked sign-in accounts,
calendars, Drive, mailboxes and access tokens. The e-mail address and role are set by an
administrator ([Your profile](docs/USAGE.md#your-profile)).

### A language model

Under **Administration → AI settings** you set up a connection, fetch its models and choose one
as "Organisation standard". OpenAI with `gpt-6-luna`, or Ollama and LM Studio on your
own computer, step by step: [Connecting a language model](docs/AI.md#connecting-a-language-model).

### Demo data

To try everything out, **Administration → Backup → Demo data** makes a small
example company: six people and two teams with pages, tickets, messages and a calendar
([Demo data](docs/BACKUP.md#demo-data)).

The whole setup for a team, area by area with pictures: [Setting up for a team](docs/ADMINISTRATION.md).

## Documentation

The documents are also a website:
[janschachtschabel.github.io/to-herd-cats-ai-harness](https://janschachtschabel.github.io/to-herd-cats-ai-harness/).

- **Using it:** [using the app](docs/USAGE.md), [wiki](docs/WIKI.md), [Obsidian](docs/OBSIDIAN.md),
  [Open Knowledge Format](docs/OKF.md), [a wiki AI keeps](docs/WIKI-CARE.md),
  [messaging](docs/MESSAGING.md), [tickets](docs/TICKETS.md),
  [whiteboards](docs/WHITEBOARDS.md), [calendar](docs/CALENDAR.md),
  [Google Drive](docs/DRIVE.md), [mail](docs/MAIL.md), [AI connections](docs/AI.md),
  [AI chat](docs/CHAT.md), [agents and automations](docs/AI-AGENTS.md), [MCP](docs/MCP.md).
- **Running it:** [installation](docs/INSTALLATION.md), [a server with Docker](docs/DOCKER-SERVER.md),
  [setting up for a team](docs/ADMINISTRATION.md), [sign-in](docs/SIGN-IN.md),
  [Google](docs/GOOGLE.md), [configuration](docs/CONFIGURATION.md),
  [operations, releases and updates](docs/OPERATIONS.md), [backup and restore](docs/BACKUP.md),
  [security](docs/SECURITY.md).
- **Building it:** [development and architecture](docs/DEVELOPMENT.md).

## Licence

Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). The bundled skill library
is derived from [knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins)
by Anthropic, also under Apache-2.0; every file names its source
([`backend/app/skill_library/NOTICE`](backend/app/skill_library/NOTICE)).
