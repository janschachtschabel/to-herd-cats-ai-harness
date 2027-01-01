# Setting up the app for a team

**English** · [Deutsch](de/VERWALTUNG.md)

This guide is for the owner and the administrators of an installation. It walks through
the administration once, in the order a new installation needs it: people, sign-in,
spaces, AI and agents, calendars, Drive and mail, backups, and keeping an eye on things.
Each step names where it is in the interface and links the document with the details.
Installing the app itself is in [Installation](INSTALLATION.md); what people do with the
app is in [Usage](USAGE.md).

- [Who may do what](#who-may-do-what)
- [1. The first person and "First steps"](#1-the-first-person-and-first-steps)
- [2. People and groups](#2-people-and-groups)
- [3. Signing in](#3-signing-in)
- [4. Spaces](#4-spaces)
- [5. AI and agents](#5-ai-and-agents)
- [6. Calendars, Google Drive, mail and Obsidian](#6-calendars-google-drive-mail-and-obsidian)
- [7. Files: PDF, Office and search by meaning](#7-files-pdf-office-and-search-by-meaning)
- [8. Backups and demo data](#8-backups-and-demo-data)
- [9. Keeping an eye on things](#9-keeping-an-eye-on-things)
- [At a glance](#at-a-glance)

![The administration's overview: a card for every page the person may open](images/tour/en/34-administration.webp)

## Who may do what

Every person has one role in the installation:

| Role | What it may |
|---|---|
| **Owner** | everything, also backups, restoring and the demo data; the first person is the owner |
| **Administrator** | the administration except backups: people, teams and groups, sign-in, AI, agents, calendar settings, integrations, audit log |
| **Member** | works in the spaces they belong to and in their own personal space |
| **Guest** | only the spaces they are invited to; connects no calendars, Drive or mailboxes |

In each space a person or group has a role of its own: **Reader**, **Author**,
**Moderator** or **Manager**. The space role decides what someone may do there; the
installation role does not lend rights inside a space, except that administrators can
reach a space they are not a member of by naming it, and that access is in the audit log.

Each space role holds everything of the one above it in this table:

| Space role | What it adds |
|---|---|
| **Reader** | reads pages, tickets and calendars; writes and reacts in the space's channels; opens Drive files through the space's connection |
| **Author** | writes and edits pages (drafts too) and tickets, takes a free ticket, makes and changes events; reads and sends from the team mailbox |
| **Moderator** | publishes others' drafts, puts pages into the trash and restores them, looks after the space's tags and skills; manages channels and deletes others' posts; assigns tickets; makes, imports and archives calendars; connects the space's Drive and team mailbox and switches its intake |
| **Manager** | the space's settings and members: who belongs with which role, the AI policy, the agents' write policy, the review interval |

Members and administrators read every **open** space (such as "Allgemein") as Readers
without being added; guests see only the spaces they belong to. A new person also has a
personal space of their own. Agents get space roles like people, on top of their own
level ([AI-AGENTS.md](AI-AGENTS.md)).

The administration is the entry **Administration** at the bottom of the sidebar. It shows
only the pages the person may open, grouped by theme: people and access, artificial
intelligence, connected services, content and oversight, operation. While you are there, the
sidebar lists these pages; "Back to the app" at its top leads to where you came from.

## 1. The first person and "First steps"

A fresh installation opens the **setup**: the setup code from the start's output, the
organisation's name and your own account ([Signing in](SIGN-IN.md#the-first-person)). Its
last page, **"First steps"**, stays reachable as the first card of the administration. It
lists the steps below and ticks each one once the app sees it done (a second person, a
sign-in provider, your second factor, an AI connection, a backup).

**Protect your own account first:** in the menu at the top right, **Profile and
settings**, set up the second factor (an authenticator app) and keep the recovery codes
([Second factor](SIGN-IN.md#second-factor-totp)).

## 2. People and groups

**Administration → People** lists everyone with role, status and last sign-in.

![Administration → People: the people with their role, their status and their last sign-in](images/tour/en/41-people.webp)

- **"Add person"**: name, e-mail address, a first password and the role. Tell the person
  their password through a separate channel; they change it in their profile.
- **"Edit"** changes name, role or password. In the menu "More actions" beside the person,
  **"Sign out everywhere"** ends their sessions and **"Deactivate"** locks the account
  (their content stays, connections rest).
- **"Awaiting approval"** lists accounts that people created themselves through Google or
  another provider. They cannot enter until an administrator approves them
  ([Self-registration](SIGN-IN.md#self-registration-and-approval)).
- A person who lost their second factor gets it reset in **"Edit"**.
- Each person introduces themselves: picture, name, position and introduction are theirs
  to change under **Profile and settings**, and the page **"People"** shows them to everyone
  but guests ([Your profile](USAGE.md#your-profile)). The audit log notes a changed name
  before and after; of the rest only that it changed.

**Administration → Teams and groups** brings people together.

A **team** is a part of your company, such as "IT" or "Marketing". **"Create team"** does it
in one step: a name, the people, and the space they work in together, with everything a
space has (pages, tickets, channels, calendar). Instead of a new space the team can take one
that exists already, or none for now. You also choose what the team's people may do there.

- Whoever joins the team gets its spaces at once; whoever leaves it loses them. You do both
  on the team's page.
- A team can have several spaces. Its page lists them and creates further ones; for an
  existing space, choose the team in the space's **"Settings"**.
- The page **"Spaces"** and the sidebar show the spaces under their team. The page
  **"People"** shows who belongs to which team and can be narrowed to one.
- If you delete a team, its spaces stay with everything in them. People who had access only
  through the team no longer see them.

A **group** does the same for access alone, such as "Works council" or "Early shift": it can
be a member of a space with one role, but nothing is ordered by it, and the page "People" does
not show who is in it. A group's name can be found by everybody who may add members to a
space. A group becomes a team, and a team a group again, with **"Keep as a team"** in
**"Edit"**; everybody keeps their access.

## 3. Signing in

By default people sign in with e-mail address and password, and each may add a second
factor. **Administration → Sign-in** adds providers:

- **"Add Google"** for signing in with a Google account; the steps at Google are in
  [Setting up Google](GOOGLE.md).
- **"Add another provider"** for any OpenID Connect provider (Microsoft Entra ID,
  Keycloak, Authentik and others) ([Generic provider](SIGN-IN.md#generic-provider)).

For each provider you decide whether people without an account may register themselves,
and only with which e-mail domains. Every such account waits for your approval (step 2).

![Administration → Sign-in: no provider yet; "Add Google" and "Add another provider"](images/tour/en/49-sign-in-providers.webp)

## 4. Spaces

A space holds a team's wiki, tickets, board, calendar, files and channels. "Allgemein"
exists from the start; everyone except guests may create more on the page **All spaces** (sidebar, at
the end of "Spaces"; "Create space"): a **team** space for named members, or an **open** space every member of the
installation may read. Each person also has a personal space ("My space") from the
start, for their own notes and files; besides them only administrators can see it.

On the space's page, **"Members and settings"** shows the members and the space's own settings to
those who manage it:

![A space's members and settings: the members with their roles, adding one, the space's tags, the ticket statuses and the space's Google Drive](images/tour/en/42-space-settings.webp)

- **Members**: add people or groups with a role, change or remove them. The app asks
  before it removes someone, before it makes someone Manager and before you lower your
  own role.
- **"Settings"**:
  - the **AI policy**: whether AI may read this space at all ("No AI"), only through
    connections at chosen data locations, or through any connection
    ([AI policy](AI.md#ai-policy-per-space-and-ai-lock));
  - what **agents** may write here: directly, or only as proposals someone accepts;
  - the **review interval** for pages: after how long a page counts as outdated and its
    author is reminded.
- **Tags** of the space and the **ticket statuses** (the board's columns; the category of
  each decides what counts as open, in progress or done).
- For team and open spaces: the space's **Google Drive** connection and its **team
  mailboxes** (step 6).

Every member sees the space's AI policy, agents' write policy and review interval, so
nobody has to guess what AI may read there.

Every space offers **whiteboards** for collecting ideas; "Administration → Whiteboards" switches
them off for everybody ([Whiteboards](WHITEBOARDS.md#for-the-administration)).

## 5. AI and agents

The app works without AI: wiki, tickets, messages, calendar and search all run without it.
To use AI:

1. **Administration → AI settings → Connections**: "Set up connection" with the provider's address
   and key (OpenAI, any OpenAI-compatible service, or a local one), its **data location**
   (where the provider processes the data) and, if you like, its prices. Fetch the models.
   The key is stored encrypted, or named as an environment variable
   ([Keys](AI.md#keys)).
2. **Assignments**: choose a model as the organisation's standard, and if needed others per
   group or person. Only people with an assigned model use AI at all
   ([Who uses which model](AI.md#who-uses-which-model-apiaiassignments-aimanage)).
3. **Usage and limits**: a limit per day for the organisation, a person or an agent
   ([Budgets](AI.md#budgets-apiaibudgets-aimanage)), and what was spent.
4. **Administration → AI chat**: the chat everyone with a model may use without an
   agent is on from the start; switch it off here, or set per area whether it reads, changes after asking or changes right away
   ([AI chat](CHAT.md#for-the-administration)). What AI must not see you lock there and then:
   a space, a page with all below it, a file ([Keeping knowledge from
   AI](CHAT.md#keeping-knowledge-from-ai)).
5. **Administration → Agents**: "Create agent" asks for name, description and status;
   the agent's page then holds everything else: instructions, the **knowledge areas** it
   sees (also whether it reads the open spaces), its level of autonomy (read, propose,
   write) and tools, its skills, when it works, and the model ([Setting an agent
   up](AI-AGENTS.md#setting-an-agent-up)). An agent becomes a member of
   spaces like a person, with a space role. Write tools that leave the house
   (inviting outside people, calling an external server) always wait for a person's
   release, and so does sending mail, unless a mailbox's owner allows it without one
   ([Levels and tool grants](AI-AGENTS.md#levels-and-tool-grants)). "Works on its own", off at
   first, lets an agent use its level without asking each time; read [the
   risk](AI-AGENTS.md#agents-that-work-on-their-own) before you switch it on.
   In a space's menu, "Have AI keep it …" sets up an agent for its wiki; you must be a member
   of that space ([AI care](WIKI-CARE.md)).
6. **Administration → Skills**: instructions agents can use. **"From library …"** offers
   40 ready-made skills (meeting notes, reviews, research and more) to adopt as they are.
7. **MCP** (if you use it), in the AI pages of the administration: access for Claude Code,
   Codex and other clients, external servers whose tools agents may call, and connectors
   ([MCP](MCP.md)). A switch of its own, off at first, lets people [give agents
   work](MCP.md#giving-agents-work) from such a client; this uses AI budget.

![Administration → AI settings: a connection with its data location and its models](images/tour/en/36-ai-connections.webp)

![Administration: the AI chat with its switch and what it may do in each area](images/tour/en/65-ai-chat-settings.webp)

What a release looks like for the person who asked the agent:

![An agent asks first: the release card in the conversation with "Release" and "Reject"](images/tour/en/46-agent-release.webp)

## 6. Calendars, Google Drive, mail and Obsidian

Each of these starts switched off, because data leaves the house with them.

- **Administration → Calendar settings**: "Connect one's own calendars" (Google Calendar
  and CalDAV servers such as Nextcloud) and "Feeds for other calendar apps". For Google
  Calendar add a Google app there ([Calendar](CALENDAR.md#for-administration-setting-up-a-google-app)).
- **Administration → Integrations**: the switches "Google Drive" and "Email", the Google
  apps for Drive and for Gmail, and the overviews of all connections and mailboxes
  ([Drive](DRIVE.md#for-the-administration), [Mail](MAIL.md#for-the-administration)).
  Mailboxes over IMAP and SMTP need no Google app.
- **"Obsidian"** on the same page: lets people connect a folder of their Obsidian vault with
  a space. Switching it off ends every connection for good; the notes stay on both sides
  ([Obsidian](OBSIDIAN.md#for-the-administration)).

All Google parts can share one project and one client at Google; how to set it up, and
what Google's review of Drive and Gmail access means for you, is in
[Setting up Google](GOOGLE.md).

The administration sees connections with their state, never their contents: no event
titles of personal calendars, no file names, no mail.

![Administration → Integrations: the switches for Drive and mail, the Google apps and the connections](images/tour/en/35-integrations.webp)

## 7. Files: PDF, Office and search by meaning

The text of attached PDF, Word, Excel and PowerPoint files is read and searchable without
any setting. Two parts are off at first. Whoever runs the installation switches on the
first; the second you usually install in the interface:

- **Scans and the tables of PDFs** need text recognition and more memory, in an extra
  container, the role `convert`
  ([PDF and Office files](WIKI.md#pdf-and-office-files-the-role-convert)). Without it a
  scanned PDF stays a plain download, and a PDF's table is read as lines of text.
- **Search by meaning** needs a local model (313 MB). Install it under
  **Administration → AI settings → Semantic index** with "Install model": the page says before what
  is fetched from huggingface.co and whether the server has the memory (about 1 GB
  free), and shows the progress; the index then builds itself. With it, the search also
  finds pages, tickets and files that say the same in other words
  ([The semantic index](AI.md#the-semantic-index)). The page also shows how far the index
  is; "Rebuild index" builds a new one beside the one in use. In an installation of
  several processes operations fetches the model instead, and the page says so.

Neither sends your content to an outside service: both run on your own server.

## 8. Backups and demo data

**Administration → Backup** (owners only):

![Administration → Backup: the backup plan, the backups, the archives and the demo data](images/tour/en/47-backup.webp)

- The **plan** comes from the installation's settings: by default every day at 02:30 UTC,
  keeping 7 daily, 4 weekly and 6 monthly archives. A copy elsewhere (offsite) is set up by
  whoever runs the installation ([Schedule, retention, offsite](BACKUP.md#schedule-retention-offsite)).
- **"Back up now"** makes an archive at once; **"Download"** fetches one. Keep one outside
  the server now and then, together with the installation's key: without the key, the
  stored secrets of an archive cannot be read again.
- **"Copies in Google Drive"** copies every new backup, encrypted, into a Google account by
  itself. Keep its recovery key away from the server
  ([Copies in Google Drive](BACKUP.md#copies-in-google-drive)).
- **"Upload archive"** and restoring replace everything in the installation with the
  archive's state; the app makes a backup of the current state first
  ([In the administration](BACKUP.md#in-the-administration)).
- **Demo data** fills a test installation with a small company: six people and the
  teams "Team North" and "Customer Service". Leave it out on an installation with real data ([Demo data](BACKUP.md#demo-data)).

## 9. Keeping an eye on things

- **Administration → Audit log**: who changed what and when, newest first, filtered by
  person and action. Contents (messages, page text, mail) are never in it, only what was
  done and the ids.

  ![Administration → Audit log: time, person, action, what it concerns and the details](images/tour/en/48-audit.webp)

- **Administration → Direct message inspection**: an administrator may read a direct
  conversation for 60 minutes, only with a reason; every inspection is written to the audit
  log with its reason, and the people in it see that and when it happened ([Inspection](MESSAGING.md#inspection-of-direct-messages)).
- **Administration → System**: the version and the installation's settings as this
  process reads them; secrets show only whether they are set
  ([Configuration](CONFIGURATION.md)).
- Notifications in **Activity** tell the right people when a connection needs them: a
  calendar or Drive account to connect again, a mailbox that stopped, a calendar
  subscription that keeps failing.

## At a glance

| Task | Where | Who |
|---|---|---|
| Add people, approve self-registrations | Administration → People | administrators |
| Teams and groups | Administration → Teams and groups | administrators |
| Sign-in through Google or another provider | Administration → Sign-in | administrators |
| Create a space, add members, AI policy | "All spaces" in the sidebar, the space's "Members and settings" | everyone except guests / the space's managers |
| AI connection, models, budgets | Administration → AI settings | administrators |
| Agents and skills | Administration → Agents, Skills | administrators |
| AI chat and whiteboards on or off | Administration → AI chat, Whiteboards | administrators |
| Tags for the whole organisation | Administration → Tags | administrators |
| Calendar sync and feeds | Administration → Calendar settings | administrators |
| Drive, mail and Obsidian | Administration → Integrations | administrators |
| Search by meaning | Administration → AI settings → Semantic index (with `HERD_MODEL_DIR` set: the installation's settings) | administrators |
| Scans and PDF tables (role `convert`) | the installation's settings | operations |
| Backups, restore, demo data | Administration → Backup | owners |
| Read direct messages, for a stated reason and logged | Administration → Direct message inspection | administrators |
| Audit log, system | Administration → Audit log, System | administrators |
