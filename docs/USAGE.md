# A tour: using the app

**English** · [Deutsch](de/BENUTZUNG.md)

This tour is for everyone who is new to the app. It introduces each part in one
paragraph and points to the document where everything else is described. What you see
depends on your rights: what you may not see does not exist for you, not even in the
search.

On the left is the **sidebar**: at the top the "AI chat" (if you have an AI model) and "Activity", below them the
groups "Work" (tickets, my board, whiteboards, calendar, e-mail if set up, people), "Spaces", "Channels", "Direct
messages" and "AI agents". A click on a group's heading folds or unfolds it, and it stays
that way. As long as you choose nothing yourself, the three groups you used last are
open. A folded group still shows the page you are on and whatever waits for you, such as
unread messages. A long group first shows what you used last; "Show more" shows the rest.
Your browser remembers this for you alone.

At the top of every page is the **quick access**: the search, the button **"New"** and the
star **"Saved and recent"**. "New" makes a ticket, a page, an event, a direct message
or a whiteboard from anywhere, depending on what you may do. The star on a page or a ticket
saves it for you; your saved entries are there on each of your devices, and nobody else sees
them. What you opened last is known to your browser alone.

![The star in the header opened: a saved page and ticket, and below them what was opened last](images/tour/en/58-quick-access.webp)

**Ctrl+K** opens the search and the command palette from anywhere. Until you type, it shows
what you opened last. If your installation has the
search model, a question in your own words finds pages, tickets and files that say it
differently; put words in "quotation marks" to find exactly them. Point at a symbol to read in words what it does, and at a time such as
"5 minutes ago" to read the exact one. You reach your profile
(language, time zone, password, second factor) through the menu at the top right.
Every view in a picture: [the tour in pictures](TOUR.md); the short version:
[the app at a glance](FEATURES.md).
Setting the app up for a team, as an administrator: [Setting up for a team](ADMINISTRATION.md).

## Spaces

