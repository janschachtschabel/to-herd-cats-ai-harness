# Calendar: use, administration and operation

**English** · [Deutsch](de/KALENDER.md)

This page describes the calendar for three groups of readers. Each part stands on its
own; read the one that fits you.

| Who you are | Your part | What it covers |
|---|---|---|
| You use the calendar | [For people: using the calendar](#for-people-using-the-calendar) | events, series, invitations, reminders, finding free time, import and export, subscriptions, feeds, connecting your own calendars at Google or another service |
| You administer a space or the organisation | [For administration: settings, rights and audit](#for-administration-settings-rights-and-audit) | who may do what, a space's calendars, the calendar settings, setting up a Google app, what admins see, what the audit records |
| You set up and monitor the installation | [Operation](#operation) | settings, the worker's work in the background, metrics, alerts, limits |

The first two parts need no technical terms. The part "Operation" names settings,
metrics and alerts by their names. After it comes a
[reference part](#reference-the-rules-in-detail) for operation and development:
the exact rules with interfaces, codes and limits that the other documents refer to.

![The calendar as a week, with the calendars on the left, sprints and ticket due dates shown along](images/tour/en/22-calendar-week.webp)

![An event of a series with invitees, their answers and a reminder](images/tour/en/23-calendar-event.webp)

## For people: using the calendar

### Opening and viewing the calendar

- **Open:** In the sidebar, under "Work", there is the entry "Calendar". It shows the
  calendars of every space you are a member of, and your own.
- **From a space:** Every space also has the entry "Calendar" at the top. Then you see
  only the calendars of that space, and the tabs of the space stay where they are.
  "All my calendars" shows all of them again.
- **Your own calendar:** Every person has "My calendar" in their personal space. The
  space "Allgemein" has a shared calendar. Both come into being by themselves.
- **Four views:** month, week, day and agenda. The agenda is a list of the next 30
  days. "Today" and the arrows page through.
- **The calendar list** at the side shows your calendars by space, each with its
  colour. The switch in front of a calendar hides it and shows it again. Your browser
  remembers this.
- **What a calendar can be marked with:** "read only" (you may not add events there),
  "subscription" (a calendar from an address on the web, for reading only) and
  "linked" (a calendar you have connected to another service).
- **Search:** The search at the top of the page finds events by their title.
- **With the keyboard:** In the month view the arrow keys choose a day. Home and End
  jump to the edge of the week. Enter opens the day.
- **Show more in the calendar:** Below the calendar list is "Show in the calendar".
  There you switch on whether the calendar also shows tickets' due dates, sprints and
  the next terms of automatic tasks. They are drawn with dashed lines. A click leads to
  the ticket, to the sprints or to the automatic task.
- **Very full periods:** If a period holds more than 2,000 events, the page does not
  show it in full. Then choose a shorter view (week or day) or a single space.

### Your own time zone

- The calendar shows all times in your time zone. It is set in your profile.
- If you have none yet, the app takes your browser's when you sign in and saves it for
  you.
- Below the page's title it says in which time zone the times are shown. If your
  browser is set to another one (on a journey, say), the page says so and offers
  "Change in your profile".
- All-day events stay on their day in every time zone.

### Creating an event

1. Press "New event" at the top. The button is there as soon as you may add events to
   one of the calendars shown.
2. Choose the calendar. Only calendars you may write to are offered.
3. Enter the title, start and end. The event first starts on the chosen day at 9
   o'clock. If you move the start, the end moves with it.
4. If you like, set "All day", a repetition, a place and a description.
5. "Show as busy" says whether the event shows you as busy to others. All-day events
   start out free.
6. "Private" hides the content from others (see "Private events").
7. You can invite people right away (see "Inviting and answering").

The event reminds you by itself 10 minutes before. All-day events have no reminder by
themselves.

### Viewing, changing or deleting an event

- **View:** A click on an event opens it. You see the time, place, calendar,
  description, the attendees and their answers.
- **Change and delete:** "Edit" and "Delete" are there when you may write events in
  the space and see the event in full. They never show on events from a subscription.
- **Move:** You move an event by changing its times. It cannot be dragged with the
  mouse.
- **Take it along as a file:** At the bottom of the event is "Download as .ics file".
  The file can be read into any other calendar program or passed on.
- **When two change it at once:** If someone changed the event while you are editing
  it, the calendar says so and offers "Load current version". It never silently
  overwrites what the other person changed.
- **When the event no longer exists:** Then it says "This event no longer exists as it
  was."

### Events that repeat

- **Repetitions:** daily, weekly on chosen weekdays, monthly (on the same day of the
  month, or "on the second Tuesday" or "on the last Friday", say) and yearly. Each
  also "every 2 weeks" and so on.
- **End:** never, on a day, or after a number of events.
- **Change or delete:** The calendar asks what you mean:
  - "This event only": Only this one event changes.
  - "This and all following": The series is split at this point.
  - "All events of the series": The whole series changes.
- **Said beforehand:** If "This and all following" or "All" changes the times or the
  repetition, events changed one by one may be dropped. The calendar says how many
  before saving.
- **"Custom rule":** This is the name of a repetition the calendar cannot show in its
  form, from an imported file, say. It stays as it is as long as you do not choose
  another repetition.

### Private events

- A private event shows others only "Busy" and its time. They do not see the title,
  place, description or attendees.
- Only whoever organises it and whoever is invited see it in full.
- Only whoever organises the event, or an admin, can switch "Private" on and off.
- What admins can see is described under "What admins see of your calendars".

### Inviting and answering

- **Invite:** In the event under "Edit attendees". You can invite people from the
  directory, agents (if you may work with agents) and addresses from outside. Each
  invitation is "Required" or "Optional". At most 100 per event.
- **What the attendees see:** The event is in their calendar, and they get a notice in
  their activity. Attendees see the event even when they may not
  otherwise see the space. Only this one event, nothing else from the space.
- **Answer:** "Accept", "Maybe" or "Decline", in the event or right in the activity.
- **What you learn as the organiser:** If someone declines or answers "Maybe", it is
  in your activity.
- **When the time changes:** The others' answers go back to open, and they are told.
  A new title or place changes no answer.
- **Cancelling and deleting:** If an event is cancelled or deleted, the attendees
  learn of it.
- **Series:** Invitations and answers apply to the whole series. An event changed on
  its own then has its own list.
- **Addresses from outside:** The calendar sends no e-mails itself. Such an address is
  marked "not delivered". Then pass on the event's file ("Download as .ics file"). One
  exception: if the event is in a calendar you have connected with Google both ways,
  Google invites the address. Then it says "to be delivered by Google" and afterwards
  "delivered by Google".
- **Agents:** An invited agent counts as accepted at once. The invitation makes it do
  nothing.
- **Notices about events** appear only in your activity, never in a channel or a
  direct message.

### Getting reminded

- **Your own reminders:** Your reminders are in the opened event. Up to three per
  event: at the start, 5, 10, 15 or 30 minutes, 1 or 2 hours, 1 or 2 days or 1 week
  before. "Save reminders" applies them.
- **Only for you:** Every person has their own reminders. Nobody else sees them.
- **Where they arrive:** in your activity.
- **By themselves:** Whoever creates an event with a time of day, or accepts one, is
  reminded 10 minutes before. Whoever declines loses their reminders for that event.
- **Series:** A reminder on a series applies to every one of its events.
- **Moved events:** If an event is moved, it reminds at the new time.
- **Others' private events:** You can also be reminded of an event you see only as
  "Busy". The reminder then names no title.

### Seeing who has time, and finding free time

This works for everyone except guests.

- **Availability:** When you create or change an event, the calendar shows for you
  and the attendees when they are busy on that day. You only see that someone is
  busy, never with what.
- **"Find a time":** looks for times when everyone is free. You give the length, the
  period (at most 62 days) and the working hours (9 to 17 o'clock at first, without
  the weekend). A suggestion you choose becomes the event's start and end.
- **Limits:** at most 50 people at once and 60 queries in 10 minutes. Whoever asks
  more waits a little.
- **What counts as busy:** events in your personal space, events you organise, and
  events you are invited to and have not declined. In each case only when they count
  as busy. Subscriptions make nobody busy. Agents are always free.

### Creating, changing and archiving calendars

This works in spaces you moderate. You always moderate your personal space yourself.

- **Create:** at the top "Manage calendars" → "New calendar …". You choose the space,
  name, colour and time zone. A space holds at most 20 calendars.
- **Change:** in the calendar list, the calendar's menu → "Edit …".
- **Archive:** in the same menu "Archive …". **Careful: this deletes all of the
  calendar's events for everyone**, attendees included, and cannot be undone. The
  calendar asks first. "My calendar" and the shared calendar in "Allgemein" cannot be
  archived.

### Reading events from a file and writing them to a file

Calendar programs exchange events as files ending in `.ics`.

- **Write out:** in the calendar's menu "Export as .ics file". Whoever may read the
  calendar may do this. Others' private events appear in the file only as busy.
- **Read in:** in the calendar's menu "Import events …". The space's moderators may do
  this. Choose a file, "Import".
- **The result** says how many events were created, updated and left unchanged, and
  under "Not taken over" what the calendar left out and why.
- **The same file twice:** An event that already exists from the same source is
  updated, not doubled.
- **Size:** By default a file may be 5 MiB. If it is too large or too costly, the
  calendar says so.
- **Attendees from a file** are taken over as addresses. They get no invitation from
  here.

### Subscribing to a calendar from the web

A subscription shows a calendar from an address on the web, public holidays or a
club's calendar, say. It is for reading only.

- **Subscribe:** "Manage calendars" → "Subscribe to a calendar …", in a space you
  moderate. You give the address, and the space, name, colour and time zone.
- **Keeping it current:** The calendar fetches the address by itself, by default
  every hour. "Manage subscription …" in the calendar's menu shows its state and
  offers "Fetch now", "Pause", "Change address" and "End subscription …".
- **The address stays hidden:** Such an address may hold a secret. After subscribing,
  the calendar shows only the server's name, never the whole address.
- **When fetching fails:** After five failures in a row the subscription pauses. The
  space's moderators learn of it in their activity ("Subscription paused"). "Resume"
  starts it again.
- **Ending a subscription** deletes its events here, like archiving.
- **Subscriptions make nobody busy.**

### Reading the calendar in another program (feeds)

A feed gives one of your calendars, or "My events", to another calendar program, such
as Thunderbird, Apple Calendar or Nextcloud. The program fetches it with a user name
and password. Feeds exist only if the administration has switched them on, and not for
guests.

- **Create:** "Manage calendars" → "Feeds …" → "New feed". You choose the calendar or
  "My events" (everything you organise or are invited to).
- **"Busy times only":** Then the feed shows no content, only when you are busy.
- **Shown once:** Then the calendar shows the address, user name and password
  **exactly once**. Enter them in your program right away. Later they cannot be shown
  again; then you create a new feed.
- **With an authenticator app:** If you have set up an authenticator app for your
  sign-in, the calendar asks for its code when you create a feed.
- **What the feed shows:** at every fetch, what you may see right then. Others'
  private events only as busy.
- **Revoke:** In the list of feeds. The program gets nothing more after that.
- **Limits:** at most ten feeds per person, 30 fetches per feed in 10 minutes.
- **Feeds end by themselves** when the administration switches feeds off, when your
  account is deactivated or becomes a guest, or when the calendar is archived.

### What an agent can do with your calendar

This applies if your organisation uses agents.

- **Read:** An agent reads the calendars of the spaces it may read. It sees others'
  private events only as busy.
- **Your own events** an agent reads only when you ask it in a direct message alone
  with it. In a channel it sees of you only when you are busy.
- **Find free time:** An agent can look for free times for several people. It never
  says what someone is busy with.
- **Proposals:** An agent can propose an event to you. The proposal appears as a
  dashed card above the calendar view and in your activity. Only you see it. "Accept"
  creates the event as yours, "Reject" discards it. An open proposal expires after 14
  days.
- **Writing directly:** An agent writes into a space's calendars only if the space
  allows it. Into your personal calendar only in the direct message alone with you,
  and only once you have agreed.
- **Inviting addresses from outside** an agent can do only with your consent to
  exactly that invitation.
- **Mark:** An event an agent created says "Made by an agent".

### Connected calendars in the interface

You can connect your own calendars at Google or at another calendar service (through
CalDAV) with the calendar here. Then your events from there appear here, and depending
on your choice, changes go both ways. This works if the administration has switched on
"Connect one's own calendars", and not for guests. If connecting is off for you, you
still see your accounts and can disconnect or pause them, nothing else.

#### Where to find it

- Calendar → "Manage calendars" → **"Connected calendars …"**. There are your accounts,
  each with its state, linked calendars and buttons; at the top "Connect account" and
  "Conflicts". At most five accounts per person. Several Google accounts are named
  after their Google app ("Google · Firma") when each uses a different one, otherwise
  counted ("Google", "Google 2").
- Linked calendars appear in your personal space like other calendars, in the calendar
  list with "linked" (both ways) or "read only".
- If one is not being synced right now, a note next to it leads to the connected
  calendars: **"paused"**, **"sync failing"**, **"connect again"**, or on the calendar
  itself **"too large"** or **"gone there"**.
- In a paused, failing or to-be-reconnected calendar you can still add events; they go
  out as soon as it is synced again. A calendar "too large" or "gone there" is read
  only here.
- The menu of a linked calendar offers "Unlink …" instead of "Archive". A linked
  calendar cannot be archived.
- Your activity tells you when an account needs to be connected again, syncing keeps
  failing, a calendar is too large or gone there, or a change was lost. "Open" leads
  to the conflicts when only those are waiting, otherwise to the connected calendars.

#### What admins see (J1)

Before connecting and while choosing the calendars there is this note: synced events
lie in your personal space. An admin can open your personal space and then also sees
these events; this is recorded in the audit. With "Availability only (no content)" no
content lies here, only the times when you are busy.

#### Connecting Google Calendar (for people)

1. Press "Connect account" and choose **"Google Calendar"**.
2. If the organisation has several Google apps, choose the one you want (otherwise no
   choice is shown). If there is none, it says "The administration has not set up a
   Google app yet": then ask the administration first.
3. **"Continue to Google"**: the browser goes to Google. Sign in there with the Google
   account whose calendars are to be connected, and allow access to the calendars. A
   password is never entered here.
4. Google sends you back to "Connected calendars"; at the top it says how it went
   ("connected", "cancelled", "expired" …). If you cancel at Google, nothing is
   connected; the account then waits with "Waiting for your consent at Google" and the
   button **"Agree at Google"**. The message shows only this once; reloading does not
   say it again. If the way to Google already fails, a second "Continue to Google"
   makes no further account but asks again for the one just made.
5. **"Choose calendars …"** and choose the sync for each calendar (see "Choosing
   calendars"), then "Link".

#### Connecting a CalDAV server (for people)

CalDAV is offered by Nextcloud, iCloud, Fastmail and mailbox.org, for example. You need
the server's address, the user name and an **app password**: a password of its own for
this access only, which you create in the calendar service's settings (at iCloud an
"app-specific password" under appleid.apple.com, at Nextcloud under Settings →
Security → "Create new app password", at Fastmail under Settings → Passwords &
Security → App Passwords). Your main password does not belong here.

1. Press "Connect account" and choose **"CalDAV server"**.
2. Under **"Server address"** enter the address as the service names it, such as
   `cloud.example.com`, `https://caldav.fastmail.com` or `https://caldav.icloud.com`
   (without `https://` the calendar adds it), and press **"Find server"**. No password
   leaves yet.
3. The calendar shows the server it found at this address (also when the address
   redirects there). Only this server will receive the password. If you know it,
   **"Yes, use this server"**; otherwise "Another address".
4. Enter the **user name** and **app password**, **"Connect"**. The calendar asks the
   server once with this access before it stores it. The password is stored encrypted
   and never shown again; the field is empty the next time you open it.
5. If the calendars are on a **second server** (usual at iCloud, such as
   `p42-caldav.icloud.com`), the calendar names it before the password goes there. If
   it belongs to the service, **"Confirm this server too and connect"**. An account
   holds at most three servers; if the service spreads over more, the calendar says so
   and offers no confirmation (it cannot be connected here that way).
6. If the server cannot report changes selectively, it says "No syncing is possible
   with this server". Such a calendar can be included only for reading, as a
   subscription through its address (see "Subscribing to a calendar from the web").
7. **"Choose calendars …"** as with Google.

If you change the app password at the service, press **"New app password …"** on the
account and enter the user name and the new app password.

#### Choosing calendars and the sync

"Choose calendars …" asks the service anew each time which calendars there are (at most
30 times in 10 minutes; otherwise it says "Too many requests to the calendar service").
For each calendar:

- **Both ways:** changes here go to the service and back. Only where the service lets
  the calendar be written; otherwise this choice is not offered.
- **Read only:** the calendar comes in; there are no changes from here.
- **Availability only (no content):** only "busy" comes in, no title, place or text;
  the events are called "Busy" in the calendar. If the link is undone and the events
  are kept, they are called "Untitled" afterwards: the calendar is then an ordinary
  one.

Syncing happens by itself every few minutes (by default every five) and right after a
change here.

The mode can be changed in the list of linked calendars. A change to or from
"Availability only" and every change away from "Both ways" empties the calendar and
reads it anew; changes from here that have not yet reached the service are lost, and
whoever is invited here to one of its events loses it here. That is why the calendar
asks first. If the account is paused or failing, the calendar stays empty until the
next sync.

Events that someone else organises at the service, and those larger than what is read
here (more than 100 guests, too long a text, too many exceptions), let you change only
"busy", your own answer and your own reminders here. If you open such an event, it says
why and offers only **"Show as busy"** (saved at once; for a series for all its
events), the answer and the reminders; "Edit", "Delete" and "Edit attendees" are not
there.

**Target for invitations.** Among an account's linked calendars, under "Target for
invitations", you choose a calendar that is synced both ways, or "none", and confirm
with "Apply". A copy of every event you organise here or are invited to here goes
there. That way the events from your spaces' calendars also appear in your calendar at
the service. Other calendars are not offered. If connecting is off for you, you only
see the target and can remove it with "Remove target". If the account has changed
meanwhile, the page reloads it and keeps your choice; you then apply it once more. As
long as a calendar is the target, its sync cannot be moved away from "Both ways"; then
first choose another target or "none".

#### An account's states

- **Syncing:** everything runs; the next sync is shown below. **"Sync now"** starts it
  at once.
- **Syncing fails:** five attempts in a row failed; the reason is shown below, and it
  keeps trying.
- **Needs to be connected again:** the service refused the access, or the stored access
  can no longer be read because the installation's key changed (after a restore, say;
  then it says "The stored access can no longer be read …" below). CalDAV: "New app
  password …"; Google: "Connect again". Then syncing resumes; the linked calendars and
  their events stay.
- **Paused by you:** paused yourself with "Pause"; "Resume" continues.
- **Paused:** syncing is off for the organisation or not switched on for you; it
  continues as soon as it is on again.
- On a single calendar: **"Too large"** (over 20,000 events, no longer synced),
  **deleted at the service** or no longer shared (what is here stays), and how many
  changes from here are still waiting.

#### Conflicts

If an event was changed here while it was also changed at the service, the service's
version wins. Your own is kept under **"Conflicts"**: read only, with "Open event" to
add back what you want to keep, and **"Done"**, which removes it (otherwise after 30
days; with the keyboard the focus then moves to the next version). A kept version
cannot be written back. At the top "Connected calendars" leads back to the accounts. A
version shows:

- the time (for a series the first occurrence with its end, for all-day events how many
  days each lasts), the repetition in words ("Weekly on Monday, until 31.12.2026"; a
  rule the calendar cannot put in words as "Custom rule" with the rule itself), added
  and left-out dates, place, text, status, visibility, busy/free, attendees and your
  own answer;
- every **changed occurrence** as a block of its own, named after the occurrence it
  replaces (for an all-day series after the day), with what it differs from the series
  in: its time if it was moved, title, place, text, attendees and so on.

#### Disconnecting and unlinking

- **"Disconnect …"** on the account ends the account and all its links, **"Unlink …"**
  on a calendar only that link. Both ask what becomes of the events here: **keep** (the
  calendar stays as an ordinary calendar) or **remove** (the calendar is archived;
  whoever is invited here to one of these events loses it here too).
- At the service your events stay as they are. The dialog says what does happen there:
  disconnecting a Google account revokes the access at Google; if the account has a
  target for invitations (or the unlinked calendar is it), the copies of your
  invitations there are deleted (when disconnecting at most 50 at once, the rest stays
  there; when unlinking over the next syncs). Changes from here that have not yet
  reached the service no longer arrive there.
- With the keyboard: afterwards the focus is on the heading of the page, of the account
  or (on the calendar page) of the period.

For developers: the pages are `/calendar/accounts` and `/calendar/conflicts`; what is
offered comes from `/auth/me` (`calendar.sync`, `calendar.manage`). The rules behind it
are in the reference part under "Managing connected calendars" and "Mirror copies and
invitations through the sync" (module review M10b: A-5, C-1, C-5, C-7, C-8, C-9, B-6,
RC-M10b-3).

### What admins see of your calendars

- Admins do not have other team spaces' calendars or your personal calendar in their
  lists.
- An admin can open another space on purpose, your personal one too. Then they see
  its calendars and events. This is recorded in the audit every time.
- Only this way does an admin also see the content of a private event. This too is in
  the audit.
- Your connected accounts, your conflicts, your feeds and agents' proposals to you are
  seen by nobody but you, no admin either. The administration sees of a connected
  account only that it exists and what state it is in.

### What the calendar cannot do

- Move events with the mouse (change the times in the event).
- Send e-mails with invitations itself (pass on the event's file, or use a calendar
  connected with Google).
- Write back a version from the conflicts (add it back by hand).
- Book rooms and equipment.
- Keep a personal calendar for someone else (use a calendar in a team space for that).
- Connect Microsoft 365.

The whole list with reasons is under [What does not exist (yet)](#what-does-not-exist-yet).

## For administration: settings, rights and audit

This part is for two groups: for **moderators**, who look after a space's calendars,
and for **admins**, who set up the calendar for the whole organisation.

### Who may do what

Every calendar belongs to a space. The role in the space decides:

| Role in the space | What it may do in the calendar |
|---|---|
| Reader | see calendars and events, export calendars as a file, get reminded |
| Author | also create, change and delete events, invite people |
| Moderator | also create, change and archive calendars, read events in from files, subscribe to calendars |

In addition:

- **Attendees** always see their event, even without a role in the space. Nothing
  else from the space.
- **Private events** others see only as "Busy".
- **Guests** see calendars only in spaces they are members of. They cannot connect
  their own calendars, create feeds or see who has time.
- **The personal space** every person moderates themselves.
- **Admins** set up the calendar for the organisation (below). Other spaces' calendars
  are not in their lists (see "What admins see").

### Looking after a space's calendars (moderators)

The steps are in the part for people: "Creating, changing and archiving calendars",
"Reading events from a file and writing them to a file" and "Subscribing to a calendar
from the web". What moderators should know:

- **At most 20 calendars per space.** Archived ones do not count.
- **Archiving deletes.** An archived calendar is gone for everyone and cannot be
  brought back. Its events are deleted at once, with invitations, answers and
  reminders, also for attendees outside the space. They get no cancellation; the event
  disappears for them. Whoever wants to keep the events exports the calendar as a file
  first.
- **The default calendars** ("My calendar" and the calendar in "Allgemein") cannot be
  archived.
- **A calendar's time zone** applies to new events that name none of their own. Events
  already created keep theirs.
- **Reading in:** An event that already exists from the same source is overwritten.
  Private events the importing person does not see in full stay untouched.
- **Subscriptions:** If a subscription pauses after five failures, it appears in the
  moderators' activity. Under "Manage subscription …" are the reason and "Resume". If
  it is not the address but many subscriptions fail at once, ask operations.
- **Agents:** Whether agents write directly into the space's calendars or only propose
  is governed by the space's setting "How agents change pages". If it is set to "Write
  directly", level 3 agents also enter events there directly. Otherwise they propose
  the event to the person who asked.

### The organisation's calendar settings (admins)

Under **Administration → Calendar settings** there are two switches. Both start off.

- **"Connect one's own calendars":** If it is on, everyone except guests may connect
  their own calendars at Google or another service.
  - Switching it off pauses all accounts. Nothing is deleted: the linked calendars and
    their events stay, they are just no longer synced. People can still disconnect
    their accounts.
  - Switching it on again resumes syncing. What a person paused themselves stays
    paused.
- **"Feeds for other calendar apps":** If it is on, everyone except guests may create
  feeds.
  - **Switching it off ends every feed for good.** Switching it on again brings none
    back; every person creates their feeds anew and enters the new access data in their
    program. That is why the page asks first.

Only the switch you changed yourself is saved. Every change is in the audit.

**What a person's account does to their calendar:**

- If a person is deactivated or becomes a guest, their feeds end and their connected
  accounts pause.
- If they become active again or are no longer a guest, the accounts continue. Feeds
  they create anew.

### For administration: setting up a Google app

How to make the app at Google, step by step and shared with sign-in, Drive and
Gmail: [Setting up Google](GOOGLE.md).

People connect Google only through a Google app of the organisation. Under
**Administration → Calendar settings** there are "Google apps" and the overview
"Connected accounts" for this.

**First this must hold** (otherwise people see "Connecting external calendars is not
switched on for you", or the setup fails):

- On the same page the switch **"Connect one's own calendars"** is on.
- Operations has set the **installation's public address**; without it there is no
  redirect URI.
- Operations has set the **installation's key**. Without it the app's client secret is
  refused ("The server has no key …"), and every sync of a Google account fails.

If any of this is missing, ask operations first (for operations: `HERD_PUBLIC_URL` and
`HERD_SECRET_KEY`, see "Operation"). Then:

1. In the [Google Cloud Console](https://console.cloud.google.com/) choose or create a
   project.
2. Under "APIs & Services" → "Library" enable the **Google Calendar API**.
3. Set up under "Google Auth Platform" (formerly "OAuth consent screen"):
   - Audience **"Internal"** if all people are in your own Google Workspace; otherwise
     "External".
   - With "External" the app is first in **"Testing"**: then only listed test users
     can consent, and Google ends their access after **seven days** (the account here
     then becomes "Needs to be connected again"). For lasting operation publish the app
     ("In production"); Google may review apps with calendar access when you do.
   - Under "Data Access" add the scopes `…/auth/calendar.events` and
     `…/auth/calendar.calendarlist.readonly` (the app asks for exactly these).
4. Under "Clients" (formerly "Credentials") **"Create client"** → application type
   **"Web application"**, any name.
5. Here under "Google apps" **"Add Google app …"**: enter a name (this is how people see
   the app when there are several), the **client ID** and the **client secret** from
   Google, "Add". The secret is stored encrypted and never shown again.
6. The app now shows its **redirect URI**. Copy it with **"Copy redirect URI"** and
   paste it at Google on the client under **"Authorized redirect URIs"**, save. Only
   then does consent work.

**"Change …"** on an app changes the name, client ID and client secret in place, a
secret entered wrongly or renewed at Google, say: an empty field "New client secret"
keeps the stored one; a new one is stored encrypted and never shown. The accounts
connected through the app stay connected; whoever could not consent because of a wrong
secret then presses "Agree at Google" on the account. If someone has changed the app
meanwhile, the list reloads and offers "Load current version".

An app can be removed only while no account uses it. Otherwise the calendar says how
many accounts use it, and that it can be removed only once their people have
disconnected them. An account still waiting for consent counts too.

**Note on testing:** Syncing with Google has so far been checked only against a
simulated Google service, not yet against real Google.

For developers: the page is `/admin/calendar` (right `calendar.manage`); an app is
changed by `PATCH /api/admin/calendar/oauth-clients/<id>` with the `version` read (the
secret never comes back), a refused removal is 409 `oauth_client.in_use` with the count
in `details.accounts`, a missing key `secrets.key_missing` or
`calendar_sync.secret_key_missing` (M10b-C-4).

### The overview of connected accounts

On the same page is "Connected accounts". For each account it names the person, the
service, the state with its reason, failures in a row, the next sync and how many links
and conflicts it has. Addresses, credentials, calendar names and events are never
shown there.

What it is good for: if a person reports that their sync does not run, the overview
shows the state and reason. A single account with "Needs to be connected again" the
person puts right themselves. If many accounts fail at once, it is usually the
installation's way out to the internet; then ask operations.

### What admins see

- **Lists are the same for everyone.** An admin too sees in their calendar lists, in
  the search and under "My events" only the spaces they are a member of, and their own
  events.
- **Other spaces only on purpose.** An admin can open another team space or a person's
  personal space and then sees its calendars and events. This is in the audit, once per
  admin, space and day.
- **Private events.** Only on this deliberate way does an admin see the content of a
  private event. This too is in the audit, once per admin, event and day.
- **Writing by admin right** is in the audit as well: when an admin changes or deletes
  an event they could not change without their admin right.
- **A refused attempt stays in the audit too.** The look into the space happened.
- **A person's linked calendars** an admin can read this way, but not write: every
  event there would go to her calendar service in her name.
- **Belonging wholly to the person** are her connected accounts, links, conflicts,
  feeds and agents' proposals to her. An admin cannot open them.
- **An admin's feeds** show only what their lists show.
- **Note for people:** Before a calendar is connected, the calendar tells every person
  that synced events lie in their personal space and that an admin can open it.

### What the audit records

The audit records who did what. It never names titles, texts, addresses or passwords,
only who, when, what and on which calendar or event.

- an admin's deliberate look into another space;
- an admin's look into a private event;
- changing or deleting an event by admin right (with the names of the changed fields,
  never their values);
- every change of the two switches, and how many feeds or accounts it ended or paused;
- reading in a file (with the result's numbers);
- subscribing, changing and ending a subscription (never with its address);
- creating and revoking a feed, and when feeds end by themselves (with the reason);
- connecting and disconnecting an account, linking and unlinking a calendar, a new
  mode, a new target for invitations, pausing and resuming.

The names of the entries are in the reference part under
[What admins see and what the audit records](#what-admins-see-and-what-is-in-the-audit).

### Agents and the calendar

- **Tools:** Agents have tools for reading calendars, finding free time, proposing and
  (from level 3) writing events. Every agent has them according to its level. Whoever
  does not want to give them to an agent blocks them on that agent under "Tools".
- **Inviting addresses from outside** only level 4 agents may do, and every such
  invitation waits for the consent of the person who asked.
- **Protecting one's own events:** An agent reads a person's own events only in her
  direct message alone with it.
- **Working on changes:** An automatic task "On changes" can start an agent when an event in
  a space's calendar is new or changed. Private events and deletions start nothing
  ([`AI-AGENTS.md`](AI-AGENTS.md)).
- **AI policy:** A space's AI policy applies to its calendars too.
- **Access tokens:** Programs from outside that work with an access token can read
  calendars but write nothing. They see private events only as busy, linked calendars
  not at all.

More on this: [`AI-AGENTS.md`](AI-AGENTS.md#reading-calendars-since-m10) and
[`MCP.md`](MCP.md#calendars-read-only).

### When the administration needs operations

- Subscriptions, connected calendars or "busy times only" feeds report that the
  installation lacks a key.
- Many subscriptions or many accounts fail at once.
- A calendar service in your own network cannot be connected (operations has to allow
  it).
- Large files cannot be read in (operations sets the limit).
- Reminders arrive late.

## Operation

This part is for operations: whoever sets up and monitors the installation. For people
and the administration in the app there are the two parts above. The exact rules behind
each section are in the reference part after it.

### Settings

Every calendar setting has a default; none is required (plan M10, decision 22). So the
calendar also runs entirely without them, in the Docker server stack, for example
([`DOCKER-SERVER.md`](DOCKER-SERVER.md#calendar)).

| Variable | Default | Read by | Meaning | Chart |
|---|---|---|---|---|
| `HERD_CALENDAR_IMPORT_MAX_BYTES` | 5 MiB (5,242,880) | API, worker | largest `.ics` file of an import (above it 413 `calendar.import_too_large`) and largest answer of a subscription, counted unpacked (1 KiB to 100 MiB) | `calendar.importMaxBytes` |
| `HERD_CALENDAR_PARSE_CPU_SECONDS` | 20 | API, worker | CPU seconds the child process may have for reading a file (import, subscription, a CalDAV page) (1 to 300; above it 422 `calendar.import_too_costly`) | `calendar.parseCpuSeconds` |
| `HERD_CALENDAR_ALLOWED_HOSTS` | empty | API, worker | private hosts (names or networks in CIDR form, comma-separated) that a subscription or a CalDAV account may name; a CalDAV server among them also over `http://` | `calendar.allowedHosts` |
| `HERD_CALENDAR_SUBSCRIPTION_MINUTES` | 60 | worker | minutes between two fetches of a subscription (15 to 1,440) | `calendar.subscriptionMinutes` |
| `HERD_CALENDAR_SYNC_MINUTES` | 5 | worker | minutes between two syncs of a connected account (1 to 1,440); a change here goes out at once | `calendar.syncMinutes` |

Besides these the calendar uses what already exists: `HERD_SECRET_KEY` (subscription
addresses, the accesses' passwords and tokens, identifiers in exports and feeds, the
digest of the account's identity; without it no subscription, no connected account, no
"busy only" feed), `HERD_PUBLIC_URL` (the Google app's redirect URI and the link in
mirror copies) and `HERD_AI_EGRESS_PROXY` (the way out for subscriptions, Google and
CalDAV, except to a host from `HERD_CALENDAR_ALLOWED_HOSTS`). In Compose the five
variables are in `deploy/compose/compose.yml` and `compose.nodes.yml` (API nodes without
the two minute values, which only the worker reads). In the chart,
`deploy/helm/scripts/chart-rules-admin.sh` checks that they go to the API and worker
(the two minute values to the worker only) and never to collab; with
`networkPolicy.enabled` the worker reaches subscription addresses, Google and CalDAV
servers only once `networkPolicy.aiEgress` allows them (or the proxy).

### The worker's loops

The calendar brings no process of its own; its work in the background is done by the
worker (`HERD_ROLE=worker` or `all`), in three parts. If several workers run, they share
the work without anything happening twice.

| Part | What it does | How often, how much at once | If it falls behind |
|---|---|---|---|
| **Reminders** | sends due event reminders into people's activity | looks every 5 seconds, up to 50 per pass, on without a pause while there are more | `HerdCalendarRemindersLate` reports it; more workers share the reminders |
| **Subscriptions** | fetches the subscriptions' `.ics` addresses and writes their events | looks every 15 seconds, fetches up to 2 subscriptions at once; each subscription every 60 minutes (`HERD_CALENDAR_SUBSCRIPTION_MINUTES`) | subscriptions become current later; if many fail, `HerdCalendarSubscriptionsFailing` reports it |
| **Connected calendars** | syncs people's accounts at Google and on CalDAV servers both ways | looks every 15 seconds, syncs up to 4 accounts at once; each account every 5 minutes (`HERD_CALENDAR_SYNC_MINUTES`) | `HerdCalendarSyncLag` reports it; more workers or a longer interval help |

- **A worker fails:** What it was fetching or syncing, another one takes up again after
  10 minutes at most; anything half written does not count. A reminder is never lost
  and never goes out twice.
- **Maintenance mode:** All three parts pause and resume by themselves afterwards; the
  alerts for delays stay silent meanwhile.
- **Database connections:** The calculation in [`OPERATIONS.md`](OPERATIONS.md#operating-notes) ("Autoscaling and
  database connections": at most 16 per pod) holds unchanged; `max_connections` need not
  rise for the calendar. It takes its connections from the worker's same pool (5, up to
  15 under load): at peak up to 3 for subscriptions and 5 for syncing, none while it
  waits for a server outside. If the pool is full, the worker waits instead of opening
  more.
- **Writing one after another:** An import, a subscription and a page read from a
  connected calendar never write at the same time in one process; whatever has to wait
  comes a minute later (an import then answers 429 `calendar.import_busy`). Files from
  outside are read by a small process of its own with limits on computing time and
  memory (1 GiB), at most two at once.

For developers: `worker/calendar_due.py` (in the due loop `due.py`),
`worker/calendar_fetch.py` (`FETCH_AT_ONCE`), `worker/calendar_sync.py`
(`SYNC_AT_ONCE`, at most 60 s per provider call, at most 50 pages per calendar and
round); subscriptions and accounts are taken with `FOR UPDATE SKIP LOCKED` and a lease
of 10 minutes, writing behind `import_gate.writing`; none of the parts counts towards
readiness (`/ready`).

### Metrics

Only outcomes, kinds, codes, states and providers are in labels, never a title, an
address or an ID (`tests/test_calendar_metrics.py`). The worker's counters and all
gauges are exported only by processes with a worker; every worker reads the gauges from
the database every 10 s (all workers report the same value, so take the maximum).

| Metric | Type | Where counted | Meaning |
|---|---|---|---|
| `herd_calendar_window_too_dense_total` | counter (API; runs: worker) | window, tools | windows refused with 422 `calendar.window_too_dense` |
| `herd_calendar_freebusy_limited_total` | counter (API; runs: worker) | availability, free times | requests over the limit (429 `calendar.freebusy_limited`) |
| `herd_calendar_import_skipped_total{code}` | counter (API) | import, after the commit | events of an import left out or cut, per code (`ical.*`, as the import's answer names them; an unknown code counts as `other`) |
| `herd_calendar_feed_requests_total{outcome}` | counter (API) | fetching a feed | `served`, `denied` (401: every refusal; also the first request of many calendar programs, which send their password only after the challenge, so on its own no sign of guessing), `limited` (429), `unavailable` (503: "busy only" feed without `HERD_SECRET_KEY`) |
| `herd_calendar_reminders_total{outcome}` | counter (worker) | due loop | `sent`, `past`, `gone`, `set_aside` |
| `herd_calendar_reminder_lag_seconds` | gauge (worker) | database | how long the longest-waiting reminder has been due (0 without one, 0 in maintenance mode) |
| `herd_calendar_subscription_fetches_total{outcome}` | counter (worker) | subscription loop | `fetched`, `not_modified`, `unchanged`, `failed`, `paused`, `busy` |
| `herd_calendar_sync_rounds_total{provider,outcome}` | counter (worker) | sync loop | rounds per provider (`google`, `caldav`) and outcome: `synced`, `failed`, `failing`, `needs_reconnect`, `throttled`, `busy`, `lost` |
| `herd_calendar_sync_events_total{kind}` | counter (worker) | sync loop | what the rounds did with events: decisions when reading (`pull`, `push`, `delete_local`, `delete_remote`, `conflict_remote_wins`, `nothing`) and sending (`out_…`), written (`pulled`, `pushed`), `conflict_kept` (a losing version kept), entries passed over per reason, for CalDAV `href_on_another_host` and `href_outside` (entries on other hosts or outside the calendar, never asked for) |
| `herd_calendar_sync_lag_seconds` | gauge (worker) | database | how long the longest-waiting account has been due without a worker taking it (0 without one, 0 in maintenance mode). An account in a running round is not waiting; so one whose round breaks off every time does not appear here (it shows in the rounds and in the log) |
| `herd_calendar_accounts{provider,state}` | gauge (worker) | database | connected accounts per provider and state: `active`, `needs_reconnect`, `failing`, `paused` |
| `herd_calendar_links_too_large` | gauge (worker) | database | linked calendars that are too large and no longer read |

### Alerts

In the chart's PrometheusRule (`files/prometheus-rules.yaml`, with promtool tests in
`tests/rules-test.yaml`), each as a warning. Where to look: the administration's
overview (**Administration → Calendar settings → Connected accounts**: state and reason
per account), on the subscription **"Manage subscription …"** (host and reason), and the
worker's logs. `networkPolicy.aiEgress` is the chart's list of destinations the worker
and API may reach outside when `networkPolicy.enabled` is on; Google, the CalDAV servers
and the subscription addresses (or the proxy in front of them) must be in it.

- **`HerdCalendarSyncFailing`** (per provider): syncing fails for many, measured two
  ways: more than half of a provider's rounds in 30 minutes failed (at least 5), or at
  least half of its accounts being synced are at "Syncing fails" (at least 3) and have
  been for 15 minutes; each for 15 minutes. The second way holds the alert as long as
  the outage lasts: a failing account tries only hourly, so in a small installation too
  few rounds soon fail to hold the first way. A single person's broken account does not
  set it off; she learns of it in her activity. Remedy: every failed round is in the
  log as `calendar.sync_round_failed` with the account ID and the code.
  `calendar_sync.timeout`, `unreachable`, `blocked`, `tls`: the way out (proxy,
  `networkPolicy.aiEgress`, `calendar.allowedHosts` for a server in your own network);
  `calendar_sync.secret_key_missing`: `HERD_SECRET_KEY` is missing;
  `calendar_sync.http_<status>`: the provider. An unexpected error is also in the log
  as `calendar.sync_failed` with the kind of error.
- **`HerdCalendarSyncLag`**: an account has been waiting more than 15 minutes for its
  sync, for 15 minutes. The workers do not keep up (4 accounts at once per worker) or
  their database access fails (`calendar.sync_pass_failed` in the log). Remedy: more
  worker replicas, or a larger `HERD_CALENDAR_SYNC_MINUTES`. It is silent in
  maintenance mode.
- **`HerdCalendarRemindersLate`**: a reminder has been waiting more than 5 minutes, for
  5 minutes. The due loop hangs or does not keep up (`automations.pass_failed`,
  `calendar.reminder_failed` in the log; often together with `HerdAutomationsLagging`).
  Is a worker running? More workers share the reminders. It is silent in maintenance
  mode.
- **`HerdCalendarSubscriptionsFailing`**: more than half of the subscription fetches in
  an hour failed (at least 10), for 15 minutes. A subscription pauses itself after five
  failures in a row and tells its moderators; at least 10 means that several sources
  fail at once, usually on the way out. It reports the onset: once the sources are
  paused, nothing more is fetched from them and the alert ends by itself, but they stay
  paused until a moderator resumes each subscription under "Manage subscription …".
  Every failed fetch is in the log as `calendar.fetch_round_failed` with the
  subscription ID and the code (`subscription.timeout`, `unreachable`, `blocked`, `tls`,
  `subscription.http_<status>`; an unexpected error also as `calendar.fetch_failed`).

Without a worker the gauges are missing entirely; then `HerdWorkerAbsent` fires. Single
accounts and subscriptions also report to their people or moderators in the activity.

### What does not exist (yet)

According to decision 23 of the plan, the following is not part of M10, each with its
reason:

- **Writing back a losing version** ("Restore my version"): it stays readable for 30
  days under "Conflicts"; adding it back works by hand.
- **CalDAV servers without `sync-collection`** (RFC 6578): Nextcloud, Radicale, iCloud,
  Fastmail and mailbox.org support it; another server is included as a subscription
  through its `.ics` address (read only).
- **Sending invitations through CalDAV** (RFC 6638): only a connected Google calendar
  sends invitations to addresses; otherwise you pass on the event's `.ics`.
- **Moving events with the mouse** and an editor for single additional dates of a
  series (`RDATE`): moving works in the dialog, with the keyboard too.
- **Over `/mcp`:** finding free times and writing events (reading works, see "Calendar
  over `/mcp`").
- **Never planned:** conversations on an event; events in the global search (the
  calendar has its title search); rooms and resources; delegation for personal
  calendars (sharing works through team calendars); tasks (`VTODO`) and journals;
  sending invitations by its own mail (M11 does not bring it either: mailboxes send no
  invitations to events); push notifications from Google (changes from there arrive
  after `HERD_CALENDAR_SYNC_MINUTES` at most); shared team connections to external
  calendars (team calendars subscribe to an `.ics`); Microsoft 365 (not reachable
  through CalDAV); agent runs triggered by an event (automations exist for that);
  cancelling a single occurrence of a series (an answer applies to the whole series or
  exception).
- **Google in the status "Testing":** As long as the organisation's Google app is not
  published, Google ends every access after seven days; the account then shows "Needs
  to be connected again" (see "For administration: setting up a Google app"). M10 and
  M11 change nothing about this; whether Google must review the app is to be settled
  with real Google (M11, question J1).
  The test against a real Google account is still outstanding (question J6); the way is
  checked against a stub that imitates Google's answers.

## Reference: the rules in detail

This part is for operations and development. It names interfaces, codes, limits and the
rules exactly (series, sight, sync) and is the place other documents refer to. Whoever
only uses or administers the calendar does not need it.

The calendar came with milestone 10 (plan
`docs/superpowers/plans/2026-11-18-m10-kalender.md` (German), decisions 2 and 3). The
sections grew with the tasks: calendars, default calendars, rights, events (create,
read, see, change; Tasks 3a to 3c), invitations and answers (Task 4), availability,
finding a time and the person's time zone (Task 5), reminders (Task 6), import and
export of iCalendar files (Task 7b), feeds for other calendar programs (Task 8a),
subscriptions to iCalendar addresses (Task 8b), overlays (Task 9), the calendar page
(Task 10), the event dialog with the series editor and invitations (Task 11),
reminders, availability and overlays in the interface (Task 12a), managing calendars,
import, export, feeds and subscriptions in the interface (Task 12b), the groundwork for
accesses to external calendars (Task 13a), syncing connected calendars with Google and
CalDAV (Tasks 13b to 15), agents reading calendars (Task 18), agents proposing and
writing events (Task 19), calendars over `/mcp` (Task 20), mirror copies and invitations
through the sync (Task 16). The connected calendars in the interface (Task 17) are
described step by step in the part for people, setting up a Google app in the part for
administration, operation (Task 21) in the part "Operation".

## Calendars and spaces

- **Every calendar belongs to a space**, and the space's rights are its rights: read
  from the role Reader, write events from Author, create, rename, recolour and archive
  calendars from Moderator. Guests see calendars only in spaces they are members of.
- **At most 20 calendars per space**, archived ones not counted (beyond that 409
  `calendar.limit`). An archived calendar is gone for everyone (in no list, 404 by ID);
  it cannot be brought back. That is why archiving empties it at once: its events are
  deleted for everyone, with their invitations, answers, reminders and notifications;
  whoever had a notification about one of them only gets a reload of their activity, no
  cancellation (as when unlinking with "remove"). Mirrored copies at Google or CalDAV
  are withdrawn. Only the calendar's row remains (review M10c-C-2/C-3). An event that
  someone was creating at the same moment (or an import, an accepted proposal, an
  agent) can still land in the archived calendar afterwards; the worker's next cleanup
  round deletes it the same way (re-check RC-M10c-C-1).
- **Time zone per calendar** (`time_zone`, IANA name, `Europe/Berlin` if none is
  given): it applies to new events that name no zone of their own; events already
  created keep theirs. An unknown name answers 422 `calendar.invalid_time_zone`.

## Default calendars

- **"My calendar"** in every person's personal space and **a calendar in the general
  space** come into being with the first call of the calendar list, exactly once per
  space.
- **Without a stored name:** The API returns `name: null` with `is_default: true`; the
  interface shows "Mein Kalender" or "Allgemein" in the person's language (in English
  "My calendar", "General"). Whoever renames it gives it a fixed name.
- **Not archivable:** Archiving a default calendar answers 409
  `calendar.default_kept`.
- **It counts towards the limit of 20.** If an open space already has 20 calendars when
  it becomes the general space, it gets no default calendar.
- **The general space is recognised by its name** (an open space named "Allgemein", as
  at setup): every open space of this name gets a default calendar; a renamed general
  space gets no new one but keeps the one it already has.

## Events

- **Creating** (`POST /api/calendars/<id>/events`) is allowed to whoever is an Author in
  the calendar's space. Whoever creates it is the organiser. An event with a time of day
  names its start and end as instants and its zone `time_zone` (otherwise the
  calendar's); an all-day one names its first and last day and lies "floating" on those
  days. All-day events are "free" by default, all others "busy". Title ≤ 300
  characters, place ≤ 500, text ≤ 20,000 (plain text, never shown as HTML). Instants
  always carry their offset (without one: 422) and lie in the years 1900 to 2399
  (otherwise 422 `event.time_out_of_range`). An event lasts at most 366 days (422
  `event.too_long`).
- **Series** following RFC 5545: a rule from `DAILY` up (hourly and finer answers 422
  `event.rrule_unsupported`), plus single additional and excluded dates as wall times
  of the zone. Expansion happens when reading, in wall time: 09:00 stays 09:00 across
  the clock change; a time of day that occurs twice in the autumn night is, for a
  series, the first. A single event (and an exception), on the other hand, stays at the
  instant it was created with, also on the second 02:30, everywhere: window,
  availability, reminders, export and feeds (the export then writes it in UTC, `…Z`).
  No occurrence lasts past the start of the next (422 `event.series_overlaps`; measured
  by the zone's clock, so a daily 24-hour shift stays allowed across the clock change).
  The first 1,000 occurrences are checked (a counted series in full) and the
  surroundings of every later additional date. Errors answer 422 with a code
  (`event.invalid_time`, `event.invalid_time_zone`, `event.time_out_of_range`,
  `event.too_long`, `event.series_overlaps`, `event.rrule_invalid`).
- **One UID per calendar:** There are no two events with the same UID in one calendar
  (409 `event.uid_taken`); a deleted event does not block its UID. This answer tells an
  author that the UID exists in the calendar, also that of a private event whose UID she
  does not otherwise see. For generated UIDs this does not matter, imported ones may be
  guessable; the answer names nothing more, and no later write path (change, import)
  adds anything to it.
- **The window** (`GET /api/calendar/events?from&to`) returns every occurrence in the
  period, sorted by start and in pages (at most 100 per page, at most 2,000 occurrences
  per query, otherwise 422 `calendar.window_too_dense`, counted in
  `herd_calendar_window_too_dense_total`). The same answer comes when the counted work
  of expansion exceeds 500,000 steps (40 per event loaded, 1 per candidate of a rule;
  about 12,500 series): series that do not occur in the period cost only their step.
  The bounds `from` and `to` lie in the years 1900 to 2399 (422
  `calendar.window_out_of_range`). `time_zone` names the viewer's zone: that is where
  the days of all-day events begin (default UTC; the interface always sends the
  browser's zone, otherwise it would show the neighbouring day). A cursor is valid only
  with the zone it was made with (otherwise 422 `calendar.cursor_time_zone`).
  `calendar_ids` filters, `q` searches the title.
  The limit applies **per query, not per period:** a following page expands only from
  its cursor. A period over the limit answers 422 already on the first page, but a page
  with a later cursor can answer 200 (a cursor is any instant with an ID). So a 200 on
  a following page does not mean that the whole period fits; whoever wants to know
  reads it from the first page on.
- **One name for zones:** The API calls every zone `time_zone`: the calendar's, an
  event's (its series runs in its wall time; the column is called `tzid` as in
  iCalendar) and the viewer's in the window.
- **Series and exceptions:** An occurrence changed on its own (an exception) appears in
  the window as an event of its own and names its series in `series_id` (the single
  fetch also names in `recurrence_id` the occurrence it stands in for).
- **Changing** (`PATCH /api/events/<id>`) and **deleting** (`DELETE /api/events/<id>`)
  name the version read (`version` in the body or as a parameter; otherwise 409
  `event.version_conflict` with `current_version`). They require Author in the
  calendar's space **and** full sight: whoever sees a private event only as "Busy" gets
  403 `event.private` for every write attempt (without content, without version);
  without the author right 403 `auth.permission_denied`. Only the organiser and admins
  change the visibility (`visibility`) (403 `event.visibility_organiser_only`). The
  organiser stays whoever created the event. A change is checked like a new event (the
  same 422 codes); only fields sent change, times start from the stored state (`all_day`
  switches the kind and then needs its bounds).
- **Which occurrences** (`scope`, with `occurrence` = `recurrence_id` from the window,
  that is, the occurrence's wall time):
  - `scope=all` (the default; for single events and exceptions the only one) changes
    the series itself; its times are those of the first occurrence. If the start moves
    on the zone's clock (09:00 → 10:00, another day; the same time of day in another
    zone does not move), deleted occurrences, additional dates and the occurrences of
    the exceptions move along: what is deleted stays deleted, exceptions stay (at their
    own time). If the change names no rule of its own, the rule moves along, also when
    switching between all-day and with a time of day:
    - Daily and weekly rules shift every occurrence by the same distance: weekdays move
      by the days the start moves (`WKST` with them, where a rule with `INTERVAL` would
      otherwise change weeks).
    - The old start's day of the month, month and n-th weekday are read anew from the
      new start (a new pattern, not a shift): if the new start lies in the last seven
      days of its month, a form counted from the month's end (`-1FR`,
      `BYMONTHDAY=-3`) stays so, counted from the new start; otherwise the positive form
      applies (the how-manyth weekday, the day of the month). A fifth weekday is written
      as the last (`-1TU`), so that the rule hits every month; a day of the month above
      the 28th skips months. Other days of the month move by the days. A series with
      `UNTIL` can gain or lose an occurrence this way; a counted one keeps its total
      (`COUNT` always stays).
    - `UNTIL` moves by the same shift on the clock (if it falls into the gap of the
      clock change and the day's new start lies after it, it ends before the gap); when
      the kind changes it is rewritten: to all-day, the last day on which an occurrence
      starts, as a date; to with a time of day, the end of that day in the zone.
    - A rule whose days cannot move this way (`BYSETPOS`, several days of the month
      across the month's end) keeps its days; only `UNTIL` moves.

    What then no longer hits an occurrence of the new series (after a new rule, say) is
    dropped; the answer names it (`dropped_overrides`, `dropped_exdates`), and
    `dry_run=true` only calculates, without writing. Lists `rdates`/`exdates` sent
    explicitly apply as they are; an `exdates` date sent for an occurrence changed on
    its own also deletes its exception (it counts in `dropped_overrides`). The content
    reaches the exceptions: every field (title, place, text, status, visibility,
    `busy`) that an exception still holds with the series' old value gets the new one;
    what an exception changed itself stays. `visibility=private` and `status=cancelled`
    reach every exception; conversely a private exception stays private when the series
    becomes public again, and a cancelled one cancelled when the series takes place
    again (they have to be opened one by one; the dialog "Change a recurring event" says
    so for "This and all following" and "All events of the series").
  - `scope=this` creates an exception: a row of its own with the series' UID, content
    and organiser, at the occurrence's time if the change names no other; it is not a
    series (`rrule`, `rdates`, `exdates` answer 422 `event.scope_invalid`), and an
    occurrence already changed on its own 409 `event.occurrence_overridden` (also with
    `dry_run=true`). A new exception does not change the series' version; whoever read
    the series before writes on with its version. Deleting with `scope=this` (with the
    series' version) makes the occurrence a deleted one (at most 500, otherwise 422
    `event.too_many_dates`); deleting an exception deletes its occurrence likewise.
  - `scope=following` splits the series. The new one starts at the first occurrence
    from the named one on that the rule itself names and whose wall time exists (the
    **starting point**: not a mere additional date, not a time of day in the gap of the
    clock change), with its own UID, the old one's content and organiser, and its rule
    written out (weekday, day of the month and month, which a rule otherwise takes from
    the start: `FREQ=WEEKLY` becomes `FREQ=WEEKLY;BYDAY=MO`), so that the pattern does
    not change. The old one ends one second before the starting point (all-day: on the
    day before; `UNTIL` instead of `COUNT`). A counted series keeps its total (the new
    one counts the rest, deleted occurrences included); later exceptions, deleted
    occurrences and additional dates move to the new one. Occurrences between the named
    one and the starting point (an additional date, an occurrence in the gap, such as
    02:30 on the day of the change) stay with the old series and get the change as an
    exception, under the wall time the rule gives them; the others keep their time of
    day. The change's times are those of the named occurrence; the same shift on the
    clock applies at the starting point and to every such occurrence. The content
    reaches the exceptions taken along as with `scope=all`; without a rule of its own,
    the new series' written-out rule moves with its start as there (moved to another
    day, it repeats on that day, and a counted one keeps the rest; the total stays). If
    the change names a rule of its own, the new series starts at the named occurrence
    and counts that rule in full. At the first occurrence not yet deleted this is
    `scope=all` (the change's times then apply, shifted, to the series' start).
    Deleting with `scope=following` ends the series there; at the first occurrence not
    yet deleted it deletes it.
  - **Exceptions one does not see in full:** Every change of a series that would write
    an exception (delete it, drop it, move it, take it along to the new series, change
    its content) also needs full sight of that exception. If the writer sees one of
    them only as "Busy" (another person's private exception), the whole change answers
    403 `event.private`, without saying which, also with `dry_run=true`, and nothing is
    written. Content (title, place, text, `busy`, tentative/confirmed) never reaches
    such an exception: it keeps its own, and the answer never depends on what it holds.
    Times, rule, "private" and "cancelled" reach it like any other (those are seen even
    as "Busy").
  - If a series has no occurrence left (all deleted one by one, or `exdates` sent hit
    all of them), it becomes a tombstone together with its exceptions.
  - A missing occurrence is 422 `event.occurrence_required`, one that does not exist
    (any more) 422 `event.occurrence_unknown`; `this`/`following` for a single event or
    an exception 422 `event.scope_invalid`.
- **Deleted events** stay 30 days as a tombstone (invisible, without a UID lock; a
  series takes its exceptions along), then the due loop removes them.
- **Who sees what:** Whoever may read the calendar's space sees its events; the
  organiser and every attendee see the event even without the space (only this event,
  never the calendar, its other events or the space), and in full, even a private one.
  Other readers see a **private** event only as a time and "Busy" (`redacted: true`,
  without title, place, text, UID and organiser), in the list, in the single fetch and
  in the search (the search does not find it by its title). An event one may not see
  does not exist: 404 `event.not_found`, as for an unknown ID.
- **Live:** Every change reports `calendar.changed` with the IDs of space and calendar
  to the space's members, never to admins outside, never with content. The outbox
  carries `calendar_event.created`, `.updated` (with the names of the changed columns,
  such as `tzid`) and `.deleted`, with IDs only; if a change of the series also writes
  exceptions (moved, taken along, changed, deleted), its event names their IDs in
  `overrides`. A new exception reports itself with its own `.created`.

## Invitations and answers

- **Attendees** (`PUT /api/events/<id>/attendees`, the whole list with the `version`
  read; 409 `event.version_conflict`) are set by whoever may change the event (Author
  in the space and full sight, as when changing). People and agents of the system are
  invited (`type` `user`/`agent` with `id`) and addresses (`type` `email` with `email`
  and optionally `name`), each `required` or `optional`, at most 100 entries (422
  `validation_failed`; `event.too_many_attendees` if a newcomer to the series would take
  an exception over 100), nobody twice (422 `event.attendee_duplicate`, addresses
  regardless of upper and lower case). Whoever has `directory.read` (everyone except
  guests) invites any active person of the organisation; a guest only whoever reads the
  calendar's space. Agents only with `ai.use`, no drafts, a personal agent only by its
  owner (a guest: only the space's agents). Whoever cannot be invited answers 422
  `event.attendee_unknown`. Setting the list raises the event's version, and for a
  series also that of every exception whose list changes because of it.
- **Reading** (`GET /api/events/<id>/attendees`, in pages) is allowed to whoever sees
  the event in full (with "Busy" 403 `event.private`). People and agents appear with
  `principal_id` and name, never with their address; addresses with `email` and the
  name given. `delivery` says how the invitation arrives: `internal` (in the activity),
  `provider` (an address of an event in a Google calendar its person syncs both ways,
  as long as her account is active and Google holds the event: Google sends the
  invitation, see "Mirror copies and invitations through the sync"), `not_sent` (any
  other address: nothing is sent; you pass on the event's `.ics` file yourself).
- **Answering** (`POST /api/events/<id>/response` with `accepted`, `tentative` or
  `declined` and the `version` read) is allowed only to whoever is invited (403
  `event.not_invited`, also for the organiser who is not invited). If the event changed
  since it was read, 409; the answer itself does not change the version. An agent
  counts as accepted at once; an invitation starts no run. If an invited agent is
  deleted, its invitations disappear with it (like its memberships).
- **Series:** The attendees and their answers apply to the whole series. An exception
  (an occurrence changed on its own) and the part split off from a series
  (`scope=following`) take them over; after that the exception has its own list.
  Whoever is invited only to an exception sees only that occurrence; whoever was removed
  from it does not see it. Whoever joins or leaves the series also joins or leaves its
  exceptions; an answer to the series reaches the exceptions that still held the same
  answer.
- **Time changed:** If the start or end moves (of a series, of an occurrence), the
  other attendees' answers go back to open (`needs_action`), and they are told; whoever
  made the change keeps theirs. Title, place and text change no answer.
- **Notifications** appear only in the activity, never in a channel or a direct
  message: `invitation` for every newly invited person, after a change of time, a
  cancellation (`status=cancelled`) and deletion, also of a single occurrence or of
  "this and the following ones" (that like the cancellation of this occurrence: if it
  had an exception, that exception's attendees). If exceptions of a series are dropped
  in the process or cancelled with it, those invited only there hear of it too; whoever
  is on both series and exception, once (through the series). `invite_reply` for the
  organiser (a person, not an agent) when someone declines or answers "maybe" (never
  for her own answer). There is one notification per person, event and reason; a later
  change refreshes it (unread again, at the top), the same one delivered again does not
  (a read one stays read). It names the title, start and one's own answer and stays
  visible as long as the person attends the event (invited or organiser; a deleted event
  appears as cancelled) and its calendar is not archived; whoever was uninvited no
  longer sees it.
- **My events:** The window with `mine=true` shows only what one organises or is
  invited to, across all spaces; without `mine` it also shows the events of one's own
  spaces.
- **Live and outbox:** `calendar_event.invited` (per invited person, IDs only) and
  `calendar_event.responded` (with the answer); the invited person gets
  `event.invited` live (only the event's ID), the space's members `calendar.changed` as
  with every change.

## Reminders

- **Own reminders** (`GET`/`PUT /api/events/<id>/reminders`, `minutes`: how many
  minutes before each occurrence, 0 to 40,320, each once, at most three; empty: none)
  every person has for themselves, on every row of an event they see in their lists:
  one they organise, are invited to or that lies in a space they belong to (never by
  admin right; otherwise 404 `event.not_found`). Whoever sees a private event only as
  "Busy" may also be reminded. Setting names the event's `version` read (409
  `event.version_conflict`) and does not change it. Agents have none (403
  `event.reminders_people_only`). Invalid minutes: 422.
- **Default:** A new event (not all-day) reminds its organiser 10 minutes before;
  whoever accepts and has no reminder on the event yet gets the same. Whoever declines
  loses their reminders on the event. All-day events have no default; an own reminder
  counts from the start of the day in the calendar's zone. If the calendar's zone
  changes, the reminders of its all-day events are recalculated: a day already reminded
  of does not remind again, and none is named as another day.
- **Series:** A reminder on a series applies to every occurrence that really takes
  place: a moved occurrence (an exception) reminds once at the new time, a deleted one
  not at all. An exception and the part split off from a series take over the
  reminders; after that they apply per row. Whoever changes their reminders on the
  series also changes them on the exceptions that still held the same; reminders whose
  minutes stay remain unchanged (an occurrence they have already reminded of does not
  come again).
- **Moving:** Every change of time, rule, dates or status (also deletion and new
  exceptions) recalculates the next moment; title, place, description or participants
  change nothing about it. If an occurrence already reminded of is moved (earlier or
  later), it reminds once at the new time, and the notification for the old time
  disappears from the activity (announced live); if it stays where it was, no second
  reminder comes. If a new exception or the part split off from a series takes over an
  occurrence already reminded of, the notification then names that row. A cancelled or
  deleted event keeps it (the activity shows it as cancelled).
- **Delivery:** The worker fires due reminders in its due loop, each in one transaction
  (notification and next moment together), exactly once with any number of workers,
  without a network call, not during maintenance. One notification `event_reminder` per
  person, event and occurrence appears in the activity (live over SSE), nowhere else;
  every further reminder of the same occurrence (60 and 10 minutes before, say) renews
  it: unread again, at the top again, announced live again; 30 days after the
  occurrence's start the due loop removes it (in batches). It carries only IDs and the
  occurrence's start (all-day: its day, 00:00 UTC, the same day everywhere) and names
  the title only to whoever sees the event in full (otherwise "A private event starts
  soon."). If the person no longer sees the event (removed from the space, uninvited,
  deleted, calendar archived), the reminder is deleted, not delivered. If an occurrence
  is already over (ended, and begun more than 5 minutes ago, after a worker outage,
  say), its reminder is skipped and counted; no flood of late reminders comes. A
  reminder whose time has already passed when it is set, but whose occurrence has not
  yet begun, comes at once.
- **Locks:** Firing never waits for the event: writes lock events `FOR NO KEY UPDATE`,
  firing takes the event and the person `FOR KEY SHARE SKIP LOCKED`. If someone holds
  the event against key locks (deleting a tombstone, say), the reminder stays due and
  comes in a later round. A write and the firing of its reminder thus never block each
  other.
- **Metric:** `herd_calendar_reminders_total{outcome}` with `sent` (delivered), `past`
  (skipped), `gone` (deleted because the person no longer sees the event) and
  `set_aside`. A reminder that fails when fired is set aside in a transaction of its own
  (log `calendar.reminder_failed` with its ID and the error class): due only 1 minute
  later, twice as late with every further failure in a row, at most 1 hour; a
  successful firing ends the sequence. So it holds up no other, and the loop does not
  spin idly.

## Overlays

`GET /api/calendar/overlays?from&to&kinds=tickets,sprints,automations` shows next to the
events what other areas of the app know anyway, without storing anything (no table, no
audit, no copy):

- **Tickets** (`tickets`): due dates (`due_on`) in the period, only tickets that are not
  done or cancelled (by their status's category). A done or cancelled ticket thus also
  disappears from past weeks: the overlay shows what is still due, not a history. `ref`
  is the key (`HC-12`), `title` the title.
- **Sprints** (`sprints`): every sprint in any state that contains a day of the period,
  from the first to the last day (`starts_on`, `ends_on`); `title` is its name.
- **Automations** (`automations`): only the **next** term of active automations (paused,
  finished ones and event rules have none), no later ones: a daily automation thus
  appears once in the calendar, on its next day, not on every day of the week. The term
  appears on its day in the viewer's zone (`time_zone`, default UTC), the instant in
  `at`; where the clock was set back across midnight (in America/St_Johns until 2010),
  the repeated time before midnight belongs to the new day. `title` is the agent's
  name, `space_id` empty for an automation in a direct message.

Who sees what: tickets and sprints from the spaces one is a member of (open ones through
the role), **for admins too only these**; other spaces never appear here. Automations
by their own sight rule (owner, the agent's responsible person, whoever administers the
space of its place, admins with `agent.manage`; without `ai.use` none), and of those
only the ones whose place lies in one's own space, or one's own (the automation in
one's own direct message with an agent). An agent's responsible person thus sees here
only its automations in her spaces and her own, not those in other people's direct
messages or in other spaces, even if the agent's automation list shows them to her.
Filtering happens in the database, one query per kind.

`from` and `to` are days, `to` no longer belongs to the range (as with the window),
both between 1900-01-01 and 2400-01-01 (422 `calendar.window_out_of_range`, `from` not
before `to` otherwise `calendar.invalid_window`). Without `kinds` all three kinds come;
an unknown kind is 422 `calendar.overlay_kind_unknown` (this is how the interface
switches overlays off). The list is paged and sorted by (day, kind, ID), automations of
one day by their instant; a cursor is valid only with the zone it was made with (422
`calendar.cursor_time_zone`).

## Availability and finding a time

`POST /api/calendar/freebusy` with `{"people": [IDs], "start", "end"}` names for each
person their busy times in the period, **instants only**: no ID, no title, no calendar,
no space (availability is not content). A person is made busy by:

- events in the calendars of her personal space,
- events she organises,
- events she is invited to and has not declined (also unanswered and "maybe").

So a team event makes only its attendees and its organiser busy, not every member of
the space. Only events with "busy" count (`busy`; all-day ones are free by default) and
never cancelled ones; tentative ones (`status = tentative`) count. A private event
counts like any other, only with its times. Exceptions of a series count at their own
time and with their own attendees, deleted occurrences not at all. All-day events make
the whole days busy in the person's time zone (her profile; if none is given, UTC). The
times are merged and rounded outward to 5 minutes (start down, end up), and that before
the answer is cut to the period asked: a period of one minute tells no more than the
whole day, cut to it (an event's minute cannot be probed this way). Agents are always
free (empty list); an ID that is no active person and no agent the asker's directory
shows (agents only with `ai.use`, personal ones only to their owner) is missing from the
answer. If a person herself has more than 2,000 occurrences in the period, she is not in
`people` but only with her ID in `not_computable`; everyone else gets their answer as
usual, and how dense another person's calendar is changes nothing about one's own.

`POST /api/calendar/free-slots` looks for periods of `duration_minutes` (5 to 1,440, a
multiple of 5, otherwise 422 `calendar.invalid_duration`) in which everyone named is
free, within working hours: by default Monday to Friday 9 to 17 o'clock, selectable with
`hours` (`days` as ISO weekdays, Monday 1, `start` and `end` as wall times) in
`time_zone` (by default the asker's time zone, otherwise UTC). The working hours keep
their wall time across the clock change; if they begin in a gap (02:00 on the day of the
change in spring), they begin after it. The suggestions lie one after another from the
start of each free gap (rounded to 5 minutes), earliest first, at most `limit` (default
10, at most 100) per page; the cursor continues after the last one, and the pages
together are exactly one long page. People whose calendar is too dense (like
`not_computable` above) are left out of the search: the suggestions apply to the others,
and every page names them in `not_considered`.

Both routes take `except_event` (an event's ID), so that when an event is being changed
the event itself makes nobody busy: its rows (the named event and, for a series, its
exceptions) are left out, but each only if the asker sees it in full (as organiser,
attendee or, for an event that is not private, as a reader of its space; never by admin
right). With `except_occurrence` (the wall time of an occurrence in the series' zone,
ISO without offset, like `occurrence` when changing) and a series in `except_event`,
only that one occurrence is left out (and an exception that stands in its place); the
series' other occurrences keep making people busy. Any other ID, and an occurrence next
to something that is not a series, is silently passed over: the answer is the same as
without it, without an error, so a guessed ID reveals nothing. An occurrence in the
wrong form (with an offset, say) is 422, no matter who asks and whether she sees the
event.

Whoever has `directory.read` may ask (everyone except guests, otherwise 403), for at
most 50 people (422 `calendar.too_many_people`, none: `calendar.no_people`) and 62 days
(422 `calendar.window_too_long`). Against probing, a limit of 60 queries in 10 minutes
applies per asker, both routes together (429 `calendar.freebusy_limited` with
`Retry-After`; counted in `herd_calendar_freebusy_limited_total`). The limit is kept in
PostgreSQL (table `rate_limit_hit`), so it applies across all API nodes. The two routes
write nothing and do not count towards the write limit. A query as a whole is bounded by
the counted work of expansion (about 12,500 event rows, 422
`calendar.window_too_dense`); 50 people with one daily event each over 62 days lie far
below that. A space's AI policy governs content, not busy times; over `/mcp` there is no
availability. An agent asks with `find_free_time` as the person who asks it, and counts
under a limit of its own for her runs (see "Agents read calendars").

## Agents read calendars

Since M10 Task 18, agents from level 1 have four reading tools: `list_calendars`,
`list_events`, `read_event` and `find_free_time` (details in
[`AI-AGENTS.md`](AI-AGENTS.md#reading-calendars-since-m10)). In short:

- An agent reads spaces' calendars like everything else: by the list rule (never admin
  right), within its run's read scope and only where the space's AI policy allows it.
  Others' private events are always only "busy" for it.
- **The asking person's own events** (her personal calendar, events she sees in full
  only as organiser or attendee) an agent, her personal one too, reads only in her
  direct message alone with it; the run then carries the personal mark, and everything
  it wants to write anywhere else waits for her approval. In a channel or thread there
  are only busy times. Her space's AI policy applies to this too: what only `local` may
  have does not go to an external server. Events she has in a space the agent may not
  read are missing; the first page says how many (only the number).
- `find_free_time` names free times and busy times per person, never titles; not where
  a guest reads along. The queries of all agents a person asks count together under a
  limit of their own (30 in 10 minutes), separate from her own 60.

## Agents propose and write events

Since M10 Task 19 (decision 20, I18; details in
[`AI-AGENTS.md`](AI-AGENTS.md#writing-calendars-since-m10)):

- **Proposals** (`propose_event`, from level 2): a run proposes an event in a calendar
  to the person who asked the agent. Only she sees the proposal: on the calendar page as
  a dashed card above the view (within the view's period, "Accept"/"Reject") and in her
  activity (reason `event_proposal`, "Open" leads to the day). The card shows everything
  accepting creates: title, time, calendar, place, the repetition in words, the mark
  "private", the text (folded when long), the attendees (the count, names on request; an
  agent only if she may name it in the directory, otherwise without a name) and when the
  proposal came. New and decided proposals appear and go live in each of her tabs (with
  the activity entry). Accepting creates the event as hers (she organises it) and checks
  her rights at that moment: if she may no longer write there, it answers as when
  creating an event (404 `calendar.not_found`, say) and the proposal stays open. Open
  proposals expire after 14 days (409 `event_proposal.expired`) and go 30 days after
  that. A proposal for a calendar archived since is in no list and no activity any more
  and expires.
- **API** (only one's own; other people's, for admins too, 404
  `event_proposal.not_found`): `GET /api/calendar/proposals` (open ones, oldest first,
  pages, with `from`/`to` those whose event reaches into the period),
  `GET /api/calendar/proposals/{id}` (also decided ones, until they go: `state` and, for
  an accepted one, `event_id`, the event created; module review M10c, A-6),
  `POST …/{id}/accept` (answers with the event) and `POST …/{id}/reject`, both with
  `version` (409 `event_proposal.version_conflict`, already decided 409
  `event_proposal.decided`). A proposal invites only people and agents of the system, at
  most 50 (422 `event_proposal.address_refused`, `event_proposal.too_many_attendees`).
- **Writing directly** (`create_event`, `update_event`, from level 3) into a space's
  calendar only if the space lets agents write directly, and only what every reader
  there may read (for a whole series the attendees of its single events and its
  organiser count too). "Her own" calendar is, for writing, only a calendar of her
  personal space: there only in her direct message alone with the agent and only after
  her approval, and then with her rights, limited to exactly that space. An event in a
  team calendar that she is merely invited to is not hers for this: it is written by its
  space's rule or not at all. A private event the agent sees only as "busy" stays
  untouched.
- **Inviting addresses** (`invite_external`, level 4, always with approval): only to her
  event in a calendar that is synced both ways with Google and whose link is in order
  (not too large, not gone); Google sends the invitation, for an event not yet sent with
  the next sync. An agent writes into a linked calendar at all only through her link in
  both directions that is in order; otherwise `calendar.read_only`.
- **AI mark**: Every event a run creates, an accepted proposal too, carries `by_agent`
  (`EventOut`; which run stays in the database; the event dialog shows "Made by an
  agent"). For a private event, only whoever sees it in full sees the mark. A single
  event and the part that "this and following" splits off take it over from the row they
  come from, even if a person or an import creates them (module review M10c, A-4). If a
  run changes an event (`update_event`), no mark stays on the event: it changes it as the
  person; the evidence is her approval (where needed) and the run's log.
- **Outward** (I18): A linked calendar is the data location `external`. If a run has
  read a space whose AI policy does not allow that, it writes nothing into a linked
  calendar and invites no address; what it writes elsewhere has `copy_out = false` and
  does not go out as a mirror copy until a person changes the event (then `true` again).
  A run never sets `copy_out` back to `true`, it only lowers it; for a series this
  reaches all its single events and split-off parts, also those that come into being
  later: a new single event (also from an import) and a split-off part take over
  `copy_out` from the row they come from; only a person's change frees the rows she
  writes (module review M10c, A-1). An accepted proposal keeps what the run recorded for
  it.

## Calendars over `/mcp`

Since M10 Task 20, external clients (Claude Code, Codex) read calendars over `/mcp` with
an access token: `list_calendars`, `list_events`, `read_event`, read only and only in the
token's spaces that the person belongs to (never through the admin right), without
spaces whose AI policy excludes the data location of `/mcp`. Private events are always
only "busy" there, for their organiser too; events the person sees only as an attendee,
and mirrored calendars, do not come at all; `find_free_time` and any writing do not exist
there (details in [`MCP.md`](MCP.md#calendars-read-only)).

## The person's time zone

In the profile every person chooses their time zone (IANA name, or "Not set";
`PATCH /api/auth/me` with `time_zone`, `null` clears it, an unknown name is 422
`users.invalid_time_zone`; the change is in the audit like the language). It is read by
the working hours of the search for a time and by the all-day events in her
availability, and the calendar page shows its days and times in it (if none is given, in
the browser's zone); the page names the zone ("Times in Europe/Berlin."), and if the
browser is set to another one, it says so with a link "Change in your profile" (so
whoever travels keeps seeing the times of their own zone until they change it in the
profile). Automatic tasks set up in words run in it too. When a person without a time
zone is signed in, the app itself stores the browser's for her, on whatever page she is;
this happens once per browser: if the app in this browser has already seen a stored zone
or stored one itself (even if she left before the answer), a zone cleared in the profile
is not set again here. Another browser sets it again the first time she is signed in
there; this is intended (the reminder lives in the browser). If the server refuses the
browser's zone (422), the app does not try again in this browser; a conflict, a limit or
an outage tries again the next time the app is opened. A tab nobody is using stores
nothing.

## The calendar page

- **Opening it:** "Calendar" in the sidebar under "Work" (`/calendar`) shows the
  calendars of your own spaces. From a space, "Calendar" in its view bar shows the
  same page within the space, filtered to it, below the space's tabs
  (`/spaces/<id>/calendar`; `/calendar?space=<id>` leads there); for admins outside the
  space this is the named, audited way. "All my calendars" leads to one's own.
- **Four views:** month, week, day and agenda (30 days from the chosen day). The view
  and the day are in the address (`view`, `date`); "Today", "Previous period" and
  "Next period" page through. Weeks begin by language (German: Monday, English:
  Sunday). The page shows times in the person's time zone (profile, without one the
  browser's, see "The person's time zone"), names it under the title and asks for the
  period in it (`time_zone`); all-day events stay on their days in every zone.
- **Calendar list:** grouped by space, with a colour and a switch to show and hide
  (remembered in the browser). "read only" is shown on calendars whose space gives you
  only the reading role, and on calendars from external accounts; a subscription is
  marked "subscription" (only the server fills both, see "Managing calendars in the
  interface"). Hiding filters what is already loaded: the page does not ask for the
  period again and sends no `calendar_ids`, so events from calendars the list does not
  hold stay too (they are called "Calendar"). As long as the spaces' names are not
  loaded, the list guesses nothing: a default calendar is then called "Default
  calendar", without "read only"; if loading fails, the error with "Try again" stands
  above it.
- **Month:** at most three lines per day, events first, below them at most one overlay
  in what the events leave free; the rest counts towards "+N more" (opens the day).
  Keyboard: the arrow keys choose a day (past the edge the month pages on), Home and
  End jump to the edge of the week, Enter opens the day (the hint stands below the grid
  and is its description). An event across midnight shows its start time only on the
  first day, then "until 02:00" on the last and "continued" in between (likewise in
  the week's all-day row). **Week and day:** at the top a row for all-day and multi-day
  events, below it the hours; events at the same time stand side by side. **Agenda:**
  days as headings, further events with "Load more events".
- **Events:** every event is a button with a full name (title, time, calendar; an
  all-day one also names its day). An event you see only as busy is called "Busy" and
  shows no title. The eight colours have at least 3:1 against the page and the event
  background in the light and dark design. A click opens the event (see "The event
  dialog"). The search in the header finds titles you can see.
- **Loading and limits:** the page loads the period page by page (100 occurrences
  each) and shows what is already there. The server refuses more than 2,000
  occurrences in one period (`calendar.window_too_dense`); the page then suggests a
  shorter view (week or day) or a single space, keeps what it has already loaded, and
  does not ask for such a refusal (4xx) a second time. When paging, the view stays as
  it is until the new period is there ("Loading …" in the status line); it says "No
  events" only once the period has answered and no overlay stands in it either.
- **Overlays:** below the calendar list, "Show in the calendar" switches ticket due
  dates, sprints and (with `ai.use` or `agent.manage`) automations on and off by kind
  (remembered in the browser, all on at first); a kind switched off is not asked for,
  no kind on: no request. They are shown dashed with a symbol (in the month after a
  day's events, at most one line; in week and day in the all-day row; in the agenda
  below the day; a sprint stands on its first day and once in each further week), each a link: to the ticket (`/tickets/<number>`), to the sprints of
  its space or to the automation; the name says what it is ("ticket due", "sprint,
  Nov 30 – Dec 11", "next term of an automatic task" with the time). In the space filter
  the page shows only those of the space, during a title search none; the agenda shows
  them only up to the last loaded day as long as further events are left to load. They
  reload live when a ticket, a sprint or an automation changes (`ticket.*`,
  `sprint.changed`, `automation.changed`, ids only).
- **Live:** when a calendar or an event in a space changes, the page reloads the
  affected lists and periods (`calendar.changed` with space and calendar, ids only); an
  invitation (`event.invited`) reloads all calendar views. A calendar itself reports
  when it is created (also as a subscription or link), changed (name, colour, zone; a
  link released with its events kept, or a new mode of the link) or archived (outbox
  `calendar.created`, `calendar.updated`, `calendar.archived`, review M10c-C-4).

## The event dialog

- **Opening:** a click on an event shows it with time, location, calendar, description
  (plain text), series or individually changed series occurrence, "Private", the
  attendees with their answers and, for whoever is invited, the buttons "Accept",
  "Maybe" and "Decline". Whoever sees an event only as busy gets "Busy" and nothing to
  change.
- **Creating:** "New event" stands at the top of the page as soon as you may write in
  one of the calendars shown (author role in the space, `calendar.write`), and offers
  only such calendars; subscriptions and calendars of external accounts never. The
  event begins on the chosen day at 9 o'clock in the person's time zone (profile,
  without one the browser's; see "The person's time zone"); title, all-day, start and
  end (a moved start takes the end with it), time zone, recurrence, location,
  description, status, "Show as busy" (all-day events are free by default) and
  "Private". You give attendees right away; they are saved after the event is created.
  If that fails, the event stays created and the dialog says so (no second event).
- **Changing and moving:** the dialog shows "Edit" and "Delete" only with the author
  role in the space and full sight, and never on events of a subscription or external
  account; if the server answers with `event.private`, it offers no editing. Events
  are moved through the times, not by dragging. For a series the dialog asks on saving
  and deleting "This event only", "This and all following" or "All events of the
  series". "All" moves the whole series by as much as the opened event was moved. If
  the start moves to another day in doing so (or with "This and all following"), the
  rule moves along (the server does this, see above; a series with a fixed count keeps
  its total from here on too). If a series changes between all-day and with a time of
  day, the dialog sends its rule with the end in the new kind (a date, or the end of
  that day in the zone). If you changed the recurrence yourself, the dialog sends it:
  weekdays and the last day move by as many days (unless you chose them yourself), the
  day of the month or weekday in the month comes from the new start; if the start
  stays on its day, it stays as it was; such a rule counts whole from "This and all
  following". A new recurrence never applies to a single event ("This event only" is
  then locked); with "This and all following" and "All" with a new rule or new times
  the dialog asks the server beforehand (`dry_run`) how many individually changed
  events and deleted occurrences will be dropped, and names the number before saving.
  Only whoever organises the event, or whoever has `calendar.manage`, changes the
  visibility ("Private").
- **Series editor:** daily, weekly on chosen days, monthly on the day of the start, on
  its n-th or (in the last week of the month) last weekday (a fifth weekday is always
  "the last"; a rule only on the fifth is called "Custom rule"), yearly; each with
  "Every N …" and an end never, on a day or after a number of events. Single extra
  dates (`RDATE`) do not exist in the editor: a series with them, or with a rule the
  editor cannot show (say from an import), is called "Custom rule" and stays unchanged
  on saving as long as you choose no other recurrence (then its extra dates are
  dropped too). The end "on a day" is the last day on which an event can begin; for a
  series split off (it ends one second before the split) that is its last event before
  the split.
- **Changed at the same time:** the opened event shows its times as they are now: if
  someone else moves it while it is open, the dialog shows the new time (a single
  event from its stored state, a series occurrence from the page's period, found by
  its identifier in the series). If a series occurrence has meanwhile become an
  individually changed one, the dialog shows its own state: title, location, text,
  attendees, answer and reminders of the exception (an open form keeps the input and
  offers "Load current version"). If it no longer exists as it was (deleted, or the
  series moved so that no event stands in its place any more), the dialog says "This
  event no longer exists as it was." and offers "Close". The form works with the event
  and its times as they were when the form was opened; a refresh in the background
  deletes no input. If someone changes the event or the opened times move meanwhile,
  the form says so and offers "Load current version" (input is lost, the new times are
  loaded too); nothing is ever saved from times you have not seen. A series occurrence
  takes its times from the page's period and its state from the event itself; the two
  answer separately. That is why "Edit" (and reloading too) opens it only once the
  period was read after that state: until then the page asks for the period again and
  says "The calendar is being reloaded; the form opens afterwards."; if that fails, it
  says so and opens nothing ("Edit" again tries once more). If the server answers
  saving or the preview calculation with 409 `event.version_conflict`, the dialog
  loads the current version, shows it in the form and says so; likewise when
  answering.
- **Attendees:** "Edit attendees" searches people and (with AI access) agents in the
  directory (whoever has `directory.read`, so not guests) and takes addresses with an
  optional name, each "Required" or "Optional". The list is saved as a whole; on a
  series it applies to all its events. An address outside the system shows as "not
  delivered": no invitation goes out from here; to pass it on you download the event
  with "Download as .ics file" (at the bottom of the dialog, see "Export").
- **Activity:** an invitation there has the same answer buttons. Before
  answering, the page reads the event; if its time has changed since the entry, it does
  not answer but asks you to check the new time. Invitations and reminders name their
  time in the same zone as the calendar page (the person's time zone) and, if the
  browser is set to another one, the zone as well ("11/23/2026, 18:00 (time zone
  Asia/Tokyo)"). "Open" on an invitation, an answer or a reminder opens the event on
  its day in the calendar (a reminder the occurrence it reminds of; the address names
  it with `event` and `occurrence`, and the page takes both out once it has opened
  it). An invitation to a series opens its next event from now (an individually moved
  one too), for a series that has ended its last; it is searched among your own events
  of its calendar up to two years ahead or back. If none is found, the series opens as
  such (content, attendees, answer, without the time of a single event), never its
  first event, which may no longer exist. "Open" on "Subscription paused" opens the
  calendar of its space with the subscription's dialog (`subscription`).
- **Keyboard:** when you close an event or "New event", the focus is back on the
  button that opened the dialog; if it no longer exists (the event was moved or
  deleted), on the heading of the period. When Enter opens a day of the month (or a
  click on a day of the week), the focus is on that day's heading.
- **The day the clock goes back:** a time of day that the clock shows twice on that
  day names its zone time ("02:30 CEST–02:30 CET"); in week and day an event is at
  least as tall as it lasts. The form compares start and end as instants and keeps the
  opened ones as long as their fields show them; a typed doubled time of day is the
  first, as the server reads it.
- **Reminders:** below the opened event are your own reminders (for every event of
  your own lists, also one seen only as busy): up to three, each "At the start", 5,
  10, 15 or 30 minutes, 1 or 2 hours, 1 or 2 days or 1 week before (a time set
  otherwise stays selectable), none twice; "Save reminders" sends them with the event
  version read. On 409 the dialog reloads the event, keeps the selection and asks you
  to save again. If the event does not count as one of your own lists (404), the
  section is missing. When creating, the dialog sets none; the server's default
  applies.
- **Availability:** whoever has `directory.read` sees, when creating and changing,
  below the fields the availability on the event's first day in its time zone (a zone
  the browser does not know, in the browser's): per person a row from 0 to 24 o'clock
  (the scale follows the real hours, also on 23- and 25-hour days) with their busy
  times as bars without a title and the event itself outlined, plus in words "Free at
  the chosen time" or "Busy at the chosen time" and, for screen readers, the list of
  busy times. Asked are the organiser (when creating, "You") and the invited people
  and agents who have not declined, at most 50; agents are called "Agent, always
  free", a person with too dense a calendar "Not computable", one the directory does
  not show "Availability not known"; addresses outside the system stand below without
  availability. Every day the event touches is asked (at most 62), and "Free" or
  "Busy" stands only when the answer covers the whole event and belongs to the times
  in the form (after a change only once asked again). When changing, the dialog sends
  the event as `except_event`, for an occurrence of a series also that occurrence
  (`except_occurrence`): it makes nobody busy itself, the series' other occurrences
  do, and "Find a time" also offers its previous time. Every query counts towards the
  limit (60 in 10 minutes): the page asks once per period and list of people and keeps
  the answer for a minute; on 429 it says so and offers "Try again".
- **Find a time:** searches common free times of the same people: duration in minutes
  (at first that of the event, else 60; a multiple of 5 up to 1,440, else the dialog
  says so without asking), period (at first 14 days from the event's day, at most 62;
  the search starts no earlier than now, rounded up to 5 minutes, and if the whole
  period is over, the dialog says so without asking), working hours (at first 9 to 17
  o'clock) and "Weekends too", in the event's zone. "Search" asks anew every time
  (nothing from an earlier search), "More suggestions" fetches the next page; whoever
  has too dense calendars is listed as "Not considered". A chosen suggestion becomes
  the event's start and end (an all-day one gets times of day; when creating and for
  single events a weekly rule moves along to the start's weekday).

## Managing calendars in the interface

What the following sections say about the interface, the calendar page offers like
this (only what you have the right for; without any right the menu and button are
missing entirely):

- **"Manage calendars"** at the top of the page: "New calendar …" and "Subscribe to a
  calendar …" (both in a space you moderate, `calendar.moderate`; your own personal
  space first, as "My space") and "Feeds …" (with `calendar.feed`).
- **Per calendar** a menu "Actions for <name>" in the list: "Export as .ics file" (a
  link to the export, for every reader), then with `calendar.moderate` "Import events
  …" (only own calendars, no subscriptions), "Manage subscription …" (only
  subscriptions), "Edit …" and "Archive …" (never a default calendar).
- **New calendar, Edit:** space, name, one of the eight colours (each with a name,
  never only the colour) and time zone. Editing sends only what has changed against the
  opened state, with its version; a default calendar keeps its name as long as the
  field stays empty; once a default calendar has been given a name, the dialog refuses
  an empty field with a sentence and sends nothing (the interface cannot empty a name
  again). If someone has changed the calendar meanwhile (409), the dialog says so and
  offers "Load current version": the input stays, the dialog names the fields the other
  person changed, saving then happens on the new version, and what the other person
  changed is not written back. 409 `calendar.limit` ("at most 20 calendars") and
  `calendar.default_kept` are said in words; archiving asks first and says that the
  calendar's events are deleted for everyone, attendees too (likewise when ending a
  subscription).
- **Import:** choose an `.ics` file, "Import". The result names created, updated and
  unchanged events and, under "Not taken over", every code in words with its count (an
  unknown one: "Skipped with the code <code>."). Too large (413), another import at the
  same time (429 `calendar.import_busy`) and too costly (`calendar.import_too_costly`)
  have sentences of their own. "Import another file" starts again.
- **Subscribing:** address (`webcal://` works, the server makes `https://` of it),
  space, name, colour, time zone. Afterwards the page shows **only the host** of the
  address, never the whole address. "Manage subscription …" shows the state ("Active",
  "Paused since …", "Not fetched yet"), the last successful fetch (or "none yet"), the
  next one, failed fetches in a row and the last error in words
  (`subscription.http_<status>`: "The address answered with HTTP status <n>."). As long
  as a fetch is due, the dialog asks again every 5 seconds; if one is due only later, it
  asks again at that time (at most one hour ahead). The page keeps the address nowhere
  once its dialog is closed. "Fetch now", "Pause"/"Resume", "Change address" (the new
  address replaces the old one entirely) and "End subscription …" (asks first). A 409
  offers "Load current version". Without `HERD_SECRET_KEY` the dialog says that
  subscriptions need the installation's key.
- **Feeds:** "Feeds …" lists your own feeds with calendar (or "My events"), "Busy times
  only", creation and last fetch ("never"), and revoked ones with their date. "New
  feed": calendar (first "My events", then the calendars of your own spaces), "Busy
  times only" and, for whoever has set up an authenticator app, its current code (as
  for access tokens). Afterwards the dialog shows **one single time** the address, the
  user name (the feed's id; the program may send any name) and the token as the
  password, each with "Copy", and says that it will not be shown again; "Done" forgets
  it (also in the page's cache). Whoever closes the dialog otherwise (Escape, clicking
  beside it) is asked first. "Revoke feed "<name>"" asks first. A missing key, ten
  feeds and a missing code are said in words.
- **Administration:** "Calendar settings" (`/admin/calendar`, `calendar.manage`)
  switches "Connect one's own calendars" (`sync_enabled`) and "Feeds for other calendar
  apps" (`feeds_enabled`); only what you switched yourself is saved, with the version.
  After a 409 the page shows the other switches as they stand now and does not write
  them back. Switching feeds off asks first, because it ends every feed (only when you
  switch them off yourself; if saving fails, the reason stands in the dialog). After
  saving, your own rights apply at once (say "Feeds …").

## Import and export (iCalendar)

### Export

- **One event:** `GET /api/events/<id>.ics` (whoever may fetch the event by id, else
  404 `event.not_found`; an admin on the named way, with an audit). A series comes with
  its exceptions. An exception always comes alone, as a single occurrence of its series
  (RFC 5545 "detached instance"): the series' UID (whoever sees it only as "Busy": her
  own UID for this series) and `RECURRENCE-ID` in the series' form, never a series of
  its own. Whoever reads the file in replaces only this occurrence with it. Meant for
  passing on to addresses outside the system.
- **One calendar:** `GET /api/calendars/<id>/export.ics` (`calendar.read`; an admin
  outside the space on the named way, with an audit). The file is streamed, page by
  page (200 series per page) on a reading session of its own that lives as long as the
  response; the request's transaction has ended before the first byte, and each page
  gives its connection back as soon as it is loaded, before its first piece is sent: a
  slow receiver holds no connection of the pool. The file name is the calendar's name
  (a default calendar: the name of its space).
- **No cache:** both exports and every feed answer with `Cache-Control: no-store`; no
  browser and no proxy keeps the file.
- **Content:** one `VTIMEZONE` per zone (1900–2399), `SEQUENCE` (rises with every change
  of time, series or status, not with title or text), the organiser from outside
  (`ORGANIZER`, only when the event comes from a file with one), the addresses as
  `ATTENDEE` with their answer and the exporter's **own** reminders as `VALARM` (never
  those of others). People and agents as attendees are not in the file (they have no
  address there). `DTSTAMP` is the moment of the export.
- **Private events:** whoever sees a private event only as "Busy" gets only its times,
  `TRANSP`, `CLASS:PRIVATE` and the status, under a UID made for her
  (`<32 hex>@busy.invalid`, HMAC under `HERD_SECRET_KEY` with her id: the same in every
  one of her exports, different for every other person, never the real UID). Without
  `HERD_SECRET_KEY` this UID does not exist: the calendar export leaves such events out
  and names their count in the header `X-Herd-Calendar-Omitted`; the export of a single
  such event is 503 `calendar.secret_key_missing`. Never a copy with content. An
  exception she does not see at all is missing like a deleted event (`EXDATE`). The
  organiser and attendees see the event in full.
- **Admins:** if the calendar export shows an admin private events of others in full by
  admin right, each of them is in the audit (`calendar.private_read`, once per admin,
  event and day) before the first byte is sent. A private event that was added only
  during streaming goes to him only as "Busy".

### Import

`POST /api/calendars/<id>/import` with the `.ics` file as the body (`Content-Type:
text/calendar`), right `calendar.moderate`. The answer counts `created`, `updated`,
`unchanged` and, under `skipped` per code, what was not taken over (once per event,
exception or value). An import is one transaction; each event in it has a savepoint,
a refused one leaves nothing behind, the others stay.

- **Limits:** at most `HERD_CALENDAR_IMPORT_MAX_BYTES` (default 5 MiB, 1 KiB to
  100 MiB; beyond that 413 `calendar.import_too_large`) and 5,000 events (the rest:
  `ical.over_limit`). The file is accepted only after the rights check; while it
  arrives, is scanned (`HERD_CLAMAV_ADDRESS`, a find 422 `attachment.rejected_by_scan`)
  and is read, the request holds no database connection.
- **Reading in a child process:** the file is read in a process of its own, at most two
  at a time per API process (up to four more wait, each at most 10 seconds), with
  counted work and in addition under a CPU limit of `HERD_CALENDAR_PARSE_CPU_SECONDS`
  (default 20, 1 to 300) and 1 GiB of memory; the process gets no environment variables
  except `PATH` and `LC_ALL`. If it exceeds them or breaks off, the import is 422
  `calendar.import_too_costly` and writes nothing.
- **Writing, one after another:** per API process at most one import writes at a time
  (up to four more wait, each at most 10 seconds, without a database connection).
  Whoever gets no place receives 429 `calendar.import_busy` with `Retry-After: 5`, and
  nothing is written. The checks of each event run in a helper thread; between two
  events the import waits for the database, so that the process serves other requests
  meanwhile.
- **Settings:** both only for the API, with a default (in both Compose files; in the
  chart `calendar.importMaxBytes` and `calendar.parseCpuSeconds`). An ingress or proxy
  in front must accept bodies of this size on `/api/calendars/*/import`.
- **Duration:** an import writes about 10 ms per event (measured: 5,000 simple events in
  about 50 seconds, longer with attendees and exceptions; a file that changes nothing
  takes as long too). A proxy with a 60-second read time (nginx's default) breaks off a
  large import, and it is rolled back entirely. So raise the proxy's read time for
  `/api/calendars/*/import`, say `proxy_read_timeout 300s;` (ingress:
  `nginx.ingress.kubernetes.io/proxy-read-timeout`).
- **Matching by UID:** a series with the file's UID is overwritten (content, times,
  exceptions, addresses, your own reminders), unless the importer does not see it and
  each of its exceptions in full (`ical.private_untouched`, never overwritten) or the
  file changed the visibility of an event she neither organises nor administers
  (`ical.visibility_organiser_only`). A file that changes nothing counts as
  `unchanged`. Any other UID, also that of a deleted event, becomes a new event,
  organised by the importer; the file's organiser is kept as `organizer_email` (visible
  in the event, `ORGANIZER` again on export; exceptions and split-off parts of such a
  series keep it too).
- **Times in UTC (`…Z`):** a single event whose start the file writes in UTC gets the
  calendar's time zone when created and keeps the file's instant, also in the second
  hour of a clock change that the clock shows twice (otherwise such an event would come
  back an hour earlier). If it overwrites a stored event with a time of day (an
  exception too), that event keeps its time zone: with equal instants nothing changes,
  otherwise only the instants. So whoever imports a calendar's export again changes
  nothing (no new version, no higher `SEQUENCE`, no reset answers), also for events in
  UTC.
- **Single occurrences without a series:** if the file holds an occurrence
  (`RECURRENCE-ID`) without its series, say the export of an exception or an invitation
  to one occurrence, it becomes the exception for this occurrence of the stored series
  with the same UID in the calendar; the series itself stays as it is. If the series is
  not in the calendar: `ical.override_orphaned`; if the file names an occurrence the
  series does not have (or has deleted): `ical.override_unmatched`; if the importer
  does not see the series in full, it is `ical.private_untouched` before that, whichever
  occurrence the file names. The same rules apply as for exceptions within a series
  (full sight, visibility, time check, reminders).
- **Exceptions from the file** take over the attendees, answers and reminders of their
  series when created, like one created in the app; if it lies at another time than the
  occurrence it replaces, the answers go back to "open" and the attendees are told (as
  when changing "this event only"); they are told of a cancelled one likewise; a new
  private exception (`CLASS:PRIVATE`) of a series that is not private is created only
  by the organiser or an admin (else `ical.visibility_organiser_only`).
- **What is taken over:** `ATTENDEE` become addresses (never delivered, `not_sent`;
  more than 100 or too long addresses: `ical.attendee_dropped`; upper and lower case
  count as in the database, `lower()`), `VALARM` replace the importing person's
  reminders of this event (not for agents); an event without `VALARM` leaves her
  reminders of it as they are (files from outside seldom have any), the file's
  `SEQUENCE` (for a new event as in the file, otherwise at least one more than stored
  when the time changes). Every event goes through the same checks as when creating
  (times, rule, overlap); what they refuse counts as `ical.too_long`,
  `ical.series_overlaps`, a rule code or `ical.event_refused`. If the database refuses
  an event (a constraint the checks do not know), only that event is dropped
  (`ical.event_rejected`); any other database error makes the whole import fail. For
  every code there is a text in German and English (`calendars.importSkipped`).
- **Work:** what the checks of all events of a file go through is counted (about one
  million steps per second, 10 million per import); once that is used up, the event and
  all later ones are `ical.over_budget`. An event whose times are already stored that
  way costs only its row and is not checked again; an endless rule with at most one
  occurrence per period (weekly on one day, yearly on one date) checks only its first
  two occurrences. So 5,000 endless weekly or yearly series (birthdays) fit into one
  import, also repeatedly.
- **Audit:** `calendar.imported` (target the calendar, plus only the counts); an
  admin's access to another space is in the audit once per import. If the UID meets a
  private event that an admin sees in full only by admin right, the import has read it
  (`unchanged` alone reveals that the file equals it): `calendar.private_read`, even if
  the event is refused afterwards; an overwrite also `calendar.admin_write` with the
  kind `import`.
- **Counts:** towards the write limit and the upload limit per person
  (`HERD_UPLOAD_RATE_PER_MINUTE`).

## Feeds (fetched by other calendar programs)

A feed is an address of its own under which a calendar program (Thunderbird, Apple
Calendar, Nextcloud) regularly fetches your own events as `.ics`. Google Calendar and
Outlook cannot do this: they subscribe only to addresses without sign-in, that is with
a secret in the address, and the system does not allow that (question J2).

- **Switch:** feeds exist only as long as an admin has switched them on
  (`PUT /api/admin/calendar-settings` with `feeds_enabled`, right `calendar.manage`;
  off by default, because data leaves the house; every switch is in the audit as
  `calendar.settings_set`). Then every active person except guests has the right
  `calendar.feed`. **Switching off ends every feed** of the organisation (like a
  revocation, once in the audit as `calendar_feed.ended` with the count): if an admin
  switches feeds on again, no old token comes back, not even a leaked one; every person
  makes new ones. Whoever is making a feed just as they are switched off gets 403
  instead of a feed that would be left over.
- **Creating:** `POST /api/calendar/feeds` with `calendar_id` (a calendar of a space in
  which you are a member, else 404 `calendar.not_found`, for admins too) or without
  (`null`: **"My events"**, all events you organise or are invited to, across all
  calendars), plus optionally `busy_only` (busy times only). Whoever has TOTP switched
  on gives the current code (`second_factor_code`; without it 403
  `auth.second_factor_required`, wrong 422 `auth.second_factor_invalid`), as for an
  access token. At most **10 feeds per person** (revoked ones do not count; beyond that
  409 `calendar.feed_limit`). A busy-only feed needs `HERD_SECRET_KEY` (else 503
  `calendar.secret_key_missing`). The answer contains the token once (`secret`, begins
  with `herd_cal_`); only its SHA-256 is stored, nobody can show it again later.
- **Fetching:** `GET /api/calendar/feeds/<id>.ics` with **HTTP Basic**: the token as
  the password, the user name is arbitrary. The address contains no secret. The fetch
  needs no session and no CSRF header, does not count towards the write limit and
  answers 503 in maintenance mode like every request to `/api`. **Every refusal is the
  same:** a wrong or missing token, an unknown or invalid id, a revoked feed, a
  deactivated person, the switch off and a locked feed answer 401 with
  `WWW-Authenticate: Basic realm="calendar"` and without a body. Wrong tokens count per
  feed and sender address (IPv6 per /64) with the sign-in's limit per account
  (`HERD_LOGIN_RATE_LIMIT_PER_MINUTE`, per minute) and per sender address alone with its
  limit per address (`HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`, per minute); whoever reaches
  one is locked out of this feed (or of all feeds) from this address for a minute, even
  with the right token. Whoever takes another id at every attempt does not escape the
  limit; a few stale fetches behind the same address (say after feeds were switched off
  and on) do not lock its other feeds, though. Other addresses stay free. With the
  right token **30 fetches per feed in 10 minutes** are allowed; beyond that it answers
  429 with `Retry-After` (seconds until the next allowed fetch) and without a body. A
  calendar program asks every few minutes; even several devices on one feed stay far
  below; the limit meets only a fetch in a loop. It is checked only after the right
  token; a wrong token stays 401. `last_used_at` names the minute of the last fetch.
- **What a feed shows:** at every fetch, what the person may see at that moment, by the
  lists' rule (never by admin right, not for admins either): a feed's calendar with the
  events she reads as a member or is invited to; if she leaves the space, the feed is
  empty (and without a name). **Archiving a calendar ends its feeds**, so does removing
  a subscription, which archives its calendar (once in the audit as
  `calendar_feed.ended`, reason `calendar_archived`, with the count); a feed being made
  for it at that moment gets 404. Others' private events appear only as "Busy" (times,
  `TRANSP`, `CLASS:PRIVATE`, status), under a UID made for this feed
  (`<32 hex>@busy.invalid`, HMAC under `HERD_SECRET_KEY` with the feed's id: the same at
  every fetch, different in every other feed and in the export). A busy-only feed
  writes every event like that. Without `HERD_SECRET_KEY` such events are missing,
  never with content; if the key goes away after the feed was made, a busy-only feed
  answers (after the right token) 503 `calendar.secret_key_missing`, so that programs
  keep their last version instead of losing all busy times. Otherwise an event appears
  as in the export (time zones, `SEQUENCE`, addresses, your own reminders as
  `VALARM`). An occurrence you alone are invited to appears as that one occurrence (the
  series' UID, `RECURRENCE-ID`). Deleted events appear for 30 days with
  `STATUS:CANCELLED` and only their times, so that programs remove them; every UID
  appears once in the file.
- **Streamed** like a calendar's export (200 series per page, a reading session of its
  own, no connection open while the receiver reads).
- **List and revocation:** `GET /api/calendar/feeds` (your own, newest first, revoked
  ones for another 30 days) and `DELETE /api/calendar/feeds/<id>` (effective once,
  without effect afterwards; others' feeds 404 `calendar.feed_not_found`). Both work
  while the switch is off too. **If an admin deactivates a person or makes her a
  guest, her feeds are ended**; after reactivation (or with her old role) she makes
  new ones. Creating and revoking are in the audit (`calendar_feed.created` with
  calendar and `busy_only`, `calendar_feed.revoked`; never the token or its hash) and
  count towards the write limit; what a deactivation or switching off ends is in it once
  as `calendar_feed.ended` (reason `user_deactivated`, `role_guest`, `feeds_disabled` or
  `calendar_archived`, count, for a person the feeds' ids).

## Subscriptions (iCalendar addresses)

A subscription is a calendar of a space that the worker fills from an `.ics` address
(public holidays, a club calendar, a partner's calendar). Whoever has
`calendar.moderate` in the space (moderators and admins) may create, change, pause and
end it; everyone who reads the space may read it.

- **Creating:** `POST /api/spaces/<id>/calendar-subscriptions` with `url`, `name` and
  optionally `color` and `time_zone`. This creates a calendar of the kind
  `subscription` (`kind` in the calendar list; it counts towards the space's 20) and
  the subscription, which is due at once. The address is checked: `webcal://` becomes
  `https://`, otherwise only `https` (422 `subscription.url_not_https`), no user part
  (`subscription.url_credentials`), no private, local or link-local address
  (`subscription.url_private`, unless operations allows the host in
  `HERD_CALENDAR_ALLOWED_HOSTS`), at most 2,048 characters without spaces and control
  characters (`subscription.url_invalid`).
- **The address is secret:** it often carries a key. It is stored encrypted (`enc:`
  under `HERD_SECRET_KEY`; without a key 422 `secrets.key_missing`) and re-encrypted
  with `scripts/rotate_secrets.py`. No answer, log or audit names it; only its host is
  shown (`host`).
- **Reading:** `GET /api/spaces/<id>/calendar-subscriptions` (paged) and
  `GET /api/calendar-subscriptions/<id>`: `host`, `fetched_at` (last successful fetch),
  `next_fetch_at`, `failures` (failures in a row), `last_code` (why the last one
  failed), `paused_at`, `version`. Whoever does not moderate gets 403
  `auth.permission_denied`; whoever does not see the space, 404
  `subscription.not_found`.
- **Changing:** `PATCH /api/calendar-subscriptions/<id>` with `version` (else 409
  `subscription.version_conflict`) and `url` and/or `paused`. A new address is fetched
  at once (ETag and failures forgotten); `paused: false` resumes, also at once.
  `POST /api/calendar-subscriptions/<id>/fetch` makes it due at once (and resumes a
  paused one). All three also release the lease of a worker that stopped in the middle
  of a round (restart, rollout); a fetch still running then writes nothing more (review
  M10c-B-1). `DELETE …?version=` ends the subscription and archives its calendar (gone
  for everyone and emptied, like every archived calendar: no mirrored event stays).
- **Read only:** nobody writes into a subscription calendar except the subscription,
  not even an admin: creating, changing, deleting, inviting and importing answer 409
  `calendar.read_only`. Every person sets her own reminders of its events as usual.
- **Who organises the events:** the system (`organizer.type` `system`). That is why a
  subscription event makes nobody busy (availability, finding a time), reminds nobody
  without a reminder of their own and reports an invitation to nobody.
- **The file's private events** (`CLASS:PRIVATE`) are stored as private, with the system
  as organiser: everyone, the subscription's moderators too, sees them only as "Busy"
  (times without content); only an admin on the named way sees the content, and that is
  in the audit (`calendar.private_read`). A subscribed personal calendar thus shows its
  private events as blocks.
- **The calendar mirrors the file:** every fetch goes the same way as an import
  (matched by UID, the same limits, child process and work budget). An event whose UID
  the file no longer contains is deleted entirely, without a tombstone: with its
  exceptions, addresses, reminders and their notifications. Feeds then simply no longer
  carry it (no `STATUS:CANCELLED`). So a source that gives its events new UIDs at every
  fetch piles up nothing. Likewise an exception the file no longer names is deleted
  entirely (the series stays), and so is a series with no occurrence left: a source that
  moves other occurrences at every fetch piles up no tombstones either. An event the
  file still contains but that was left out (an unsupported rule, an unknown time zone,
  over 5,000 events, over the budget, refused when writing; also single occurrences
  without their series that were all left out) keeps its stored version. If an event of
  the file lacks a readable UID, nothing at all is deleted at this fetch; a broken line
  in an event with a UID does not hold up the deletion. An answer that is no calendar
  at all (an HTML error page) changes nothing (`subscription.not_calendar`). A calendar
  without events empties the subscription only when the answer before was empty
  already: the first empty answer changes nothing (outcome `unchanged`), so that an
  empty error answer of a server does not delete all events and people's reminders in
  one go. A fetch is not in the audit (it runs hourly); creating, changing and ending
  are (`calendar.subscribed`, `calendar.subscription_changed` with the field names,
  `calendar.unsubscribed`; ids only).

### The fetch in the worker

The worker fetches subscriptions in a loop of its own (`worker/calendar_fetch.py`),
never in the due loop: a host that does not answer holds up no reminder and no
automation.

- **When:** every `HERD_CALENDAR_SUBSCRIPTION_MINUTES` (default 60, 15 to 1,440) after
  the last successful fetch. A round takes at most two due subscriptions
  (`FOR UPDATE SKIP LOCKED`, leased for 10 minutes): two workers never fetch the same
  subscription at once, and another worker takes a crashed worker's subscription once
  the lease has run out. During maintenance the loop rests.
- **How:** through the egress guard (`core/egress.py`: public addresses only, except
  `HERD_CALENDAR_ALLOWED_HOSTS`; otherwise through `HERD_AI_EGRESS_PROXY` when set),
  with `If-None-Match` (304: nothing is read; a redirect to another host gets no ETag,
  and its ETag is not kept), as `User-Agent: to-herd-cats-ai/<version>`, at most three
  redirects (each checked anew, https only), 30 seconds per step and 90 seconds in all.
  The answer may be at most `HERD_CALENDAR_IMPORT_MAX_BYTES`, packed as well as
  unpacked; data after the end of a gzip or deflate stream and a cut stream are
  `subscription.encoding` (reading ends at once). It is read in the child process under
  `HERD_CALENDAR_PARSE_CPU_SECONDS` and written behind the same write gate as imports.
  While the host answers and the file is read, no transaction is open and no database
  connection is taken.
- **Failures** are stored as a code, never as the answer's text
  (`subscription.http_<status>`, `.timeout`, `.unreachable`, `.tls`, `.blocked`,
  `.too_large`, `.encoding`, `.too_many_redirects`, `.redirect_invalid`,
  `.not_calendar`, `.secret_unavailable`, `.error`, `calendar.import_too_costly`). The
  next attempt follows after 5, 10, 20, 40 minutes (at most after the interval). The
  fifth failure in a row pauses the subscription and reports it to the space's
  moderators in the activity (reason `calendar_paused`; with the host, never
  the address). Resuming (`paused: false` or "Fetch now") forgets the failures. A host
  outage of about 75 minutes (5 + 10 + 20 + 40) thus pauses a subscription until a
  moderator resumes it.
- **The ETag** is kept only when the file was written whole. If an event was left out
  (or the answer was the first empty one), it is dropped, and the next fetch reads the
  whole file again. Likewise after a new time zone of the calendar (the file's floating
  times were read in the old one).
- **The same answer again:** many servers send no ETag. That is why the subscription
  remembers, like the ETag, the SHA-256 of the last answer written whole; if the next
  answer is the same byte for byte, it is neither read nor written (outcome
  `unchanged`). A new address, a new time zone and a fetch that left out an event
  forget it.
- **If a moderator changes the subscription during a fetch** (new address, pause, a new
  time zone of the calendar), the result of that fetch is dropped. Likewise a fetch
  writes nothing if maintenance began meanwhile; its lease then runs out. Changing,
  archiving or ending while a fetch is writing waits until it is done (first the
  calendar, then the subscription, on every path) and does not fail.
- **Archiving the calendar** (`DELETE /api/calendars/<id>`) ends its subscription in
  the same transaction (the address is deleted; `calendar.unsubscribed`) and deletes
  its mirrored events.
- **Metric:** `herd_calendar_subscription_fetches_total{outcome}` with `fetched`,
  `not_modified`, `unchanged` (the first empty answer or the same answer as last time),
  `failed`, `paused` and `busy` (the write gate was full; the subscription comes back a
  minute later).
- **Network:** with `networkPolicy.enabled` (chart), `networkPolicy.aiEgress` must allow
  the worker the subscriptions' addresses (or the proxy).

## What admins see and what is in the audit

- **Lists are the same for everyone, admins too:** `/api/calendars` holds only calendars
  of spaces in which you are a member (open spaces through the role).
- **Other spaces only on the named way:** `GET /api/spaces/<id>/calendars`, fetching,
  changing or archiving a calendar by id. If an admin opens a team or personal space in
  which he is not a member this way, that is in the audit (`admin.access`, once per
  admin, space and day). If an admin creates a calendar in a person's personal space,
  her "My calendar" comes into being too.
- **Events likewise:** the window without `space_id`, the search and "My events" hold
  only events of spaces in which you are a member, and your own. An admin sees others'
  events through the window with `space_id=<space>` or by fetching an event by id; only
  there does he also see the content of private events (E4), and opening another team
  or personal space is in the audit.
- **Only their person writes in linked calendars** (module review M10b, A-4): an admin
  reads a person's linked calendar on the named way but writes nothing there, neither
  events nor attendees (409 `calendar.read_only` with `details.reason`
  `linked_elsewhere`): every event there would go to her provider as hers, and Google
  would invite its addresses in her name. The answer tells him nothing about the
  connection itself, neither its kind nor its state (re-check RC-M10b-4).
- **Private events by admin right are always in the audit:** if fetching a single event
  or the window with `space_id=` shows an admin the content of a private event that he
  would see only as "Busy" without admin right, `calendar.private_read` is written
  (target the event, plus only the ids of space and calendar; once per admin, event and
  day). This holds also when he is a member of the space or the space is open. Your own
  rights (organiser, ordinary readers) never write an entry.
- **Refused changes keep the audit:** if an admin's change in another space is refused
  (403, 409, 422, for calendars, tickets and sprints too) or the request fails
  otherwise, it rolls back; its `admin.access` entry (and a `calendar.private_read`) is
  then written once more in a short transaction of its own, for the look into the space
  has taken place. The services themselves never commit; a caller outside a request
  (import, agent step) calls `audit.kept.write` for this after its rollback.
- **Writing by admin right is always in the audit:** if an admin changes or deletes an
  event that he could not write without admin right (another's private event, or
  without the author right in the space), `calendar.admin_write` is written per write
  (target the event; plus the ids of space and calendar, the kind `update`/`delete`,
  `scope` and the names of the changed columns, never their values). This holds also
  when only an exception that the series' change writes along with it is visible by
  admin right alone. A change that changes nothing writes no entry.
- **The switches for sync and feeds** (`PUT /api/admin/calendar-settings`, right
  `calendar.manage`; a switch left out stays) are in the audit
  (`calendar.settings_set`) when they change; switching feeds off ends all feeds
  (`calendar_feed.ended` with the count).
- **Admins' feeds** hold only what their lists hold: no calendars of other spaces,
  others' private events only as "Busy".
- **Connected calendars** (Task 13c) belong wholly to their person: others' accounts,
  links and conflicts answer 404 to admins too, like an unknown id. The administration's
  overview (`GET /api/admin/calendar/accounts`) shows only state, codes and counts. In
  the audit: `calendar.account_connected`, `calendar.account_disconnected`,
  `calendar.copy_target_set`, `calendar.linked`, `calendar.link_changed`,
  `calendar.unlinked`, `calendar.sync_paused`/`calendar.sync_resumed` (with the
  count), plus `connector.created`/`connector.secret_set` of the access, only with ids,
  provider, mode and counts.
- **Further entries in the audit**, all only with ids, counts, field names and codes,
  never with titles, addresses or passwords:
  - import: `calendar.imported` (target the calendar, plus only the import's counts);
  - feeds: `calendar_feed.created` (calendar or "My events", `busy_only`),
    `calendar_feed.revoked`, `calendar_feed.ended` (ended without the person: switch
    off, person deactivated or a guest, calendar archived; with reason and count);
  - subscriptions: `calendar.subscribed`, `calendar.subscription_changed` (the names of
    the changed fields), `calendar.unsubscribed`; a subscription's address is never in
    the audit, only its host in the interface;
  - connected accounts: `calendar.account_paused`/`calendar.account_resumed` (the
    person's own pause) and `calendar.account_identity_relearned` (an account's
    identity was learned anew under a new key, say after a restore without the old
    `HERD_SECRET_KEY`).
- **Only its person writes into a linked calendar** (M10b-A-4): what comes into being
  there goes to her provider under her name (with Google, with invitations to the
  attendees). That is why a calendar of the kind `external` refuses every change to
  events and attendees from everyone else, also from an admin on the named way: 409
  `calendar.read_only`. An admin still sees her events there (with an audit, see
  above); everyone may keep their own reminders.

## Write limit

Creating, changing and archiving a calendar, creating, changing (also with `dry_run`)
and deleting an event, saving the attendees, an answer to an invitation, saving your
own reminders, an import (it counts towards the upload limit as well,
`HERD_UPLOAD_RATE_PER_MINUTE`), creating and revoking a feed, every change to a
subscription (also "Fetch now") and to connected calendars (connecting, a new password,
"Sync now", linking and unlinking a calendar, mode, disconnecting, dismissing a
conflict, the administration's calendar apps) count towards the write limit per person
(`HERD_WRITE_RATE_PER_MINUTE`, beyond it 429 `rate.limited` with `Retry-After`; see
[`SECURITY.md`](SECURITY.md)), like pages and messages. Reading does not count, nor do
the queries for availability and free times (they have their own limit, see
"Availability and finding a time"); the switch for sync and feeds, as a setting of the
administration, does not count either.

## Access to external calendars (foundation)

A connected external calendar (from Task 13c) uses M8's connectors and OAuth apps with
the purpose `calendar` (`connectors/purposes.py`): the access belongs to the person
(personal, never shared, never on an MCP server); whoever has `calendar.sync` may
connect (no `ai.use` needed: the calendar works without AI), whoever has
`calendar.manage` administers the Google app. The redirect address at the provider is
the app's (`/api/ai/oauth/<id>/callback`); afterwards the browser goes to
`/calendar/accounts?status=…`. The request to Google carries `access_type=offline` and
`prompt=consent` from the purpose. An access is used only for its purpose; if an
endpoint of a calendar app changes, its accesses lose their tokens (revoked at the old
provider) but remain with their accounts (see "Managing connected calendars"). The AI
administration never shows calendar accesses and apps.

- **Origin:** an access with a password (CalDAV) is created for one origin,
  `https://host[:port]` in exactly one spelling (`connectors/origins.py`, the same one
  M8 uses to recognise a server that moved): https only, the host lower-cased and
  checked (international names IDNA-encoded, no spaces or special characters, IPv4
  only in dotted notation, IPv6 in square brackets), port 443 dropped. Anything else is
  422 `connector.origin_invalid`; an empty password or one of spaces only 422
  `connector.secret_invalid`.
- **Return without a session:** if the session ends during consent at the provider, the
  browser still lands on `/calendar/accounts?status=invalid` (the purpose of the app
  whose redirect address was hit), not on the AI page. That a calendar app's redirect
  address answers so differently from an unknown id is intended (see
  [`MCP.md`](MCP.md), OAuth).
- **Names:** the calendar app's name shares the name space with the organisation's MCP
  apps (409 `oauth_client.name_taken`, see [`MCP.md`](MCP.md)). So a calendar app
  should not be named like a catalogue entry ("GitHub", "GitLab").
- **Going below the migration** `d5f8a1c3e7b9` deletes all calendar accesses and
  calendar apps (otherwise they would count as MCP accesses); after migrating up again,
  people connect anew.

## Sync of connected calendars (core)

The sync (Task 13b) mirrors an external calendar (Google, CalDAV) into a calendar of
its own of the kind `external` in the person's personal space; its events are in
Postgres, so rights, availability, reminders and tools apply as everywhere.
"Managing connected calendars" describes connecting, choosing calendars and the
conflict list; "CalDAV" (Task 15) and "Google Calendar" (Task 14) describe the
providers. The tests also run against a provider in memory.

- **Tables:** `calendar_account` (person, provider, her access with purpose `calendar`,
  confirmed origins, state `active`/`needs_reconnect`/`failing`/`paused`, when due, the
  earliest time again (`not_before`: the provider's request to wait or a pause after
  failures), lease, failure counter, last failure code), `calendar_link` (one calendar
  per remote calendar, mode, sync token, the next page of an interrupted read, the
  number of full reads, `ok`/`too_large`/`gone`), `calendar_event_link` (remote id and
  generation, ETag, content hash of the last reconciled state, which full read last
  saw it, whether the person organises the event there, state
  `pending`/`synced`/`dirty`) and `calendar_sync_conflict`. If the person or her access
  is deleted, account, links and conflicts go with them (foreign keys). A linked
  calendar is not archived as long as it is linked (409 `calendar.unlink_first`);
  unlink it first.
- **Mode per link:** `two_way` (changes go both ways), `read_only` and `busy_only`:
  there the calendar is read only here (409 `calendar.read_only`; your own reminders
  stay) and nothing is sent; taking a link out of `two_way` makes the calendar be read
  anew, so that no unsent change from here stays forever. A `two_way` link in the state
  `too_large` or `gone` is read only too (M10b-A-5): it is neither read nor sent, so it
  takes nothing here any more (409 `calendar.read_only`, the state in
  `details.state`), is no target for invitations (a target that becomes so is cleared
  and is in the audit) and holds no tombstones; `busy_only` stores of a remote event
  only times, status and "busy", no title, location, text, attendees or alarms.
- **Who writes there (module review M10b, A-4/A-5):** only the person the link belongs
  to writes events of a linked calendar, and only as long as it is `two_way` and `ok`.
  An event there goes to her provider as hers, and Google invites its guests in her
  name; that is why an admin on the named way does not write there either (409
  `calendar.read_only` with `details.reason` `linked_elsewhere`), no attendees either.
  If the link is `too_large` or `gone`, nothing is sent any more; the calendar is then
  read only for its person too (409 `calendar.read_only` with `details.state`). Whom the
  link belongs to is checked first: everyone else receives `linked_elsewhere`, never the
  kind or state of her link (re-check RC-M10b-4).
- **Organised elsewhere (I12):** if the person does not organise a mirrored event there,
  only her answer, her reminders and "busy" can be changed here; every other change and
  deletion answer 409 `event.organised_elsewhere`. An event names this in `held` (`GET`
  and `PATCH /api/events/<id>`: `event.organised_elsewhere` or
  `calendar_sync.lossy_read`, else `null`; only whoever sees it in full gets it), so the
  interface can say it before anyone changes anything.
- **Only what she sees in full:** only what the account's person sees in full by the
  lists' rule (never by admin rights) goes to the provider. If another person's private
  event lies in her connected calendar (before module review M10b an admin on the named
  way could write there), she sees it here only as "busy", and it never goes out (if it
  was out already, it is deleted there); an exception of a series she does not see in
  full is missing outside (an `EXDATE`). A conflict version too holds only what she sees
  in full. Only a calendar of the kind `local` or `external` of her own personal space
  is linked; any other link is neither read nor sent (`link_refused`).
- **No import:** even a calendar linked `two_way` accepts no `.ics` import (409
  `calendar.read_only`), although events may be created and changed there; its content
  comes from the provider and from here.
- **Reminders:** the provider's alarms are taken over only when an event comes into
  being here for the first time; after that every remote change keeps the person's
  reminders (reminders are not synced: not in the hash, never sent).
- **A round** (per account): the access is read with no transaction open (an OAuth
  token about to expire is renewed in doing so), then per link first the remote changes
  are read, then your own are sent. No transaction is open while the provider is asked;
  each page and each answer to a send is a transaction of its own. Every call to the
  provider has at most 60 seconds (afterwards the failure `calendar_sync.timeout`); if
  the lease runs out, the round writes nothing more and ends, even if no other worker
  takes over.
- **Reading:** page by page from the token; the new token is stored with the last page,
  the next page with every other one: an interrupted round continues there without
  creating anything twice (events are found by their remote id). A round reads at most
  50 pages per link; then the account is due again at once, and for this link sending
  happens only once its reading is finished. The pages are written behind the imports'
  write lock (one at a time per process; taken: again in a minute, outcome `busy`, no
  failure). Each event of a page stands in a savepoint of its own: the round skips and
  counts (`skipped`) one the database refuses (a violated constraint or an unfitting
  value), or a too long id or ETag, and reads the rest; any other database error
  (deadlock, serialisation failure, lost connection) makes the whole page fail, and the
  token does not move past it. A too long token or page mark ends reading as a failure
  (`calendar_sync.token_too_long`). If two remote objects carry the same UID, the first
  keeps the event and the second is skipped. An expired token (Google's 410) leads to a
  full read without duplicates; it takes over events that ended at most 12 months ago
  and running series, and afterwards treats every known event it no longer saw as
  deleted remotely, even if it took several rounds; what it saw, also skipped (too old,
  too long an ETag, refused by the import), counts as seen and is not deleted. These
  deletions go in batches of at most 500 per transaction, each batch behind the write
  lock and counted like a page; if some are left, the link keeps its new token and, as
  the page mark, `herd:deletions-left`, and the next round goes on deleting before it
  sends anything. A series that can no longer be read here is skipped, never deleted
  remotely. More than 20,000 events in a link: it turns `too_large`, the calendar stays
  as it is and is no longer read.
- **Sending** (only `two_way`): an event created here gets its remote id before it is
  sent for the first time (stored as `pending`), so a lost answer creates no second
  object next time; if the provider never takes an id again (deleted), the generation
  rises and the event goes out anew. Changes go with `If-Match` on the last ETag seen;
  if the provider refuses it, the link forgets ETag and token, and the next round reads
  everything and decides anew. A known remote object is never written over without
  `If-Match`: if the full read does not take its state (the import refuses it, or it is
  too old), no side is overwritten; the link gives the event up (counted as
  `calendar_sync.remote_refused`, the account is not due again at once for it; the link
  shows their number as `held_back`) until a later remote state is taken. Your own
  change goes out at once: the worker brings the account's due time forward, but only
  when the content has changed (a reminder or an answer of people of the system sends
  nothing), and never before `not_before`. What was changed or created during a round
  makes the account due again at once after it. A split series goes out as the old
  series with `UNTIL` and a new event.
- **Conflicts:** "changed locally" means the content hash differs from the last
  reconciled one, never the version. If both sides changed, the remote state wins, and
  the version from here stays 30 days in `calendar_sync_conflict` (the conflict list
  shows it to the person, read only). Deleted remotely and changed here is a conflict
  too (the event goes, its version stays); deleted here and changed remotely: the
  deletion stands. Whether something changed remotely is told first by the ETag: the
  last ETag seen is never a change, even if the server stores what was sent in a form
  of its own. If a server only rewrites an object (new ETag, same content), only the
  ETag is renewed. If reading meets our own object whose answer was lost when sending,
  the state from here applies. If the import does not take a remote state (say because
  an exception is private), the state from here stays and no conflict version is made.
- **No tombstones:** what is deleted remotely (series, event, exception) is deleted
  entirely here, unless it would meet an occurrence the person does not see in full
  (another person's private exception): then it stays here, skipped and counted
  (`skipped_hidden`), as her own deletion here would be 403 `event.private`; attendees,
  reminders and their notifications go with it (whoever had a notification of it, so
  every invited person too, learns that her activity changed). A deletion from here
  keeps its tombstone only until it is sent; as long as it is not sent, the 30-day
  upkeep does not delete it either (it goes with its link).
- **The loop** (`worker/calendar_sync.py`, beside the due and subscription loops): takes
  due accounts with `SKIP LOCKED` and a lease of 10 minutes, at most 4 at a time, only
  of active people who are not guests, and only while the switch `sync_enabled` of the
  calendar settings is on; in maintenance it pauses (a round begun writes nothing more).
  An account is due every `HERD_CALENDAR_SYNC_MINUTES` (default 5, 1 to 1,440; worker;
  in the chart `calendar.syncMinutes`), again at once when work was left.
- **Failures:** if the provider refuses the access, the account turns
  `needs_reconnect` and is no longer synced until the person connects again. If it asks
  to wait, the round waits that long (does not count as a failure). Any other failure is
  stored only as a code (never as text); the account is due again after 1, 2, 4 …
  minutes (at most an hour); the fifth failure in a row makes it `failing` (it is still
  synced; the person is notified). A success resets everything.
- **Metrics** (outcomes and counts only, never content):
  `herd_calendar_sync_rounds_total{provider,outcome}` (`synced`, `failed`, `failing`,
  `needs_reconnect`, `throttled`, `busy`, `lost`) and
  `herd_calendar_sync_events_total{kind}` (the decisions when reading and sending,
  `pulled`, `pushed`, `too_old`, `too_large`, `full_read`, `skipped` with
  `skipped_too_long`, `skipped_rejected`, `skipped_uid_taken`, `skipped_unreadable`,
  `link_refused` and others). Logs, codes and metrics hold no event content; a
  provider's failure code that is not a short code of the sync is stored as
  `calendar_sync.failed`.

## Managing connected calendars

What a person and the administration do with the sync (Task 13c). All of the person's
routes require that she is a person (not an agent); reading, unlinking, disconnecting,
her own pause and removing the target for invitations work also while the switch is
off; connecting, a new password, "Sync now", linking calendars and changing the mode
require `calendar.sync` (403 `auth.permission_denied`). Accounts, links and conflicts
belong to their person alone: any other id, for admins too, answers 404
(`calendar_sync.account_not_found`, `…link_not_found`, `…conflict_not_found`) like an
unknown one. All lists are paged (`limit` ≤ 100, `cursor`).

- **Connecting** (`POST /api/calendar/accounts`):
  - CalDAV: the confirmed origins (one to three, `https://host[:port]`, the first one
    the server's; `http://` and a private address only when
    `HERD_CALENDAR_ALLOWED_HOSTS` names them, else 422
    `calendar_sync.origin_not_https` or `calendar_sync.origin_private`), user name
    (without `:`, else 422 `calendar_sync.username_invalid`) and an app password.
    Before storing, the server is asked with this access (see "CalDAV").
    `base64(user:password)` is stored encrypted (`enc:`) as an access with purpose
    `calendar`; it never comes back. The account is due at once. An address with a
    path or an invalid name: 422 `connector.origin_invalid`.
  - Google: a calendar app of the organisation (`oauth_client_id`). The account waits
    (`needs_reconnect`) until the person consents: `POST …/{id}/authorize` gives the
    consent's address; its end makes the account `active` and due at once.
  - At most five accounts per person (counted under a lock of the person), else 409
    `calendar_sync.account_limit`.
- **State** (`GET /api/calendar/accounts`, `…/{id}`): `active`, `failing` (five
  failures in a row, still tried), `needs_reconnect` (the provider refused the access,
  the app moved, or a new Google account is waiting), `paused` (the switch is off, the
  person may not sync at the moment, or she paused it herself: `last_code`
  `calendar_sync.paused_by_person`); otherwise `last_code` gives the last failure as a
  code, `origins` where the access goes.
- **Pausing it herself** (`PUT …/{id}` with `paused` and `version`, 409
  `calendar_sync.account_version_conflict`): `paused: true` pauses an account that is
  syncing or that the switch or her standing paused (works also while the switch is off;
  a refused account not: 409 `calendar_sync.not_syncing`). Neither the switch nor her
  standing resumes it, even if they go off and on again. `paused: false` resumes it
  (`calendar.sync`): `active`, or `failing` if the counter had reached five, due at
  once. Asking for the state the account already has changes nothing. In the audit
  `calendar.account_paused`, `calendar.account_resumed`; no notification.
- **New password** (`PUT …/{id}/access`, with `version`, 409
  `calendar_sync.account_version_conflict`; CalDAV only, else 422
  `calendar_sync.not_caldav`): a refused account is synced again at once.
- **Sync now** (`POST …/{id}/sync`, 202): due at once, never before a request to wait
  or a pause after failures; only an account that is syncing (409
  `calendar_sync.not_syncing`). Like every change to the account it raises its version
  and lets the lease go (review M10c-B-1): even after the restart of a worker that
  stopped in the middle of a round, the next round takes it right away.
- **Choosing calendars** (`GET …/{id}/remote-calendars`): the provider is asked now
  with her access, after the request's transaction has ended (at most 60 seconds); a
  failure answers 502 with its code (`calendar_sync.*`, never text of the answer), a
  provider the installation does not serve 409 `calendar_sync.provider_unavailable`.
  Every request that asks the provider (this list, linking, a change to `two_way`)
  counts: at most 30 per person in ten minutes, else 429
  `calendar_sync.remote_limited` with `Retry-After` (a refused one asks nothing and
  does not count). The list is ordered by the calendar's id at the provider and paged;
  a cursor it cannot use is 422 `validation_failed` before the provider is asked or the
  request counted. Linking (`POST …/{id}/links`, `remote_id`, `mode`): a new calendar
  of the kind `external` in her personal space (counts towards its 20), with the
  provider's name and time zone; a calendar the provider lets her only read is linked
  `two_way` as `read_only`. Already linked: 409 `calendar_sync.already_linked`;
  unknown: 404 `calendar_sync.remote_not_found`.
- **Links** (`GET …/{id}/links`): mode, state (`ok`, `too_large`: over 20,000 events,
  or `gone`: deleted at the provider or no longer shared; neither is read any more, and
  a `two_way` link is then read only here, M10b-A-5), `held_back` (changes from here
  that are not sent because the provider holds a state the read did not take over) and
  `version`. The mode (`PATCH /api/calendar/links/{id}`, with `version`, 409
  `calendar_sync.link_version_conflict`): `two_way` only where the provider allows
  writing (409 `calendar_sync.remote_read_only`); a change to or from `busy_only`
  empties the calendar and reads it anew (unsent changes from here are lost); the
  target link for invitations stays `two_way` (409 `calendar_sync.copy_target_mode`,
  see "Mirror copies").
- **Unlinking and disconnecting:** `DELETE /api/calendar/links/{id}` releases a link,
  `DELETE /api/calendar/accounts/{id}` disconnects the account (all links, then the
  access, with OAuth revoked at the provider; its conflicts and notification go with
  it). At the provider her events stay as they are; only the copies of her invitations
  in the target are deleted there (when disconnecting at most 50 within the request,
  when releasing the target in the next rounds; see "Mirror copies and invitations
  through the sync"), and changes from here that are not sent yet no longer arrive
  there. `keep_events=true` (default): the calendar stays as an ordinary `local`
  calendar with its events (with `busy_only`, then, blocks without titles); `false`:
  its events are deleted entirely and the calendar is archived; whoever was invited to
  one of these events here loses it here too (at the provider it stays). Emptying a
  calendar (here and on a change to or from `busy_only`) costs a few statements, however
  many events it has: all rows in one statement, those notified in one query, one
  outbox event `calendar.emptied` (live one `calendar.changed`); attendees, reminders,
  notifications and event links go through their foreign keys.
- **Conflicts** (`GET /api/calendar/conflicts`, newest first, `…/{id}`): the version
  kept from here (`kept`: times, rule, title, location, text, status, visibility,
  "busy", external addresses and those of its exceptions), `remote_deleted`, `event_id`
  (the event that took the remote state; empty if it was deleted remotely). Read only:
  no route writes it back; the person takes over what she wants herself.
  `DELETE …/{id}` dismisses one; otherwise they go after 30 days.
- **Notification** (reason `calendar_sync`, one per person and account, ids only): when
  the account turns `failing` or `needs_reconnect`, a conflict arises or a link turns
  `too_large` or `gone`; a new cause renews it as unread. The activity shows provider,
  state, code and the number of conflicts, too large and vanished links as long as the
  account exists, and as it stands now: if the account has been paused since (by her, by
  the switch or her standing), the entry says so (M10b-C-3).
- **Pausing (I15):** if the administration switches the sync off, all accounts that are
  syncing turn `paused` (nothing is deleted; a refused one stays `needs_reconnect`); if
  it switches it on again, they carry on, due at once (`failing` again if the counter
  had reached five). Likewise deactivating a person or her change to guest pauses her
  accounts; reactivating or the end of the guest role resumes them, as long as the
  switch is on. In the audit once with the count. An account she paused herself stays
  paused meanwhile. If a never active person is deleted (a refused sign-up), her
  accounts, links, conflicts, feeds and reminders go with her.
- **App moves:** if the administration changes an endpoint of a calendar app, every
  access through it loses its tokens (revoked at the old provider); its accounts turn
  `needs_reconnect` with `calendar_sync.origin_moved`, the person is notified and
  connects again (`authorize`). Links and mirrored calendars stay, so reconnecting makes
  no duplicates.
- **Administration** (`calendar.manage`, else 403): `GET /api/admin/calendar/accounts`
  shows the organisation's accounts without content (person, provider, state,
  failures, last code, due time, number of links and conflicts; never origin, user
  name, calendar name or event). `/api/admin/calendar/oauth-clients` administers the
  calendar apps (Google's OAuth client) like the MCP apps (the secret never comes back;
  `callback_url` is to be entered at the provider). The switch stays
  `PUT /api/admin/calendar-settings`. "Connected calendars in the interface" describes
  the interface.
- **Running round:** every change to an account or its links (linking, mode,
  unlinking, a new password, pausing and resuming by her, the switch or her standing, a
  moved app) raises the account's version: a round that began before writes nothing
  more. The change at the same time lets its lease go and makes the account due at once
  (never before a request to wait or a pause after failures), so the next round takes it
  right away and not only after ten minutes.
- **Locks:** all paths take them in one order: access (connector) → account → link →
  event link → calendar. Disconnecting and a new password lock the access before the
  account (as an app's move and the end of a consent do); marking a change from here
  (outbox) locks the account before the event link; unlinking deletes events and link
  before it locks the calendar. So two requests never wait for each other in a circle.

## CalDAV

The provider `caldav` (Task 15; RFC 4791, 6578, 6764) syncs with every server that
supports `sync-collection`: Nextcloud, Radicale, iCloud, Fastmail, mailbox.org and most
others. Invitations through the server (scheduling) do not exist: every attendee we
add carries `SCHEDULE-AGENT=CLIENT` (RFC 6638), so even a server that otherwise invites
sends nothing for them (only Google invites, decision 7). The attendee lines the server
wrote itself stay as they were: guests someone invited through the server, it goes on
inviting itself, also after a change from here (ruling of re-check M10b).

- **Finding the server** (`POST /api/calendar/accounts/caldav/discovery`, `url`; a
  person with `calendar.sync`): `/.well-known/caldav` of the address is asked without
  credentials; at most three redirects, each checked like the address itself. The answer
  names the origin found (`origin`) and the number of redirects; the person confirms it,
  only then do credentials go there. Codes (422): an address that cannot be a server
  `calendar_sync.origin_invalid`, http `calendar_sync.origin_not_https`, private
  `calendar_sync.origin_private`, a redirect there `calendar_sync.redirect_blocked`, an
  unusable one `calendar_sync.redirect_invalid`, more than three
  `calendar_sync.too_many_redirects`; a server that does not answer, 502
  (`calendar_sync.unreachable`, `…tls`, `…timeout`, `…http_<status>`, the status named
  in words). The search has at most 60 seconds in all (`calendar_sync.timeout`), each
  answer at most 64 KiB (`calendar_sync.too_large`). A server that offers its service
  only under a path and answers neither `/.well-known/caldav` nor `/` is not found.
- **Requests count:** finding the server and connecting with CalDAV count, like the
  remote calendars, `link` and the change to `two_way`, against 30 requests per person in
  10 minutes (429 `calendar_sync.remote_limited` with `Retry-After`); a refusal asks
  nothing. The limit of five accounts is judged before the check (at the limit no server
  is asked) and once more after it under a lock of the person (409
  `calendar_sync.account_limit`, nothing stored). Without `HERD_SECRET_KEY` connecting
  answers 422 `secrets.key_missing` before the password goes to the server.
- **Checking when connecting:** before the access is stored, the installation asks the
  server with it (after the request's transaction has ended, at most 60 seconds):
  `current-user-principal`, `calendar-home-set`, `calendar-user-address-set`, then the
  calendars with `VEVENT`. If her calendars lie on another host (iCloud:
  `pXX-caldav.icloud.com`), connecting answers 409 `calendar_sync.caldav_other_host`
  with `details.hosts` (at most three, as many origins as an account can have); this
  host is not addressed until the person confirms it as a further origin and connects
  again. A server without `sync-collection` is 422
  `calendar_sync.caldav_no_sync_collection` (a second way to sync through CTag and ETag
  comparison is deliberately not built), a refused password 422
  `calendar_sync.not_authorized`; any other failure 502 with its code (an address named
  by the server that cannot be a server: `calendar_sync.caldav_href_invalid`). Nothing is
  stored before the check has passed. A new password (`PUT …/access`) is not checked
  beforehand; a wrong one shows in the next round (`needs_reconnect`).
- **Credentials** go as `Authorization: Basic <base64(user:password)>` and only to the
  confirmed origins: every address the server names (calendars, events, redirects) is
  compared with them before sending; another one is never asked with credentials.
  `http://` only for hosts in `HERD_CALENDAR_ALLOWED_HOSTS` (a server in your own
  network); all requests go through the egress protection (private targets only with an
  allowance, otherwise through `HERD_AI_EGRESS_PROXY` when set), with
  `User-Agent: to-herd-cats-ai/<version>` and `Accept-Encoding: identity`.
- **Reading:** `sync-collection` from the token, the events with `calendar-multiget`,
  100 per page. An expired token (403/409 with `valid-sync-token`) reads the calendar
  anew entirely, without duplicates. If the server cuts the answer short (507 on the
  calendar), reading continues in further pages and rounds. If the listing alone grows
  beyond 8 MiB, the link turns `too_large` as with more than 20,000 events (counted
  `listing_too_large`; the person is notified), instead of every round failing. A
  resource is a master event with its exceptions; one that cannot be read is counted
  (`skipped_unreadable_remote`) and not taken over. A resource is deleted only when the
  server says 404 or 410 for it; any other status, an answer without ETag and data, or
  an ETag that breaks the header's rule (at most 256 printable ASCII characters) leaves
  the event standing here (counted `member_unreadable`, `etag_invalid`). Of the
  `calendar-multiget` answer only the resources asked for count (others:
  `member_not_asked`). The events of a page are read together in one child process,
  with one shared work budget and the same limits as an import (CPU time
  `HERD_CALENDAR_PARSE_CPU_SECONDS`, 1 GiB of memory); if it gives up, all events of
  the page count as unreadable (`page_unreadable`), never as deleted. Addresses outside
  the calendar, on another host or dot segments (`.`, `..`, encoded too) are not asked
  and are counted (`href_outside`, `href_on_another_host`). Whether the person organises
  an event is told by `ORGANIZER` against her `calendar-user-address-set`.
- **Writing:** the file is named after our event id and generation (`<id>.ics`), never
  after the UID. New with `If-None-Match: *`, changed and deleted with `If-Match`; 412
  is a conflict, so is 404 or 410 on a request with `If-Match` (the resource went
  meanwhile: the next sync reads everything anew and decides; a delete without an ETag
  whose resource is missing is done). If the answer to a create was lost, the next
  attempt finds our own file (412) and writes over it with its ETag: nothing comes into
  being twice. If the server refuses the UID because another resource holds it
  (`no-uid-conflict`), that one is overwritten with its ETag and linked. If a PUT answers
  without an ETag (the server stores in a form of its own), it is read back; a server
  that rewrites the text thus triggers no loop and no notification.
- **What is kept** (module review M10b, B-2): an event of a `two_way` link keeps the
  text the server last delivered or that we wrote (`calendar_event_link.remote_text`, at
  most 256 KiB per event and 32 MiB per link, `sync/text_room.py`; never with
  `busy_only`, never for a copy; goes with the link, a change of kind and the event,
  never stands in an answer, audit, event or log; loaded only where a send needs it;
  re-check RC-M10b-7). A change from here is written into this text
  (`caldav/merge.py`): what we model (times, rule, title, location, text, status,
  visibility, "busy", attendees) comes from here; everything else stays as the server
  had it, with its parameters (attachments, links, categories, conference data,
  `X-` properties, alarms, as long as we send none). If she organises the event, every
  address we go on sending keeps its line from the server as it wrote it (name, role,
  answer). Exceptions of a series are matched by the instant their RECURRENCE-ID names,
  whatever form the server wrote it in (UTC, a zone, a local time, a date; re-check
  RC-M10b-5); an exception in a zone we do not know by name and cannot match to one of
  ours leaves the event unmergeable. The server's zones stay beside ours. If she does
  not organise the event or it was read incompletely, the server's text stays whole as
  it is, and only "busy" (`TRANSP`) comes from here (re-check RC-M10b-1, as with
  Google): no shortened text, rule, exception or attendee is lost; if she changes "busy"
  for a single event of a series for which the server has no exception, one is created
  from the series' lines at our times. An event that was read before this state (or
  whose text had no room left) is fetched once with `If-Match` before its change. A
  larger text, a text beyond the link's 32 MiB, a text we cannot take apart
  (`calendar_sync.resource_unmergeable`, the event is given up for the round), or a read
  that had to leave something out makes the event "read incompletely" here (only "busy"
  can be changed, 409 `calendar_sync.lossy_read`).
- **XML** is read by a hardened parser of the standard library (`caldav_xml.py`): no
  DOCTYPE or entity declaration, at most 8 MiB, depth 32, 250,000 elements, kept text at
  most as large as the answer; otherwise `calendar_sync.xml_refused`,
  `…xml_too_large`, `…xml_invalid`. It runs in a thread, never on the event loop.
- **Tested** against a stub of our own with the quirks of real servers
  (`tests/support/caldav_stub.py`), in CI against Radicale (job `caldav`,
  `deploy/scripts/radicale-test-server.sh`; Radicale is GPL-3.0 and runs only as a test
  process, never in the image); by hand against Nextcloud with M10's demo log
  (`docs/demo/m10.md`, still open). Radicale is pinned to a version, its dependencies to
  a cut-off date (`RADICALE_EXCLUDE_NEWER`). `tests/test_caldav_compatible_server.py`
  runs against any server when `HERD_TEST_CALDAV_URL`, `HERD_TEST_CALDAV_USER` and
  `HERD_TEST_CALDAV_PASSWORD` are set; it needs a writable calendar and cleans up after
  itself.

## Google Calendar

The provider `google` (Task 14, `calendars/sync/google/`) speaks the Calendar API v3
with a small client of its own; no Google SDK.

- **Setting up the app:** the administration (`calendar.manage`) creates the calendar
  app from the template: `POST /api/admin/calendar/oauth-clients/google` with `name`,
  `client_id` and `client_secret` (Google's "OAuth client ID" for a web application).
  The template sets endpoints, issuer (`https://accounts.google.com`) and the two
  scopes: `https://www.googleapis.com/auth/calendar.events` (read and write events) and
  `https://www.googleapis.com/auth/calendar.calendarlist.readonly` (the calendar list
  and the primary calendar's id); no `openid`, no address. The answer names
  `callback_url`, which is to be entered at Google as an authorised redirect URI. The
  consent asks for `access_type=offline` and `prompt=consent`: only then does Google
  give a refresh token.
- **Network:** every request goes through the egress protection (public addresses
  only, https only; with `HERD_AI_EGRESS_PROXY` through the proxy), only to
  `https://www.googleapis.com` and only because the account carries this origin
  (otherwise `calendar_sync.origin_refused`). `User-Agent: to-herd-cats-ai/<version>`,
  an answer at most 8 MiB, counted after unpacking (`calendar_sync.too_large`; only
  `gzip` or `deflate` is asked for, with or without a zlib header; an answer without
  content is empty, whatever packing it names; a broken packing is
  `calendar_sync.encoding`), JSON only (`calendar_sync.invalid_answer`). Since M11 the
  calendar shares the transport with Google Drive (`core/google_transport.py`).
- **Token:** if the access token expires within the next minute, it is renewed
  beforehand; if Google refuses it (401), it is renewed once and the request repeated.
  Two workers that Google refuses at the same time renew once (the access's row is
  locked meanwhile; the second takes the new token). If Google refuses the refresh
  token (`invalid_grant`: the person revoked the access), the account turns
  `needs_reconnect`; if it cannot be renewed just now, that is an ordinary failure
  (`calendar_sync.credential_unavailable`). If the stored token can no longer be
  decrypted with the installation's key (a restore without the old
  `HERD_SECRET_KEY`), the account turns `needs_reconnect` with
  `calendar_sync.credential_unreadable` (review R21-5; likewise a CalDAV password); if
  the key is missing entirely, the round fails with `calendar_sync.secret_key_missing`
  until operations sets it. Tokens and secrets never stand in a log, a failure or a
  code.
- **Requests to wait:** 429 and 403 with `rateLimitExceeded`/`userRateLimitExceeded`
  wait as long as `Retry-After` says (otherwise a minute; held to 1 s to 1 h, even a
  huge number), `quotaExceeded`/`dailyLimitExceeded` an hour; 403
  `insufficientPermissions` makes the account `needs_reconnect`. 400, 404, 409 and 403
  for another reason refuse only the one event (see "A refused event"); any other
  status is `calendar_sync.http_<status>`, a failed connection setup `…timeout`,
  `…blocked`, `…tls` or `…unreachable`.
- **Limits of a call (review 14, R14-1/R14-11):** every call to Google (reading a page,
  writing an event, the list of calendars) needs at most 50 requests and ends after at
  most 50 seconds (each request gets only the time that is left); that is below the
  minute the sync gives a call.
- **The same account (review 13c):** every round first asks for the primary calendar's
  id (`users/me/calendarList/primary`); the account keeps of it only an encrypted
  fingerprint (`calendar_account.identity_digest`: HMAC-SHA-256 with a key derived from
  `HERD_SECRET_KEY`, never the id or address itself) and beside it the short fingerprint
  of the key under which it was made (`identity_key`). The first round after connecting
  remembers it; if the person later consents with another Google account, the account
  turns `needs_reconnect` with `calendar_sync.identity_changed` before anything is read
  or written, and the activity says so; "Choose calendars" then answers 502 with the
  same code. If she consents with the first account again, it carries on.
  - **Key change:** a fingerprint under `HERD_SECRET_KEY_PREVIOUS` still counts and is
    rewritten under the new key. One under a key that is neither the current nor the
    previous one (the old key was removed before the account synced again: paused,
    failing, waiting) can no longer be checked: the next round remembers the account
    anew (as the first time) and writes `calendar.account_identity_relearned` into the
    log, never `identity_changed`. Whoever consents with another account in exactly this
    situation is therefore not recognised.
  - **Without a key:** if `HERD_SECRET_KEY` is missing, the round fails with
    `calendar_sync.secret_key_missing` ("Choose calendars" too, 502), never with
    `identity_changed`.
  - **Known limit:** the primary calendar's id is the account's address. If a Google
    Workspace administration renames the address, it is another account for the sync
    (`identity_changed`); the person then connects it anew (disconnect the account and
    connect again).
- **Reading:** `events.list` without single instances (a series is its master event
  with exceptions), 40 per page, with the link's `syncToken`; Google's 410 reads the
  calendar anew entirely. A single event costs no further request. Every series a page
  touches is read whole as one object: master event and exceptions in one request by
  their `iCalUID` (up to 1,000, deleted ones included); further pages only while the
  call has requests left (at most 5). Its ETag is a fingerprint over id, ETag and status
  of all parts, so the change of an exception is a change of the series. A changed
  exception becomes an exception here, a cancelled one an EXDATE; an exception that says
  what its recurrence says is none. What cannot be read (no start, a rule outside the
  supported ones) or what Google refuses to read is skipped
  (`skipped_unreadable_remote`) and never taken as deleted.
  - **Invitation to a single event of another's series (R14-9):** an exception whose
    series does not lie in her calendar is a single event under its own id (counted
    `calendar_sync.lone_instance`), never a deletion.
  - **Counted limits (R14-13):** exceptions beyond what was read
    (`calendar_sync.exceptions_cut`, the series then counts as lossy), an exception
    Google does not know when writing (`calendar_sync.instance_missing`), a calendar
    list over 20 pages of 250 (`calendar_sync.calendar_list_cut`): each stands in
    `herd_calendar_sync_events_total{kind}`.
  - **Calendar gone at Google (R14-10):** if Google answers the listing of a linked
    calendar with 404 (deleted, no longer shared), only this link turns `gone` (counted
    `calendar_sync.calendar_gone`): it is no longer read, the events here stay, the
    person learns it in the activity ("… was deleted or is no longer shared there …");
    the other links and the account carry on. A change of mode reads it anew.
- **What is taken over:** title, location, text (without control characters, cut to the
  lengths), status, `private`/`confidential` as private, `transparent` as free,
  reminders only when the event names its own, the event's time zone (otherwise the
  calendar's), our UID (`extendedProperties.private.herdUid`, otherwise Google's
  `iCalUID`). Attendees are addresses; resources (rooms) stay there and do not come in.
  Her answer is the entry with the account's address (the id of her primary calendar,
  R14-4), never an address: it becomes her attendee line here (as a person) and goes
  back as her answer. `self` does not count for this: it names the calendar in which
  the copy lies, so in a calendar shared by a colleague it names him; his entry stays
  an ordinary address there. `organizer.self` says whether she organises the event
  (I12); one she does not organise is read only here (409 `event.organised_elsewhere`)
  except for her answer, reminders and "busy".
- **Read lossily (R14-3):** if Google holds more than is read here (more than 100
  attendees or one without a readable address, a title over 300, a location over 500, a
  text over 20,000 characters, an exception that cannot be read, more than 1,000
  exceptions or more than one call reads), the event is read only here like one she
  does not organise: every change except "busy" and her answer is 409
  `calendar_sync.lossy_read`. Only these two are sent; Google checks it again at every
  write against the state there, so nothing shortened ever goes back. If a later round
  reads it whole again, it is free again.
- **Writing:** a new event is created with our own id (hex of the event id plus
  generation). If Google answers 409, it is read: if the event is deleted there (Google
  never takes a deleted id again), the generation rises and it is created anew; if it
  exists, it was a lost worker's own earlier attempt and is updated, never doubled. A
  change first checks the series' ETag (otherwise a conflict as in "Sync"), then
  `If-Match` with the master event's ETag (412: conflict). Exceptions go to their
  instance (`<id>_<start in UTC>`), an EXDATE cancels an exception held there, an
  exception given up returns to its recurrence; only what differs from Google's
  exceptions is written (R14-6), an unchanged one never again. Every change that
  concerns attendees asks Google to notify them (`sendUpdates=all`); "busy" alone goes
  with `sendUpdates=none`. Only addresses go to Google, never people or agents of the
  system (decision 15).
  - **In parts and after a break-off (R14-1):** if an event needs more requests than a
    call has (many exceptions), the rest goes in the next round, which is due at once.
    Every send notes on the event link that it began (`partial`), and only a complete
    answer clears that: if a send breaks off (a request to wait, a failure, the time),
    the next round reads the new ETag and sends the state from here once more; our own
    half state there never counts as a change at Google and never becomes a conflict. An
    exception Google does not know likewise leaves the link unsent and is tried again
    every round.
  - **Cancelled (R14-2):** Google knows no cancelled event that stays visible: if she
    cancels one of her own events here, it is deleted at Google and the event link
    remembers that (`withdrawn`); here it stays cancelled, Google's tombstone does not
    delete it. If it takes place again, it is created anew at Google under the next
    generation. An event that was already cancelled before it was ever sent is not sent
    at all.
  - **Not organised by her (I12, R14-7):** only her answer (her own attendee entry) and
    "busy" as the `transparency` of her copy go out.
- **A refused event (R14-10):** if Google refuses writing or reading a single event
  (400, 403, 404), this event is given up in this round (counted `refused` and
  `calendar_sync.http_<status>`) and the round goes on; the next round tries it again.
  Only refusals of the account (401 after renewing, a revoked access) end the round.
- **Real probe (J6):** not yet checked against real Google; open are above all the
  listing with `iCalUID` and `showDeleted` (master event together with cancelled
  exceptions in one answer), emptying `recurrence`, deleting the other time form by
  PATCH, an attendee's `transparency` on her copy and an invitation to a single event of
  another's series.

## Mirror copies and invitations through the sync

So that a person sees her events in her connected calendar too (Task 16, decision 15,
I17), she chooses per account a **target for invitations**: a calendar of this account
that is synced both ways.

- **Choosing the target** (`PUT /api/calendar/accounts/<id>/copy-target` with `link_id`
  or `null` and the account's `version` as read; 409
  `calendar_sync.account_version_conflict`). The target must be a link of the same
  account (else 422 `calendar_sync.copy_target_invalid`, also for another's or an
  unknown one), `two_way` (else 409 `calendar_sync.copy_target_not_two_way`) and `ok`
  (409 `calendar_sync.copy_target_unavailable` with `details.state` for a link
  `too_large` or `gone`; nothing is sent there). If the target turns `too_large` or
  `gone`, the round clears it (in the audit with `reason`) and gives up its copies.
  Choosing a target requires `calendar.sync`, clearing it does not. The answer is the
  account (`copy_link_id`); the change raises its version, makes it due at once and is
  in the audit (`calendar.copy_target_set` with the link id, `null` when clearing;
  likewise when the target goes with its link or its account).
- **The target stays `two_way`:** changing the target link's mode is 409
  `calendar_sync.copy_target_mode` ("Choose another target for invitations first").
  First another target or none, then the mode.
- **What is copied:** every event (series or single event) that she organises or is
  invited to and has not declined, that she sees in full by the lists' rule (never by
  admin rights), that takes place, ended at most a year ago, lies in no calendar of this
  account and whose UID no event of the target calendar carries already (say an
  invitation that arrived there by mail: a copy beside it would be a double). If she is
  invited only to one occurrence of a series (an exception she neither organises nor
  whose series she is invited to), this occurrence is copied as a single event, under an
  id and a UID of its own; if she is later invited to the whole series, the series' copy
  takes its place. A copy shows the event as she sees it: an occurrence she does not
  see in full (a private exception she is not invited to) goes as a left-out date
  (EXDATE), never with content. A copy carries no attendees, no answer, no other
  organiser and no reminders; if `HERD_PUBLIC_URL` is set, the address of the event
  here stands at the end of its text (`/calendar?event=<id>`, see "Operation"). A copy
  does not count towards its link's events (`MAX_LINK_EVENTS`).
- **One id per account** (module review M10b, B-1): a copy goes under an id that names
  account and event (`v` and a digest in base32hex, then the generation;
  `sync/remote_ids.py`), never under the event's own: if several people link one
  calendar (a team calendar), each holds her own copy, and none coincides with the
  event's object. It carries its account's mark (Google:
  `extendedProperties.private.herdCopy`, CalDAV: `X-HERD-COPY`, a digest, never an
  id). Older copies keep their id until their next generation; a remembered deletion
  under an id that is given out again is forgotten.
- **Outward only:** the copy follows the event here and is always written whole. A
  change there is overwritten in the next round; a copy is never read back into an
  event of the mirrored calendar and never into a conflict, not even another account's
  copy (counted `skipped_foreign_copy`). If the provider already holds an object under a
  copy's id, it is read: if it carries this account's mark, it is our own copy (a lost
  answer, or a copy whose deletion was still waiting when it became due again) and is
  overwritten with its ETag (with CalDAV since re-check RC-M10b-2); an object that does
  not carry our mark is never overwritten (counted `calendar_sync.copy_id_taken`); nor
  is one if a CalDAV server already holds another object under the copy's UID (counted
  `calendar_sync.copy_uid_taken`).
- **Deleted there:** if an invitee deletes her copy at the provider, that counts as a
  decline (the organiser learns it as with every decline), and no new copy comes, but
  only as long as the copy is still due in this target: if it no longer is (declined,
  uninvited, the target changed), only its link goes. If the system refuses the decline
  (say a missing sight), that is counted (`copy_decline_refused`) and the link goes; the
  next round creates the copy again. If someone wrote the event at the same time (409),
  everything stays as it was, and the next round reads the deletion again
  (`copy_decline_later`). If the organiser deletes her copy, it stays deleted until the
  event changes here; then it is created anew (under the id's next generation).
- **Copies are always deleted, never forgotten:** whatever takes a copy away here first
  remembers its object at the provider in the table `calendar_remote_deletion` (the
  account, the remote calendar, the remote id and the last ETag; one statement per
  deletion, however many events), wakes the account through the outbox event
  `calendar_sync.copies_withdrawn` (account ids only; the handler `calendar_sync_wake`
  brings the accounts forward, never before `not_before`), and the account's next round
  deletes it at the provider: at the start and at the end of every round at most 100,
  with `If-Match` of the ETag where one is known (changed there: the deletion stands
  anyway), a 404/410 counts as done. If the provider refuses the deletion for this
  object (with CalDAV 403, 405 or 423, say a calendar that is now read only for her),
  the row is given up and counted (`remote_deletion_refused`; the object stays there); a
  passing disturbance (the provider unreachable, a wait, the time) leaves it and the
  rest for the next regular round (`remote_deletion_waiting`). Neither makes the round
  fail or keeps it from reading and sending the links. This holds when the event is
  deleted entirely (also when a connected calendar is emptied), when its tombstone goes
  after 30 days (a copy never holds a tombstone), when its calendar is archived, when
  she declines, loses full sight, is uninvited, the event is cancelled
  (`copy_no_longer_due`: the round that notices deletes the copy itself still) and when
  the target is cleared or changed (at once, as long as the link still writes). A
  remembered deletion stays at most 30 days (`core/retention.py`); what could not be
  deleted by then stays at the provider.
- **Unlinking, disconnecting the account:** if the target link is released, its copies
  go into the table at once, and the account's next round deletes them (the account
  stays, after all). If the account is disconnected, it first gives up its copies (the
  target cleared and in the audit, all copies into the table, their links gone) and
  stores that before anything is sent; then the request deletes them at the provider
  while the access still works: at most 50, all together (the access with renewal
  included) within the 60 seconds of a provider call, only if the limit on her requests
  to providers (30 in 10 minutes) still allows one (it counts as one), with no
  transaction open; a copy whose deletion the provider refuses for her is passed over.
  If disconnecting breaks off after that, the account stays with the remembered
  deletions, and its next round deletes the rest; it never reads a copy as deleted by
  her (no decline). If the account goes, it goes now in any case: what is not deleted in
  doing so (more than 50, a disturbance, the time, the limit, a provider this
  installation does not serve) stays at the provider, and nobody here can delete it any
  more.
- **Known UID:** if a round reads in the target (only there) a new event whose UID names
  an event outside her connected calendars in which she takes part (say an invitation
  that already arrived there by mail), it is linked as her copy instead of being created
  as a second event. Such an event is not ours (the link remembers that, `copy_ours`
  false): it is never written or deleted there, only kept linked as long as she takes
  part; if she no longer takes part or the link is no longer a target, the link goes,
  and the next round reads it as an ordinary event of the calendar. If she deletes it
  there, only the link goes (no decline); if she still takes part, the next round then
  puts our own copy in its place. Google mostly gives an invitation sent through
  `sendUpdates` a UID of its own; the link serves above all CalDAV and imports.
- **Invitations to addresses (decision 7):** if an event lies in a Google calendar of
  her personal space that she syncs both ways, its addresses go to Google with
  `sendUpdates=all`, and Google invites them. `delivery` is `provider` ("delivered by
  Google") as long as the account is active and Google holds the event (its link
  synced); `pending` ("to be delivered by Google", without the advice to pass the event
  on yourself) as long as the next round has yet to send it (a new or changed event);
  once the round has sent it, it reports the event, and an open event dialog shows
  "delivered by Google" (M10b-C-2). Otherwise, with CalDAV (sends no invitations) and in
  a calendar only read, it stays `not_sent` with the link to the `.ics` file.
- **When:** every change of an event wakes the accounts with a target of all involved
  (the organiser and invited people, also those of an exception) at once; a round creates
  at most as many copies as fit into its 200 beside its own changes, and otherwise
  carries on right away.

### Operating mirror copies

- Without `HERD_PUBLIC_URL` copies carry no reference to the event here: the address
  cannot be formed. An installation in which people choose targets for invitations sets
  it, and does so where the copies are made: at the **worker** (role `all` and the
  Docker server stack have it anyway; `compose.nodes.yml` passes it through to the service
  `worker`, the chart with `publicUrl` to the worker deployment too). If it is set
  later, the text of every copy changes, and each is sent anew once.
- Copies and remembered deletions run in the worker's rounds
  (`HERD_CALENDAR_SYNC_MINUTES`); an account with remembered deletions is due at once,
  unless one failed passingly in this round (then at the next regular round). The rounds
  count `herd_calendar_sync_events_total{kind}` among others with `copy`,
  `copy_withdrawn`, `remote_deletion_refused`, `remote_deletion_waiting`,
  `copy_no_longer_due`, `copy_declined`, `copy_decline_later` and
  `copy_decline_refused`.
- A whole deletion here (a round that deletes an event deleted there, the emptying of a
  calendar) first locks the links of the event's copies, then the event, as the
  invitees' rounds do too; so the two do not wait in a circle. Should PostgreSQL still
  end one of two transactions, this round fails once and succeeds at the next.
