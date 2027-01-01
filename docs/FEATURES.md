# The app at a glance

**English** · [Deutsch](de/FUNKTIONEN.md)

To Herd Cats is one place for a team's knowledge, conversations and work. People and
AI agents are members of the same spaces and work under the same rights. This page
shows the main parts in a few minutes, each with one picture from the demo data. The
[full tour](TOUR.md) has 65 pictures, the [guide for people](USAGE.md) says how each
part is used.

## Set up in the browser

A new installation is set up at `/setup` with a code from the app's log. Afterwards
"First steps" lists what is left to do: invite people, connect sign-in and AI, make a
backup, load demo data. More: [Installation](INSTALLATION.md),
[Signing in](SIGN-IN.md).

![First steps after the setup: cards for people, sign-in, second factor, AI, backup and demo data](images/tour/en/03-first-steps.webp)

## Everything within reach

The header is the same on every page: the search, the button "New" for a ticket, a page, an
event, a message or a whiteboard, and the star with what you saved and what you opened last.
More: [Using the app](USAGE.md).

![The star in the header opened: a saved page and ticket, and below them what was opened last](images/tour/en/58-quick-access.webp)

## A wiki in every space

Every space has its pages in a tree, with versions, tags, attachments and a trash.
Pages are written in a visual editor, without Markdown, by several people at the same
time; tables, links, formulas, images and files come from its toolbar. Each page can have
its own discussion. Pages are dragged to their place in the tree, a new one can start from a
template, and whoever watches a page hears when it changes. Attached PDF, Word, Excel, PowerPoint, CSV, HTML and text files
become readable text, so the search and the AI chat find them and a file can become a page;
scans do too with the optional conversion (by OCR). An **Obsidian** vault comes in whole, a
space leaves as a vault, and a plugin keeps a folder and a space in step. In the
**Open Knowledge Format** (OKF), knowledge goes to other AI tools and comes from them. On request an
agent keeps a space's wiki from its sources. More:
[Wiki](WIKI.md), [Obsidian](OBSIDIAN.md), [OKF](OKF.md),
[AI care](WIKI-CARE.md).

![A page in the wiki of "Team North" with the page tree, a linked ticket, Drive files and attachments](images/tour/en/08-page.webp)

## People and their own space

Everyone introduces themselves to the team with a picture, a position and a few sentences.
Each person also has a space of their own for notes and files that only they and the
administrators can see, and every space lists all its files in one place. More:
[Your profile](USAGE.md#your-profile), [Spaces](USAGE.md#spaces).

![The page "People": names, positions and teams](images/tour/en/51-team.webp)

## Talk where the work is

Channels per space, direct messages, threads and mentions. A ticket named in a message
shows as a card; the activity view collects what concerns you. More:
[Messaging](MESSAGING.md).

![A channel with an open thread and a ticket card in a message](images/tour/en/11-channel-thread.webp)

## Tickets, boards and sprints

Epics, stories, tasks and bugs with their own statuses per space. The board moves them
by drag and drop or keyboard, and cards stay in the order you give them. A click opens the
ticket beside the board. The daily view shows what changed since the last working
day, sprints keep a tally. More: [Tickets](TICKETS.md).

![The board of the space "Team North" from the demo data: tickets in the columns from New to Done and Discarded](images/tour/en/15-board.webp)

![A ticket opened beside the board, with its fields and its thread; the board stays in view](images/tour/en/59-ticket-beside-board.webp)

## Whiteboards for ideas

Sticky notes and pictures on endless paper, sorted into frames and joined with arrows, by
several people at once. The team votes with a thumb or a star, and the frames play one after
another like a presentation. Agents read a board and suggest notes; a board can be locked for AI. More:
[Whiteboards](WHITEBOARDS.md).

![A whiteboard with ideas for the kick-off: two frames with notes, joined by an arrow](images/tour/en/56-whiteboard.webp)

## A calendar for the team

Calendars per space and a personal one, series, invitations, reminders and free/busy.
Sprints and ticket due dates appear alongside. Google Calendar and CalDAV can be
linked both ways. More: [Calendar](CALENDAR.md).

![The calendar as a month, with events, sprints and a due date](images/tour/en/21-calendar-month.webp)

## Mail and Drive without copies

Team and personal mailboxes over IMAP or Gmail: a mail becomes a ticket or a message in
a thread, a reply goes out after a check. Drive files are linked to pages and tickets
and read from Google each time; nothing of either is stored unless you take it over (a
Google document as a page, any file, a PDF say, copied to a page as an attachment).
More: [Mail](MAIL.md), [Google Drive](DRIVE.md).

![A ticket the mail intake made from a customer's mail, with the original under "From e-mail"](images/tour/en/27-ticket-from-mail.webp)

## One search

The search finds pages, tickets, messages and the text of attached files, always only what
you may see, and offers to search the linked Drive folders. With the local search model it
also finds what says the same in other words; nothing leaves the server for it. It opens
with Ctrl K from anywhere.

![The search for "Crane": pages, tickets and a message, and at the end the offer to search Drive](images/tour/en/25-search.webp)

## AI chat

Everyone with AI can ask right away, without setting up an agent: about the knowledge,
attached documents, tickets, calendars and mail, and it can ask the agents too. On request
it makes the answer a Word or an Excel file. The
administration sets per area what it may do. Spaces, pages and files can be locked for AI.
More: [AI chat](CHAT.md).

![The AI chat: an answer that names its page, and an Excel file made on request](images/tour/en/62-ai-chat.webp)

## AI colleagues

Agents are members of spaces like people. You mention them, give them tickets or ask
them in a direct message. Their level decides what they may do; a critical step waits
for a person's release, and every run can be followed step by step. Without an AI
connection the app works fully, just without agents. More: [AI](AI.md),
[Agents](AI-AGENTS.md).

![The agent Hilda: instructions, knowledge areas, skills, autonomy level and how many tools it may use](images/tour/en/32-agent.webp)

## Work that runs on its own

Automatic tasks give an agent work once, on a schedule or when something changes in a
space (pages, messages in a channel, calendar, team mailbox, tickets), within a daily budget.
With a switch, an agent does this work without asking each time. Over MCP, AI clients such as Claude Code or Codex work
with an access token, never with more rights than their person; if the administration
allows it, they also give the app's own agents work and fetch the answer. More:
[Agents](AI-AGENTS.md), [MCP](MCP.md).

![The automatic tasks of a space: a weekly reminder paused by hand and a daily summary](images/tour/en/28-automations.webp)

## Administration and backups

Owners and admins manage people, teams, sign-in, AI, integrations and backups in one
place. A team such as "IT" or "Marketing" gets its people and its space in one step. Backups run on a schedule and can be restored from the browser.
More: [Backup](BACKUP.md), [Configuration](CONFIGURATION.md).

![The administration's overview: a card for each area a person may open](images/tour/en/34-administration.webp)

## Light, dark and on the phone

The interface follows the system's light or dark setting and works on a narrow
screen. It speaks English and German.

![The board in dark mode](images/tour/en/38-dark-board.webp)