Everything in the app belongs to a **space**: the open space "Allgemein" for the whole
organisation, team spaces for a group of people and your personal space just for you.
Your role in the space decides what you do there: **Readers** read, **Authors** write
pages and tickets, **Moderators** tidy up and publish, **Managers** add members. You
create a space on the page "All spaces" (sidebar, at the end of "Spaces"). More on the roles in
[WIKI.md](WIKI.md#rights).

If your organisation has **teams**, such as "IT" or "Marketing", the spaces stand under the
team they belong to, and the page "People" shows who is in which team. An administrator sets
teams up ([People and groups](ADMINISTRATION.md#2-people-and-groups)).

**"My space"** is the first of your spaces in the sidebar. It is there from your first
day, for your own notes, pages and files. None of your colleagues see it. Administrators
can find what is there (their search shows it, too) and open it; opening it is logged. To
share something, put it in a team space.

![Anna's own space with its hint what it is for and who can see it](images/tour/en/54-own-space.webp)

The tab **"Files"** of a space lists all files on its pages, newest first, and finds them
by name. "Add files" uploads new ones there: onto a page you choose, or onto the space's
page "Files" for loose files. You may put down many at once: the app takes 30 a minute and
the rest follows by itself, shown as "31 of 40 files", with "Stop". You can go on working in
the same window; the tab tells you afterwards what was added and what was refused.

![The files of Team North with their page, size and date](images/tour/en/53-space-files.webp)

## Pages

Every space has a **wiki**: pages in a tree, written in a visual editor with a toolbar for
tables, links, formulas, images and files. Everyone who edits a page at the same time sees the
others type. Whoever prefers Markdown finds it under "More actions" → "Edit as Markdown".
A new page is a draft at first;
once published, all readers of the space see it. Every save is a **version** that you can
compare and restore; what is deleted ends up in the trash. With `[[Title]]` you link to
another page. You put pages in order by dragging them in the tree. "New page" offers **templates**,
for a meeting for instance, and any page can become one. With the eye beside the title you
**watch** a page: when somebody changes it, your activity says so. If you attach a PDF, Word, Excel, PowerPoint, text, Markdown, CSV or
HTML file, its text is converted to Markdown: the attachment list shows its state and offers a **Preview** and **Create as
page**, and the search finds words from the file. Notes from **Obsidian** come in as they
are, and a folder of your vault can stay in step with a space: [Obsidian](OBSIDIAN.md). Knowledge
from other AI tools comes in the [Open Knowledge Format](OKF.md). More in [WIKI.md](WIKI.md#use), on the
files under ["Attachments as Markdown"](WIKI.md#attachments-as-markdown-since-m5-rest).

![A page in the wiki of "Team North" with the page tree, a linked ticket, Drive files and attachments](images/tour/en/08-page.webp)

## Messages

**Channels** belong to a space and are for all its readers; **direct messages** you
write to two to nine people. You can answer any message in a **thread**, mention someone
with `@Name` and react with a symbol. Every page and every ticket has a discussion of its
own. Under **Activity** you find what concerns you, day by day: mentions, replies,
invitations, reminders and changes to pages you watch. A click on a row takes you there. More in [MESSAGING.md](MESSAGING.md#use).

![A channel with an open thread and a ticket card in a message](images/tour/en/11-channel-thread.webp)

![The activity: mentions, replies, comments and an answer to an invitation](images/tour/en/13-activity.webp)

## Tickets

Tickets have a key like `HC-42`, a status, an assignee, a priority and a due date. Under
"Work" → "Tickets" you first see "My tickets"; every space has a **board** with the
statuses as columns, an overview of the **epics**, **sprints** and a **backlog**. On the
board you drag cards to another column or into the order you want, and a click opens the
ticket beside it. A
ticket can have sub-tickets and be linked to pages. More in
[TICKETS.md](TICKETS.md#use).

![A ticket with status, assignment, due date, sprint, tags and an attached Drive folder](images/tour/en/19-ticket.webp)

![A ticket opened beside the board, with its fields and its thread; the board stays in view](images/tour/en/59-ticket-beside-board.webp)

## Whiteboards

Every space has **whiteboards** for collecting ideas together: double-click an empty place and
write a note, add pictures, sort things into frames, join them with arrows. Vote with 👍 or ⭐ and
see the result as a list, or play the frames one after another like a presentation. Everybody sees the others' changes
at once. Agents can read a whiteboard and suggest notes, which you accept or decline. More
in [WHITEBOARDS.md](WHITEBOARDS.md#for-people).

## Calendar

Under "Work" → "Calendar" you see the calendars of your spaces and your own, as a month,
week, day or list. Events can repeat, be private and carry invitations to colleagues or
to addresses outside; you answer with Accept, Maybe or Decline and have yourself
reminded. The search for a time shows when everyone is free. You can connect your Google
calendar or a CalDAV calendar. More in
[CALENDAR.md](CALENDAR.md#for-people-using-the-calendar).

![The calendar as a month, with events, sprints and a due date](images/tour/en/21-calendar-month.webp)

![An event of a series with invitees, their answers and a reminder](images/tour/en/23-calendar-event.webp)

## AI chat

Once you have an AI model, **AI chat** in the sidebar is the shortest way to
the AI: ask about anything the app knows, attach documents, let it find tickets, events
and mail, or ask for a Word or an Excel file. It sees no more than you do and asks before it
changes something. More in
[CHAT.md](CHAT.md#for-people).

![The AI chat: an answer that names its page, and an Excel file made on request](images/tour/en/62-ai-chat.webp)

## AI colleagues

If your organisation has set up AI, **agents** work alongside you like colleagues: you
write them a direct message or mention them in a channel, and they answer with sources.
An agent never reads more than you may, and depending on its level it only reads,
proposes changes or writes itself. If it should not ask each time, let it
[work on its own](AI-AGENTS.md#agents-that-work-on-their-own). Whatever goes outside (an e-mail, a
call to an outside service) waits for your **release**; only for e-mails can you allow a mailbox to
send without asking, after a warning. **Automatic tasks** have agents work at fixed
times or when something changes: a page, a message in a channel, an event in a
space's calendar, mail in the team mailbox. Start from a template on the agent's page or under
**Automatic tasks**, or tell the agent in words what it should watch; in your own direct
message with the agent you may watch any space you both read. More in [AI-AGENTS.md](AI-AGENTS.md#use).

![The agents Hilda, Otto and Selma in the administration, with level, model and state](images/tour/en/31-agents.webp)

## Mailbox

Under "E-mail" you read, search and answer mail. You connect up to three mailboxes of
your own (IMAP with an app password, or Gmail) in your profile; a team space can have
mailboxes of its own, which all authors of the space (and those above them) see. You take
a mail over as a ticket or into a thread with one click; the **intake** of a team
mailbox turns every new mail into a ticket. Drafts stay in the app until you send them.
More in [MAIL.md](MAIL.md#for-people).

![A reply to a customer's mail as a draft, with recipient, subject and the quoted mail](images/tour/en/45-mail-draft.webp)

## Drive

With a Google Drive connection in your profile you attach files and folders to pages,
tickets and spaces. Those who read there see the title and the link; Google opens the
content only for those who have access themselves. The Drive search (through Ctrl+K,
"Search Drive for …") searches the attached folders, and you can **take over** a Google
document **as a page** or copy a file, a PDF for example, to a page **as an
attachment**. More in [DRIVE.md](DRIVE.md#for-people).

![The Drive search with a hit in a linked folder, with "Open at Google" and "Take over as a page"](images/tour/en/44-drive-search.webp)

## Your profile

At the top of **Profile and settings** (menu at the top right) you introduce yourself to
your colleagues: a picture, your name, your position and a few sentences about what you work on
and what people can ask you. "Edit profile" changes it at any time. **"People"** in the
sidebar lists everybody, finds them by name or position and shows each person's profile
with "Write a message"; the name at a message leads there too. Your e-mail address and
role are not shown there. Guests see only their own profile.

![The page "People": names, positions and teams](images/tour/en/51-team.webp)

![Ben's profile as the team sees it: name, position and introduction](images/tour/en/52-team-profile.webp)

Below that you set up the rest yourself: the language of the interface, your time zone
(the calendar and reminders use it), your password, a second factor with an
authenticator app and its recovery codes, the devices you are signed in on (end any of
them), accounts at Google or another provider you sign in with, your own calendars,
Google Drive and mailboxes, access tokens for AI clients over MCP and which AI model you
use and how much you used it. Your e-mail address and role are set by an administrator
under Administration → People. More in
[SIGN-IN.md](SIGN-IN.md#signing-in-with-a-password).

![The profile with the introduction, language, time zone, password and two-factor sign-in](images/tour/en/29-profile.webp)

