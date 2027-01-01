# A tour in pictures

**English** · [Deutsch](de/RUNDGANG.md)

This tour shows the app as it looks after a fresh installation: the owner sets it up in
the browser, loads the demo data and connects a team mailbox and Google Drive. Then
Anna, a moderator of the space "Team North", and the owner Olga walk through the views.
Every picture was taken by a script against the real app, so it shows what you get.
What each part does in detail is in [the guide for people](USAGE.md) and the documents
it links.

The pictures in German are in the [German tour](de/RUNDGANG.md).

- [Setting up](#setting-up)
- [Getting around](#getting-around)
- [The wiki](#the-wiki)
- [Messages](#messages)
- [Tickets, boards and sprints](#tickets-boards-and-sprints)
- [Whiteboards](#whiteboards)
- [The calendar](#the-calendar)
- [Search and e-mail](#search-and-e-mail)
- [Automatic tasks, profile and access tokens](#automatic-tasks-profile-and-access-tokens)
- [The AI chat](#the-ai-chat)
- [Agents and administration](#agents-and-administration)
- [Dark mode and the phone](#dark-mode-and-the-phone)
- [How the pictures are made](#how-the-pictures-are-made)

## Setting up

A fresh installation opens the setup wizard at `/setup`. You choose the language and
enter the setup code, which the app prints in its log when it starts
([Signing in](SIGN-IN.md#the-first-person)).

![The setup wizard's first step: the language (Deutsch or English) and the setup code](images/tour/en/01-setup-code.webp)

Next come the organisation and the first account. The password follows the app's
rules; the time zone defaults to the browser's.

![The second step: name of the organisation, your name, email address, password and time zone](images/tour/en/02-setup-account.webp)

After the setup, "First steps" lists what makes the installation ready for a team:
inviting people, sign-in through a provider, a second factor, an AI connection, a
backup and the demo data. Each card links its page and its document.

![The page "First steps" with one card per step, each marked open or done](images/tour/en/03-first-steps.webp)

The demo data are loaded under Administration → Backup. The dialog says what is made
and that a backup comes first, so you can go back.

![The dialog "Load demo data": what is made, what counts as a fresh installation and the password of the demo people](images/tour/en/04-demo-dialog.webp)

Once loaded, the section names the backup made before and the six demo people.

![The backup page after loading: the backup before it, the archive list and the section "Demo data"](images/tour/en/05-demo-loaded.webp)

## Getting around

The header is there on every page: the search, "New" and the star. The star holds what you
saved for yourself and what you opened last ([Using the app](USAGE.md)).

![The star in the header opened: a saved page and ticket, and below them what was opened last](images/tour/en/58-quick-access.webp)

## The wiki

Spaces hold pages, tickets, channels and calendars. Open spaces are readable by
everyone, team spaces only by their members, and everyone has a personal space
([Wiki](WIKI.md)).

![The list of spaces by team: Customer Service, Team North, Allgemein as an open space and the personal space](images/tour/en/06-spaces.webp)

![The wiki of Team North with its page tree: the handbook and the project, each with its pages below](images/tour/en/07-space-wiki.webp)

A page shows its text, the tickets linked to it, Drive files and attachments.

![The page "Leave" with a linked bug ticket and the sections for Drive files and attachments](images/tour/en/08-page.webp)

Attached CSV, text and HTML files are turned into Markdown by the worker. The preview
shows that text as a page would, and "Create as page" makes a draft from it
([Wiki](WIKI.md#attachments-as-markdown-since-m5-rest)).

![The preview of the attached file leave-plan.csv: its rows as a table](images/tour/en/40-attachment-preview.webp)

A PDF, Word, Excel or PowerPoint file becomes text too, and the search finds it by its
words; scans need the optional conversion with text recognition
([Wiki](WIKI.md#pdf-and-office-files-the-role-convert)).

"Edit" opens the visual editor, no Markdown needed. Everyone editing the page sees the
changes at once, with the name of who writes where, and they are saved on their own.

![The visual editor with two people in it: a table in which Ben's cursor carries his name, his initials at the top, and a formula](images/tour/en/09-page-live-editing.webp)

Each page has a discussion beside it, with the page's history as system entries.

![The page with its discussion open: system entries and Ben's question to Anna](images/tour/en/10-page-discussion.webp)

A new page can start from a template, built in or made from a page of the space. In the tree
you drag pages to their place.

![The dialog "New page" with the template "Meeting" chosen](images/tour/en/60-page-template.webp)

With the eye beside the title you watch a page, alone or with all pages below it; changes by
others then stand in your activity.

![The eye beside the page's title opened: the page is watched with all pages below it](images/tour/en/61-page-watch.webp)

Every save is a version; two versions can be compared and an older one brought back.

![The versions of the page "Leave": version 3 brings back version 1, and the difference to version 2 in red](images/tour/en/43-page-versions.webp)

All files on a space's pages stand in the tab "Files", newest first; new ones can be added
right there.

![The files of Team North with their page, size and date](images/tour/en/53-space-files.webp)

Each person has a space of their own for notes and files. Nobody else in the team sees it;
administrators can find and open what is there, and opening it is logged.

![Anna's own space with its hint what it is for and who can see it](images/tour/en/54-own-space.webp)

An agent can keep a space's wiki from the sources you put there
([A wiki that AI keeps](WIKI-CARE.md)).

![The dialog "Have AI keep this wiki": the agent writes itself or makes proposals](images/tour/en/63-wiki-care.webp)

A folder of an Obsidian vault and a space stay the same through the plugin that comes with
the app ([Obsidian](OBSIDIAN.md)).

![The dialog "Connect Obsidian" with the plugin and the steps](images/tour/en/64-obsidian.webp)

## Messages

Channels belong to a space; replies go into a thread so the channel stays readable. A
ticket named in a message shows as a card ([Messaging](MESSAGING.md)).

![The channel #project-crane with an open thread and a ticket card in a message](images/tour/en/11-channel-thread.webp)

![A direct message between Anna and Ben, with the line marking what is new](images/tour/en/12-direct-message.webp)

The activity collects what concerns you: mentions, replies, comments on your tickets,
answers to invitations.

![The activity with mentions, replies, a comment and an answer to an invitation](images/tour/en/13-activity.webp)

## Tickets, boards and sprints

Tickets are numbered per organisation (`HC-1`, `HC-2`, …) and come as epics, stories,
tasks and bugs ([Tickets](TICKETS.md)).

![The list of all tickets with filters for status, space, kind, priority and tags](images/tour/en/14-tickets.webp)

![The board of the space "Team North" from the demo data: tickets in the columns from New to Done and Discarded](images/tour/en/15-board.webp)

A click on a card opens the ticket beside the board. Cards are moved between the columns and
put in order within one by hand.

![A ticket opened beside the board, with its fields and its thread; the board stays in view](images/tour/en/59-ticket-beside-board.webp)

The daily view groups the board by person and marks what changed status since the
last working day.

![The board grouped by person, with the tickets changed since the last working day highlighted](images/tour/en/16-daily-view.webp)

![The sprints of Team North: one active, one planned and one closed with its tally](images/tour/en/17-sprints.webp)

![The epics of Team North, each with its progress bar](images/tour/en/18-epics.webp)

A ticket has its fields on the right and its thread below. Here a Drive folder is
attached.

![The ticket "Collect the figures for the first quarter" with status, assignment, due date, sprint, tags and an attached Drive folder](images/tour/en/19-ticket.webp)

"My board" shows what is assigned to you, from every space.

![My board: the tickets assigned to Anna by status category](images/tour/en/20-my-board.webp)

## Whiteboards

A whiteboard collects ideas: notes, pictures, frames and arrows, changed by several people
at once, with voting ([Whiteboards](WHITEBOARDS.md)).

![A whiteboard with ideas for the kick-off: two frames with notes, joined by an arrow](images/tour/en/56-whiteboard.webp)

The frames play one after another, like a presentation.

![One frame of the whiteboard on the whole screen, with the buttons to turn the page](images/tour/en/57-whiteboard-playing.webp)

## The calendar

Each space has calendars. The calendar page also shows sprints, ticket due dates and
terms of automatic tasks ([Calendar](CALENDAR.md)).

![The calendar as a month with events, sprints and a due date](images/tour/en/21-calendar-month.webp)

![The same calendar as a week with times](images/tour/en/22-calendar-week.webp)

![An event of a weekly series with its attendees, their answers and a reminder](images/tour/en/23-calendar-event.webp)

Calendars from Google or a CalDAV server (Nextcloud, iCloud, Fastmail) can be linked
and kept in sync.

![The page "Connected calendars" with no account connected yet](images/tour/en/24-connected-calendars.webp)

## Search and e-mail

Ctrl+K opens the search from anywhere. It finds pages, tickets, messages and files you may
see, and offers to search Drive.

![The search for "Crane": pages, tickets and a message, and at the end the offer to search Drive](images/tour/en/25-search.webp)

Where the local search model is installed (Administration → AI settings → Semantic index), the search also finds by meaning:
a question in other words than the page still finds it ([AI](AI.md#the-semantic-index)).

![Administration → AI settings → Semantic index: the model with its size and the button "Install model"](images/tour/en/55-search-model.webp)

The Drive search looks into the Drive folders attached to spaces you may read. A file
found there can be taken over as a page or copied to a page as an attachment
([Drive](DRIVE.md)).

![The Drive search with a hit for "Crane" in the folder "Project Crane", with "Open at Google" and "Take over as a page"](images/tour/en/44-drive-search.webp)

Mailboxes are read from the server each time; nothing of a mail is stored
([Mail](MAIL.md)).

![The team mailbox with a customer's mail open and the buttons to reply or take it over into a ticket](images/tour/en/26-mail.webp)

A team mailbox with intake switched on turns new mail into tickets.

![The ticket made from the customer's mail, with the mail quoted as the description and the section "From e-mail"](images/tour/en/27-ticket-from-mail.webp)

A reply is a draft until you send it; it goes out from the team mailbox.

![A reply to the customer's mail as a draft, with recipient, subject and the quoted mail](images/tour/en/45-mail-draft.webp)

## Automatic tasks, profile and access tokens

Automatic tasks have an agent work on a schedule or on an event: here a daily summary
and a weekly reminder paused by hand ([AI agents](AI-AGENTS.md)).

![The automatic tasks of Team North: one paused by hand, one active with its next term](images/tour/en/28-automations.webp)

In the profile you introduce yourself to the team and set up your own account
([Your profile](USAGE.md#your-profile)).

![The profile with the introduction, language, time zone, password and two-factor sign-in](images/tour/en/29-profile.webp)

![The page "People": names, positions and teams](images/tour/en/51-team.webp)

![Ben's profile as the team sees it: name, position and introduction](images/tour/en/52-team-profile.webp)

Access tokens let an AI client such as Claude Code or Codex work over MCP on your
behalf, never with more rights than you have ([MCP](MCP.md)).

![The page "Access tokens" with the button to create one](images/tour/en/30-access-tokens.webp)

## The AI chat

The AI chat answers from what you may read and names the page. On request it makes a Word or
an Excel file ([AI chat](CHAT.md)).

![The AI chat: an answer that names its page, and an Excel file made on request](images/tour/en/62-ai-chat.webp)

The administration sets what it may do in each area.

![Administration: the AI chat with its switch and what it may do in each area](images/tour/en/65-ai-chat-settings.webp)

## Agents and administration

Agents are team members: they answer in direct messages and act within their level and
tools.

![The agents Hilda, Otto and Selma with their level, model and state](images/tour/en/31-agents.webp)

![The agent Hilda: instructions, knowledge areas, skills, autonomy level and how many tools it may use](images/tour/en/32-agent.webp)

What a tool may do only after a release waits on the page "Releases" for the person
who asked: here Otto wants to create a ticket.

![A release card: the agent Otto wants to create a ticket, with its arguments and the buttons Release and Reject](images/tour/en/46-agent-release.webp)

The skill library ships instructions for agents, which an administrator can adopt.

![The skill library grouped by category, with a preview button per skill](images/tour/en/33-skill-library.webp)

![The administration overview with one card per area](images/tour/en/34-administration.webp)

![Integrations: the switches for Google Drive and e-mail, the Google apps and the connections](images/tour/en/35-integrations.webp)

![AI settings: a connection to a model provider and its model, with the tabs Models, Usage and limits and External tools (MCP)](images/tour/en/36-ai-connections.webp)

A new connection to a model on the same computer, here Ollama with Qwen 4: the kind
"Local", the address through `host.docker.internal`, no key and the data location
"Local" ([Connecting a language model](AI.md#connecting-a-language-model)).

![The dialog "Set up connection" filled in for Ollama on this computer: kind Local, address http://host.docker.internal:11434/v1, no key, model qwen4:35b-a3b, data location Local](images/tour/en/50-ai-connection-local.webp)

The system page shows the server's settings, read only; secrets show only whether
they are set ([Configuration](CONFIGURATION.md)).

![The system page with the version and the settings by area](images/tour/en/37-system.webp)

The administration has a page for each area. How to set the app up for a team, step by
step, is in [Setting up for a team](ADMINISTRATION.md).

![People: the owner and the demo people with role, state and last sign-in](images/tour/en/41-people.webp)

![The members and settings of Team North: roles, tags, ticket statuses, the space's Drive and its team mailbox with the intake](images/tour/en/42-space-settings.webp)

![Sign-in: no provider yet, with the buttons to add Google or another provider](images/tour/en/49-sign-in-providers.webp)

![The backup page: the schedule, the backups, the archives and the demo data](images/tour/en/47-backup.webp)

![The audit log: who changed what and when, filtered by person and action](images/tour/en/48-audit.webp)

## Dark mode and the phone

![The board in dark mode](images/tour/en/38-dark-board.webp)

![The channel #project-crane on a phone, 390 pixels wide](images/tour/en/39-phone-channel.webp)

## How the pictures are made

The script `e2e/walk/tour.mjs` sets up a fresh installation with the wizard, loads the
demo data in one language, connects the mail and Drive stubs and takes one picture per
station. `e2e/scripts/tour-images.mjs` turns them into the WebP files of this page.

```bash
cd frontend && npm run build
cd ../e2e && npm ci
HERD_WALK_LANG=en HERD_WALK_PASSWORD='<at least 10 characters>' npm run tour
HERD_WALK_LANG=de HERD_WALK_PASSWORD='<at least 10 characters>' npm run tour
node scripts/tour-images.mjs
```

The password is the demo people's and is never written anywhere. With a Chromium
already installed, set `PLAYWRIGHT_CHROMIUM_EXECUTABLE`. The run fails if a view logs
an error, a request fails or a page shows "not found".
