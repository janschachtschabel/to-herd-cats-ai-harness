# Mailboxes

**English** · [Deutsch](de/MAIL.md)

With a mailbox, people and agents read an account's mail in the system and write
drafts that are sent only after a release. Built with M11 (completed on 17.12.2026;
Gmail not yet checked against real Google, question J1; demonstrated in
[`demo/m11.md`](demo/m11.md) (German)): the foundations (Task 1: accesses, rights,
switches), reading mail in a process of its own (Task 8), the way to IMAP/SMTP
(Task 9) and to the Gmail API (Task 10), the administration's mail apps (Task 10), the
**mailboxes themselves** (Task 11: connect, check, change, disconnect) and the
**inbox** (Task 12: list, search, read a mail, download an attachment, through the
API), **drafts and sending** (Task 13, through the API), **taking over** a mail
(Task 14) and the **intake of a team mailbox** (Task 15b: the worker turns new mail
into tickets) and the **interface** for it (Task 16); agents read their person's own
mailbox (Task 18), draft mail and send it after a release (Task 19).

![The inbox of a team mailbox with a customer's mail opened, and the buttons to reply or take it over](images/tour/en/26-mail.webp)

![A ticket the mail intake made from that mail, with the original under "From e-mail"](images/tour/en/27-ticket-from-mail.webp)

## For people

- **Your own mailbox**: Whoever in the company may use mail (all active people except
  guests, as long as the administration has switched mail on) connects up to
  **three** mailboxes of their own. There are two kinds:
  - **IMAP** (any common mail provider): address, user name (else the address),
    password (usually an app password) and the servers for reading (IMAP) and sending
    (SMTP). The system asks both servers **before** saving; if one does not answer or
    does not accept the password, nothing is saved and the page says which server it
    was.
  - **Gmail** through a Google app of the administration: Google asks for consent;
    only after that does the mailbox know its address and is **active**.
- **A space's mailbox**: Whoever moderates a team or open space connects up to three
  mailboxes for the space. A personal space has none (your own mailboxes serve for
  that).
- **The address never changes.** Another address is a new mailbox. Name, filing of
  sent mail, user name, password and servers can be changed; whoever changes a
  server, port or the encryption enters the password once more, and the new details
  are asked first, then saved.
- **Check** asks the servers with the stored access and shows the result as the
  state; a mailbox stopped after failures runs again afterwards. While mail is
  switched off, nobody checks. At most ten checks (also when connecting and changing)
  per person in ten minutes.
- **Connect again** keeps the mailbox and everything attached to it: for IMAP with
  the password, for Gmail through a new consent that must come from the **same
  account** (another one changes nothing, the page says so). Like "Check", it lets a
  mailbox stopped after failures run again.
- **States**: *active*; *connect again* (the consent is still missing, the server no
  longer accepts the password, or the administration has changed the Google app);
  *paused* (the administration has switched mail off, the person's account is
  deactivated, or the mailbox failed several times).
- **When a mailbox rests**: If the server or Google no longer accepts the access, or
  the administration has changed the Google app, the activity says so (reason
  "mailbox resting", `mail_paused`): to the person her own, to a space's moderators
  the space's, once per change, without the address (a mailbox without a name of its
  own is called "Your mailbox" or "the mailbox in the space" there). The entry shows
  the state as it is now and disappears with the mailbox or, for a moderator, as soon
  as she no longer moderates the space. If a mailbox waits for a new access after mail
  or a person is switched on again, the entry comes then.
- **What a list shows**: your own mailboxes and those of the spaces where you may
  read mail, with address, servers and state; never a password or token. Only its
  person sees and uses her own mailbox, not even the administration, and only as long
  as she may use mail: if she becomes a guest, her mailbox rests for her (she can
  still disconnect it), as with Google Drive.
- **Disconnect** removes the mailbox and its access (Gmail: revoked at Google first).
  Disconnecting also works while mail is switched off, but not while a mail of the
  mailbox is being sent (not for the administration either): then wait a moment and
  try again.
- **The inbox**: Whoever may use a mailbox (your own; a space's with author rights
  there) sees its inbox, newest mail first, at most 50 per page, and searches the
  last year's mail for a text. None of it lies in the system: every list, every search
  and every mail asks the mail server anew, and the system changes nothing there (no
  mail becomes "read" by it).
- **A mail** always appears as text: the sender always with the address, images and
  formatting never, a mail made only of HTML as text gained from it. A sender whose name
  is written against the rules (`a@b.example <a@b.example>`, `Meier, Eva <…>` without
  quotes) shows the address in the last angle brackets and everything before it as the
  name; if it stays ambiguous (two addresses in angle brackets), the mail says that
  addresses may be missing. If the text comes
  in several parts (before and after a picture, say), all of them appear, one after the
  other; of a mail that brings its text both plain and as HTML, the plain version, or the
  HTML one if the plain one is empty. Of a large mail
  only the beginning is fetched (2 MiB, adjustable); the page then says that it is cut
  and may not name every attachment. With Gmail such a mail shows only its header lines
  and names no attachment. A mail over the maximum size (25 MiB) shows only its header
  lines.
- **Attachments** are only for download, never as a preview, and only those the view
  of the mail names; if a virus scanner is set up, it checks every attachment first (a
  find is not delivered). A person downloads at most two attachments at a time.
![A reply to a customer's mail as a draft, with recipient, subject and the quoted mail](images/tour/en/45-mail-draft.webp)

- **Drafts**: Whoever may send from a mailbox (your own; a space's with author rights
  there) writes drafts there: a new mail or a **reply** to a mail of the inbox
  (recipients, the subject "Re: …" and the quoted mail are then already filled in;
  "reply all" adds the other recipients; if there would be more than 50, the system
  makes no draft and says so, instead of silently leaving recipients out).
  Drafts lie only in the system, never at the mail provider. A space mailbox's drafts
  are seen by everyone who may send there. At most 50 recipients in To and at most 50
  in Cc, none twice, plain text only; a mailbox holds at most 200 open drafts.
- **Sending**: The sender is always the mailbox's address. A mail goes **once**: once
  sent, it stands at *sent*; if the server refuses it, it stands at *not sent* with the
  reason and can be changed and sent again. While it goes out, it stands at
  *sending*; then it can be neither sent again nor discarded. If the system does not
  know whether it arrived (the connection broke after sending, or the sending broke off
  and is two minutes past), it stands at *outcome unknown*: nobody sends it again on
  their own; "Send again" sends it a second time on purpose with the same identifier,
  "Discard" gives it up (that is in the audit log). Every attempt counts toward the
  mailbox's daily limit, a repeated one too.
  If filing is switched on for the mailbox, the system puts a copy in the "Sent"
  folder; if only that fails, the mail is sent all the same and the page says so.
  Gmail files the copy itself. Sent and discarded drafts disappear after 30 days.
- **Taking mail over**: Whoever may read a mail makes from it a **ticket** in a space
  where she may create tickets, or a **message** in a channel or thread of a space
  where she may write (not into a direct message). That is a copy, made on purpose:
  the title is the subject (without a subject `(ohne Betreff)`), below it the sender
  with address and date, the mail's text as a quote in a code block and the names of
  the attachments (the attachments themselves stay in the mailbox). What is in the
  mail never acts: no mention, no notification, no ticket card, no link, no heading.
  Texts that are too long are cut and say so (`(gekürzt, Original im Postfach)`). From
  one mail a mailbox makes only **one** ticket; the second time the system says that
  it exists already, and names its key only to whoever may read the ticket. The ticket
  remembers which mail it came from: whoever may also read the mailbox opens the
  original from there and replies; whoever may only read the ticket sees the copy and
  does not learn in which mailbox the mail lies.
- **Intake of a team mailbox**: Whoever moderates a space switches on the **intake**
  for the space's mailbox (off at first; your own mailbox has none). From then on the
  system makes a ticket in the space from every **new** mail, reported by the "E-mail
  intake", in the same form as when taking over by hand; what arrived before switching
  on stays where it is. **Everyone who reads the space reads these tickets** and with
  them the mailbox's mail: switch it on only where that is wanted.
  If someone answers a mail that became a ticket, a mail that is in a ticket's thread
  (put there by the intake or taken over by hand), or an answer that was sent from the
  ticket, the answer lands as a mail message in that ticket's thread, not in a new
  one, as long as the ticket lies in the mailbox's space. If someone took a mail over
  by hand into a ticket of **another** space, answers to it become new tickets here:
  the intake never writes into another space. The mailbox's own sent mail is passed
  over; every mail is taken over only once, even if someone takes it over by hand at
  the same time. The system **never answers** a mail. At most 60 entries per mailbox
  per hour, new tickets and answers in threads together; what arrives beyond that
  follows in the next hour, and the moderators learn of it once in the activity. The
  intake asks about every five minutes; if it fails, it waits 5, 10, 20 and 40
  minutes, and if it fails five times in a row (with the defaults after a little over
  an hour), it stops and tells the moderators; "Check" or "Connect again" resumes it.
  If the mailbox gets another IMAP server, port or user name, the intake reads there
  only what arrives from then on, as after switching it on. An agent can start working
  when the intake has taken in a mail (automatic task "On changes", event `mail.received`
  with the ticket's id only, [`AI-AGENTS.md`](AI-AGENTS.md)); a personal mailbox never
  starts one, and neither does an automatic answer (out of office, delivery failure).
  A mail that cannot be read or written three times is skipped; if the server is
  disturbed, that does not count against the mail.
- **Limits when sending**: at most 10 mails per mailbox in ten minutes and 200
  (adjustable) in 24 hours; mails whose outcome is open count too. While a mail is
  being sent, the mailbox's server and access cannot be changed and the mailbox cannot
  be disconnected.
- **Limits**: at most 120 requests to inboxes per person in ten minutes; if a mail
  server does not answer three times in a row, the system leaves it alone for a
  minute, and if a provider asks it to wait, it waits that long. An application process
  talks to at most eight mail servers at once, four requests wait up to ten seconds;
  beyond that the answer is that there are too many requests right now.
  Measured (fact sheet (German), "E-Mail (M11)"): if 20 people open their inbox at the
  same time, eight of them get this answer the first time; if eight mail servers hang,
  every other mailbox of this process is blocked for up to 15 seconds. The intake
  fetches 100 team mailboxes with 5 new mails each in about a minute; always eight at
  once, and each group of eight waits for its slowest mailbox: with eight slow servers
  among them, one pass takes about nine minutes.

- **Where to find it**: You connect, check, change and disconnect your own mailboxes
  in your **profile** ("E-mail"), a space's on the **space's page** (only whoever
  moderates it; there also the switch for the intake, which says before switching on
  who then reads the tickets). Gmail returns after Google's consent to a page of its
  own that says how it went and leads back to the page you started from. The menu item
  **"E-mail"** under "Work" is seen only by whoever can read a mailbox; there are the
  inbox, the search, a mail (with "Reply", "Reply all", "Take over into a ticket" and
  "Take over into a conversation") and the drafts. The list can be used with the arrow
  keys, Home and End. Before sending, the page shows the recipients as they are saved
  and asks; if someone has changed the draft meanwhile, it loads the new version and
  keeps what you typed to take over. A draft with an unknown outcome offers only "Send
  again …" (with a warning) and "Discard". A ticket made from a mail shows the section
  **"From e-mail"** with "Open the original" and "Reply" where you may open the
  mailbox; a ticket of the intake names "E-mail intake" as its reporter. "Open" on the
  entry "mailbox resting" leads to the profile or to the space. An inbox, a search and
  a mail are asked only on a press or when opened and are never repeated on their own;
  if the server is not answering right now or the limit is reached, the page says so
  and offers "Try again".
- **What updates on its own**: When a mailbox changes (state, name, server, intake,
  check, disconnect), a mail comes in through the intake or a take-over into a ticket,
  or a draft of a space mailbox changes, the lists of mailboxes, this mailbox's drafts
  and "From e-mail" reload, for everyone who may read the mailbox (your own only for
  its person; a space's only for its members with author rights, never through
  administration rights). Inbox, search and mails never ask the server on their own
  because of this. Lists always show a sender with the address.

- **Your own mailbox for your own agents**: In your profile, one of your own
  mailboxes can be opened for your own agents with "Open to agents …" (after a
  question; default: closed, "Close to agents" acts at once). An agent then searches
  and reads in it, but only when you ask it in your direct message alone with it or in
  your own automatic task, never for anyone else and never in the run of an event rule.
  What it reads there stays with the person: everything it then wants to write
  elsewhere waits for her release of exactly that text. A **team mailbox can never be
  opened**; its mail reaches agents only as tickets and messages that someone or the
  intake took over. What an agent reads from outside (a mail, a ticket from a mail, a
  mail message) marks its run "from outside": every tool that writes (whatever its
  level) and every one that goes outside waits for a confirmation afterwards
  (unless the agent [works on its own](AI-AGENTS.md#agents-that-work-on-their-own)); only
  proposals stay free
  ([`AI-AGENTS.md`](AI-AGENTS.md#reading-mail-and-the-from-outside-mark-since-m11)).
- **Agents draft, people release**: An agent can write a draft into a mailbox from
  which the asking person may send (her own, opened for her agents, or a team mailbox
  where she is an author), also as an answer to a ticket from a mail. The draft
  appears under "Drafts" like one of your own and is not sent by that. Only an agent on
  level 4 can send, and every sending waits for a release (one exception below): the card
  shows the person asked exactly the mail that would go out (sender, recipients,
  subject, text). If the draft or the mailbox's server, password or access changes
  afterwards, the release sends nothing. For her own mailbox only the person herself
  may release, for a team mailbox only whoever may send there. If it is unclear
  whether a mail went out, the agent never sends it a second time; the draft then
  stands at "unknown" and can be sent again by hand
  ([`AI-AGENTS.md`](AI-AGENTS.md#drafting-and-sending-mail-since-m11)).

- **Sending without asking**: Whoever owns a mailbox (for a team mailbox: whoever moderates
  it) can press "Allow sending without asking …" on it. The app first shows a warning: mails
  then go out that nobody read before, they cannot be called back, and strangers can mislead
  the agent with a cleverly written mail. After that, agents that
  [work on their own](AI-AGENTS.md#agents-that-work-on-their-own) on level 4 send from it
  without a card, but only drafts they wrote themselves and nobody changed, and at most three
  mails in 24 hours to the same address; beyond that they ask. For your own mailbox it must be
  opened to agents first; closing it ends the sending too. "Ask again" takes it back at once.

## For the administration

How to make the Google app for Gmail at Google, step by step: [Setting up Google](GOOGLE.md).

- The switch for mail is among the integrations; it is **off** at first. Switching
  it off pauses every mailbox, also one that was stopped after failures; switching it
  on resumes exactly those the switch paused (that of a deactivated person stays
  paused until she is active again). A mailbox previously stopped after failures then
  starts again like the others; if it keeps failing, the polling stops it again.
- Whoever manages mail sees **all** mailboxes in the overview with person or space,
  server and state, never content and never the address of a personal mailbox, and
  can disconnect any of them (recorded as disconnected by the administration). The
  administration cannot use someone else's mailbox; when an administrator uses the
  mailbox of a space she is not a member of, that is recorded.
- **Mail apps**: For Gmail the administration creates a Google app from the template
  (only name, client ID and client secret; the system sets Google's addresses and the
  permissions "read mail" and "send mail"). The page shows the callback address that is
  to be registered at Google; it never shows the client secret again. Whoever may use
  mail sees the apps only with their name.
- **Three callback addresses:** Each Google app has its own callback address
  (`https://<domain>/api/ai/oauth/<app id>/callback`). Whoever connects calendar,
  Drive and Gmail through Google creates three apps (or one Google Cloud app with
  three entries) and registers **all three** addresses at Google as authorised
  redirect URIs: those of the calendar app ("Manage calendars"), the Drive app and the
  mail app ("Integrations"). A missing address makes the consent at Google fail.
  Whether Google's verification of the app (for `gmail.readonly` a restricted scope)
  is needed for your own operation, the administration settles with Google; this is
  still to be confirmed with real Google (J1).
- **IMAP and SMTP:** A mailbox names server, port and security itself (TLS from the
  start or STARTTLS; usually IMAP 993 with TLS, 143 with STARTTLS, SMTP 465 with TLS,
  587 with STARTTLS). The system never connects without TLS; certificate and name are
  always checked, and it signs in only with `PLAIN` in the encrypted channel. Other
  ports and servers in your own network only if `HERD_MAIL_ALLOWED_HOSTS` names them
  (see "Operation"). A mailbox's address is fixed after connecting; another address is
  a new mailbox.
- **Microsoft mailboxes** (Exchange Online, Outlook.com, Microsoft 365) do not work:
  Microsoft no longer accepts a password there for IMAP and SMTP, and the system offers
  no sign-in through OAuth (XOAUTH2).
- **Intake of a team mailbox:** If it is on, every person who may read the space
  reads the incoming mail as tickets and answers. And every run of an agent that reads
  such a ticket counts as "from outside": its writing tools wait for a release, unless the agent works
  on its own (decision 20, [`AI-AGENTS.md`](AI-AGENTS.md)).
- When the administration changes the endpoints of a mail app, its accesses are lost:
  the mailboxes stay and stand at *connect again*. Connecting again then goes through
  a mail app.
- Under **Integrations**, with the right to manage mail, the page shows the Google
  apps for Gmail (create from the template, copy the callback address, remove; an app
  through which mailboxes still run can be removed only once they are disconnected)
  and the overview of all mailboxes with "Disconnect".

For developers: `backend/app/modules/mail/` (`mailboxes.py`, `mailbox_changes.py`,
`mailbox_check.py`, `access.py`, `ending.py`, `gmail_consent.py`, `apps.py`, `gmail/`, `inbox.py`,
`attachments.py`, `backoff.py`, `cursors.py`, `drafts.py`, `draft_texts.py`,
`sending.py`, `transmitting.py`, `takeover.py`, `intake.py`, `intake_switch.py`,
`polling.py`, `poll_work.py`, `outcome.py`; the worker `backend/app/worker/mail_poll.py`),
`oauth/purpose_hooks.py`; interface `frontend/src/features/mail/` and
`features/admin/integrations/`; section "Reference".

## Operation

- `HERD_MAIL_ALLOWED_HOSTS` (API and worker) admits mail servers in your own network or
  on ports other than 993, 143 (IMAP) and 465, 587 (SMTP). New with the inbox
  (Task 12), read by **API and worker** (the intake and the agents' reading tools fetch
  and read mail like the inbox): `HERD_MAIL_TEXT_FETCH_BYTES` (default 2 MiB, 64 KiB
  to 8 MiB), how much of a mail is fetched to show it; `HERD_MAIL_MAX_BYTES` (the
  largest mail that is read and whose attachment is downloaded) and
  `HERD_MAIL_PARSE_CPU_SECONDS` (the computing time of the child process that reads a
  mail). Both roles must get the same values; Compose sets them alike for API and
  worker, the chart from `mail.allowedHosts`, `mail.textFetchBytes`, `mail.maxBytes`
  (1 MiB to 30 MiB) and `mail.parseCpuSeconds` (1 to 300).
- `HERD_MAIL_SEND_PER_DAY` (API and, since Task 19, worker, default 200, 1–10,000;
  Task 13): this many mails a mailbox sends in 24 hours, whether a person or an agent
  sends them; besides that a fixed 10 in ten minutes. Chart: `mail.sendPerDay`.
- `HERD_MAIL_MAX_SENDS_PER_RUN` (worker only, default 5, 1–100; Task 19): at most this
  many mails does one run of an agent send; after that `mail.sends_exhausted`. Every
  sending begun counts, also one the mailbox or the server refuses. For such runs the
  worker needs the way to the SMTP servers and to Gmail. Chart:
  `mail.maxSendsPerRun`.
- `HERD_MAIL_MAX_READS_PER_RUN` (worker only, default 50, 1–1,000; Task 18): at most
  this often does one run of an agent ask a mailbox with `search_mail` and
  `read_mail`; after that `mail.reads_exhausted`. Each call also counts against the
  person's limit for her inbox (120 in ten minutes) and waits out the mailbox's
  back-off like her own reading. For such runs the worker needs the way to the mail
  servers like the API. Chart: `mail.maxReadsPerRun`.
- **Clocks of the API nodes:** A sending that has stood at `sending` longer than
  `SEND_STALE` (2 minutes) counts as `unknown` and may be sent again. Each node judges
  with its own clock a moment that another one wrote: the clocks of the API nodes (since
  Task 19 also of the worker, which sends for agents) must agree within a few seconds
  (NTP), otherwise a second sending could begin while the first is still running.
- An attachment is written as the whole mail into a file under `HERD_DATA_DIR/tmp`
  (0600; deleted as soon as the attachment has been cut out of it; what a crash leaves
  behind is removed by the next start), never held in memory. **Space under
  `HERD_DATA_DIR/tmp` per API process** (`HERD_MAIL_MAX_BYTES` = M, default 25 MiB):
  up to 12 mails being fetched (8 calls and 4 waiting at the gate), up to 10 being cut
  (2 child processes and 8 waiting), whose 2 running ones each write a second file up
  to M, and per open download one attachment up to M, at most 2 per person:
  roughly (24 + 2 × people downloading right now) × M, at 25 MiB and ten people
  downloading a little over 1 GiB. With
  `HERD_CLAMAV_ADDRESS` every attachment is checked first (a find 422
  `attachment.rejected_by_scan`, scanner not reachable 503
  `attachment.scan_unavailable`).
- Metrics (API): `herd_mail_provider_calls_total{provider,op,outcome}` (`provider`
  `imap`/`gmail`, `op` `list`, `search`, `fetch_text`, `fetch_to`; `outcome` `ok`,
  `busy` or the code without `mail.`) and `herd_mail_parse_total{outcome}` (`read`,
  `partial`, `head`, `attachment`, `attachment_missing`, `too_costly`, `busy`) and
  `herd_mail_sends_total{outcome}` (`sent`, `failed`, `unknown`, `limited`; Task 13;
  `unknown` only when a running process notes the outcome so, not a sending whose
  process was lost before);
  `op` also knows `send` and `file_sent`. Never a host, an address, a subject or an
  identifier in a label.
- **Intake** (Task 15b): a loop of its own in the worker beside the due loop
  (`mail_poll.py`), up to 8 mailboxes at once, per mailbox at most 60 s and 50 mails
  a round, no transaction and no connection from the pool while a server answers: up
  to 9 database connections. `HERD_MAIL_POLL_MINUTES` (worker only, default 5,
  1–1,440, chart `mail.pollMinutes`): this often the intake asks a mailbox. It rests
  during maintenance. A mail server that does not answer holds up no reminder and no
  automatic task. A round does wait for its slowest mailbox (up to 60 s), though, before it
  takes the next ones: with many team mailboxes on slow servers, a mailbox can come up
  later than after `HERD_MAIL_POLL_MINUTES`; `herd_mail_poll_lag_seconds` shows that
  (measured with 100 mailboxes in M11 Task 23). Back-off after a failure: 5 minutes,
  doubled up to the interval or an hour, whichever is longer (5, 10, 20, 40 minutes
  with the default); the fifth in a row stops the mailbox (`paused`, `failures`), with
  the default thus 75 minutes after the first at the earliest.
  If the mail switch resumes a mailbox stopped this way, the count starts anew.
  The worker logs skipped mails as `mail.intake_skipped` (IDs and code). The clocks of
  the workers must agree within a few seconds like those of the API (the lease of 10
  minutes).
- Metrics of the intake (worker): `herd_mail_intake_total{outcome}` (`ticket`,
  `id_reused`, `reply`, `own`, `duplicate`, `limited`, `skipped`, `failed`, `paused`,
  `throttled`, `busy`), `herd_mail_provider_calls_total` with `op` `news`, the gauges
  `herd_mailboxes{state}` and `herd_mail_poll_lag_seconds` (how long the mailbox
  waiting longest has been due without a worker taking it; 0 during maintenance).
  The worker logs failures only with IDs and codes (`mail.intake_poll_failed`,
  `mail.intake_refused`, `mail.intake_round_failed`).
- `herd_mail_gate_waiting` (API and worker, gauge, sum over the processes): how many
  calls are waiting right now for a place in the gate to the mail servers (8 per
  process, up to 4 waiting, each at most 10 s, else 429 `mail.busy`). If it stays above
  0 for long, the servers are slow or too many ask at once.
- **Network (chart):** With `networkPolicy.enabled`, API and worker reach the mail
  servers through `mail.egress` (default: any address on the TCP ports 993, 143, 465
  and 587; can be narrowed to your own servers with `to`, an empty list removes the
  rule) and Gmail and Drive through `networkPolicy.aiEgress` (HTTPS, like the AI
  providers). IMAP and SMTP never go through `HERD_AI_EGRESS_PROXY`. The Docker server
  stack (`docker-compose.yml` in the root directory) has no mail settings; the
  defaults apply there.
- **Alerts** (`files/prometheus-rules.yaml` of the chart, with
  `metrics.prometheusRule.enabled`):

  | Alert | When |
  |---|---|
  | `HerdMailPollLagging` | a team mailbox waits more than 30 minutes past its time for the intake (`herd_mail_poll_lag_seconds` > 1,800, for 10 minutes) |
  | `HerdMailboxesFailing` | at least 3 mailboxes `failing` or at least half of the running ones (for 30 minutes) |
  | `HerdMailSendUnknown` | in 24 hours at least one sending ended with an unclear outcome (`unknown`): someone must check whether the mail arrived before it is sent again. Only what a running process notes as unclear is counted: if the API process or worker was lost between the start and the note (or the note ran into a database time limit), the draft also stands at "unknown" after two minutes without this alert firing; only the mail view shows such drafts |
  | `HerdMailIntakeSkipping` | the intake skipped a mail in the last hour (failed three times); the log `mail.intake_skipped` names the mailbox |

- Passwords lie only as `enc:` under `HERD_SECRET_KEY`; without a key, connecting
  fails (422 `secrets.key_missing`) before a server is asked.
- When connecting, changing and checking, the API asks the servers with no
  transaction open; for Gmail it asks once after the consent `GET
  https://gmail.googleapis.com/gmail/v1/users/me/profile` (`emailAddress`) through the
  egress guard. Every request to Gmail goes over `HTTPS` to
  `gmail.googleapis.com` through the egress guard and, if set,
  `HERD_AI_EGRESS_PROXY` (like Drive and Google Calendar); IMAP and SMTP never through
  the proxy.
- At Google a mail app needs the Gmail API and the scopes `gmail.readonly` and
  `gmail.send`; the system does not use IMAP over OAuth (XOAUTH2).
- Retention: A mailbox stays until it is disconnected or its person or space goes
  (Gmail then revoked at Google first). Its drafts go with it; a sent or discarded
  draft goes 30 days afterwards (the worker's cleanup round). After that the intake no
  longer recognises an answer that names only this sent mail (`In-Reply-To` without
  `References` to the first mail taken over) as an answer and creates a new ticket;
  most mail programs send `References` along, which keep matching through the link of
  the mail taken over (whole-app review G3-6).

## Reference: the rules in detail

- Live (`mail/live.py`, handler `mail_live`): the outbox event `mail.changed` carries
  only `mailbox_id` and, for a personal mailbox, `user_id`, for a space its
  `space_id`; it goes after connecting, changing, checking, connecting again,
  disconnecting, pause and resumption (switch, person), loss of the access, a change of
  the shown state when polling, every ticket or answer of the intake, every take-over
  and every creation, saving, discarding and sending of a draft of a space mailbox
  (not personal drafts). Delivered as `mail.changed` (key `i`): for a personal mailbox
  to its person, for a space to the members with `mail.read` there
  (`live_repository._holds`, without administration power, like the list); the
  interface then reloads only the mailbox lists, this mailbox's drafts and "From
  e-mail", never a question to the provider. Proof: `tests/test_mail_live.py`,
  `tests/test_private_path_mail_live.py`.
- Table `mailbox` (migration `e8b4d2f6a9c1`): `owner_id` or `space_id`, `kind`
  (`imap`, `gmail`), `address` (≤ 254, empty for Gmail until the consent), `label`
  (1–120), `connector_id` (`NULL` when the access is deleted, shown as
  `needs_reconnect`), `username`, `imap_host|port|security`, `smtp_host|port|security`
  (IMAP only), `file_sent` (default on, off for Google's hosts), `state` (`active`,
  `failing`, `needs_reconnect`, `paused`), `pause_code` (`switch_off`,
  `user_deactivated`, `failures`), `last_code`, `route_version` (rises with every new
  server, port, every new security, every new user name or password and with "Connect
  again"; a release to send binds it), `version`. At most 3 per person and 3 per
  space, counted under the advisory lock `mailboxes:<id>` (409 `mailbox.limit`).
- `mailbox.ai_access` (migration `a9d4e2f6c8b1`, default off, check
  `ck_mailbox_ai_access_personal`: only with `owner_id`): `PATCH /api/mailboxes/{id}`
  with `ai_access` sets it, for a personal mailbox only the person herself (like every
  change of it); for a team mailbox 422 `mailbox.ai_access_personal_only`. What a run
  knows of it is one rule (`mail/agent_access.py`): personal mailboxes of the asking
  person with `ai_access`, only where the run works for her alone
  (`agents/own_things.person_of`) and acts as her, as long as she holds `mail.connect`,
  the mailbox is usable and the AI policy of her personal space admits the run's data
  location; never a team mailbox (J6). Everything else answers like an unknown ID. The
  tools are described in [`AI-AGENTS.md`](AI-AGENTS.md#reading-mail-and-the-from-outside-mark-since-m11).
- Drafts of agents (Task 19, migration `c5e7a9b1d3f6`): `mail_draft.run_id` names the
  run that wrote it (index only over set values; counts the 10 drafts per run), the
  author is the agent. Where a run may write, `AgentMail.sendable()`/`writable()` say:
  her own mailbox on the terms of reading, and team mailboxes in the run's write scope
  with `mail.send` of the asking person, usable and with an address. `send_mail` sends
  through `sending.begin`, `transmitting.transmit` and `sending.finish` like the route,
  with the release's `route_version` (different: 409 `mail.draft_stale`, in the run a
  tool error); what `GET /api/approvals/{id}` shows the person asked as `mail` is read
  by `mail/approval_view.for_draft` (the draft in exactly the bound version, else
  `stale`; rights only as a member, never admin power; `reply_ticket` the key of the
  ticket whose mail the draft answers, if she reads it). The outcome
  (`sending.finish`, the metric after the commit, audit `mail.sent` with `run_id` and
  `agent_id`) is written right after the call in a transaction of its own, before any
  check of the run (`agents/outside_sending.py`, review R19M-1). Proof:
  `tests/test_agent_mail_writing.py`, `_drafting.py`, `_release.py`,
  `_fixes19.py`, `tests/test_review_m11_task19.py`.
- Servers (`mail/endpoints.py`): host in IDNA, ≤ 253 characters (422
  `mailbox.host_invalid`); port IMAP 993/143, SMTP 465/587, else only for a host from
  `HERD_MAIL_ALLOWED_HOSTS` (422 `mailbox.port_refused`). Address 422
  `mailbox.address_invalid`, user name 422 `mailbox.username_invalid`.
- Routes (all `COUNTED`):
  - `GET|POST /api/mailboxes`, `POST /api/spaces/{id}/mailboxes`: connecting needs
    `mail.connect` (the switch is held `FOR SHARE`), for a space `mail.moderate` there
    (a personal space 422 `connector.space_invalid`). Answer 201 with `mailbox` and
    `authorization_url` (Gmail only).
  - `PATCH /api/mailboxes/{id}` (`version`; `address` is not a field, 422); a new
    server, port or a new security without `password` 422
    `mailbox.secret_required`; servers of a Gmail mailbox 422 `mailbox.imap_only`.
  - `DELETE /api/mailboxes/{id}?version=` (204), `POST …/{id}/check`, `POST
    …/{id}/reconnect` (`version`; IMAP `password`, else 422
    `mailbox.secret_required`; Gmail `oauth_client_id` only if the access was lost,
    else 422 `mailbox.app_required`).
  - `GET /api/admin/mailboxes`, `POST /api/admin/mailboxes/{id}/disconnect`
    (`mail.manage`).
  - Someone else's personal mailbox, also for the administration, and that of a space
    you do not read: 404 `mailbox.not_found`; changing needs `mail.moderate` (403); a
    wrong `version`: 409 `mailbox.version_conflict` with `details.current_version`.
- Asking servers (`mail/checking.py`): 10 per person in 10 minutes (key
  `long:mail-check:<principal>`, 429 `mail.check_limited`). A refused password, a
  blocked host, TLS failures, missing TLS or no fitting sign-in: 422 with the `mail.*`
  code and `details.part` (`imap` or `smtp`); everything else 502
  `mail.unavailable`. With "Check" the code becomes the state (`last_code`); a refused
  password sets *connect again*. "Check" and "Connect again" need `mail.connect`
  (else 403; the switch is held `FOR SHARE` before the mailbox, when checking also
  before the result is written: review R11-2, R11-4).
- Switching off (`ending.pause`, `switch_off`) also takes over a pause because of
  failures (`failures`) of a space mailbox or of an active person; switching on resumes
  it like every `switch_off` (review R11-2). Without a name a mailbox is called like its
  address, cut to 120 characters (R11-3); the activity does not give out such a name
  (`ActivityOut.mailbox.label` null, case-insensitive, review R15a-2).
- Using a mailbox (`access.for_use`, the one place that hands out an access): a
  personal one only its person and only as long as she holds `mail.connect` (else 404
  `mailbox.not_found`, like Drive's own connections, R11-5); a space's with the right
  now (an administrator without membership recorded); paused or without access 409
  `mailbox.unavailable` with `details.state`; a Gmail access that cannot be read (key
  missing or not fitting, wrong purpose) 409 `mailbox.needs_reconnect`. "Check" of a
  Gmail mailbox asks `labels/INBOX`; an access Google refuses sets *connect again*.
- Mail apps (`mail/apps.py`, `app_router.py`, `gmail/preset.py`): `GET|POST(/google)|
  GET|PATCH|DELETE /api/admin/mail/oauth-clients…` through `ClientService(session,
  Purpose.MAIL)` (`mail.manage`, recorded as `oauth_client.*`, never the secret; the
  template: Google's endpoints and issuer from `core/google_oauth.py`, scopes
  `gmail.readonly gmail.send`, the purpose adds `access_type=offline` and
  `prompt=consent`); `GET /api/mail/apps` (`mail.connect`, only `id` and `name`,
  paged).
- Gmail (`mail/gmail/`, without an SDK; `GmailProvider` behind the same `MailProvider`
  as IMAP, `mail/providers.PROVIDERS`): every request through `core/google_api.call` to
  `https://gmail.googleapis.com/gmail/v1` (only the access's origins, a 401 renewed
  once); at most 8 requests at the same time and `call_seconds` (30) for one call,
  after that `mail.timeout`. List and search: `messages.list` only with
  `labelIds=INBOX`, heads through `messages.get?format=metadata` (five fields); the
  search sends the text as a phrase in quotation marks (Gmail's operators do not
  apply) and `after:` a year back. Text: `format=raw` only if Google's size estimate
  fits the budget, else the header lines alone (`complete` false); if the header lines
  alone are larger than 1 MiB, the estimate from `format=minimal` applies, and without
  the raw mail the head stays empty (review R10-6). The raw mail sits in Google's JSON
  answer: it is found in its bytes and decoded and spooled piece by piece in a thread,
  never on the event loop, and the answer is the one copy in memory (about 33 MiB at
  25 MiB; review R10-2).
  News: `history.list` from the remembered `historyId` (cursor `h.<id>`); if pages
  remain after four pages (Gmail filters after paging, a page can be empty and still
  lead on), the cursor carries Google's next page (`h.<id>.<page>`, read on at once; a
  page Google no longer accepts reads anew from `<id>`, review R10-3); on 404 the walk
  through the list from the cut-off date (`r.<id>.<page>`);
  `remote_ids.news_under_way` says whether a cursor is to be read on at once. Sending:
  `messages.send` with the finished mail and, for an answer, the `threadId`; the sender
  only the mailbox's address, recipients exactly To and Cc, no Bcc; for that the whole
  head is read: every line a field, From, To, Cc and Bcc each at most once, To and Cc
  whole (review R10-1, R10-4); 2xx sent, 4xx except 408 and 429 surely not
  (`SendRefused`), everything else (5xx, 408, 429, also 1xx and 3xx, review R10-5) and
  a broken transport "maybe sent" (`SendUnknown`). Gmail files sent mail itself. Codes:
  Google's errors become `mail.*` (new `mail.account_refused`: Google has blocked the
  account or Gmail is off for it), never Google's text.
- Return from Google: `/mail/connected?status=connected|denied|failed|invalid|issuer_mismatch|other_account`.
  `other_account`: the consent came from another address; nothing is stored, the new
  tokens are only forgotten, never revoked: with a revocation Google takes back the
  whole grant of account and app, the running access too (review M11 R3-2; to be
  confirmed with real Google at J1). An answer without a valid address is `failed`.
- Passwords: `enc:` of the Base64 of their UTF-8 (`connectors/credentials.password_ref`,
  `password_for`), so that spaces and umlauts work too; empty or NUL 422
  `connector.secret_invalid`.
- Audit (only IDs, kind, hosts, reasons, numbers; never the address): `mail.connected`
  (`ownership`, `kind`, hosts, `space_id`; Gmail `first`; again `again`),
  `mail.changed` (field names), `mail.disconnected` (`reason`: `disconnected`,
  `by_admin`, `user_deleted`, `space_deleted`; `ownership`, `space_id`, `imap_host`),
  `mail.paused`/`mail.resumed` (`reason`, `count`, `ids`).
- When the administration changes the endpoints of a mail app, its accesses are
  revoked and deleted; usable mailboxes stand at `needs_reconnect` with `last_code`
  `mail.access_lost` and a new `version`.
- Inbox (`mail/inbox.py`, `inbox_router.py`, Task 12; all `COUNTED`, guard
  `session`, answers `Cache-Control: no-store`):
  - `GET /api/mailboxes/{id}/messages` (`limit` ≤ 50 effective, `cursor`), `GET
    …/messages/search?q=` (1–200 characters, else 422; a control character in it 422
    `mail.search_invalid`; IMAP as a literal with `SINCE` a year back, Gmail as a
    phrase with `after:`), `GET …/messages/{remote_id}` (`MailOut`: head, one text,
    `truncated`, `from_html`, attachments with `index`, `attachments_complete`,
    `problems` as `mail.*` codes) and `GET …/messages/{remote_id}/attachments/{index}`
    (`application/octet-stream`, `Content-Disposition: attachment`,
    `X-Content-Type-Options: nosniff`).
  - An identifier that has none of the fixed forms (IMAP `<uidvalidity>-<uid>`, Gmail
    `[0-9a-f]{1,32}`, attachment 0–99) is 404 `mail.not_found` at the route, before
    anything is counted or asked; the service checks the form of the mailbox's kind
    once more.
  - Order: counted (120 per person in 10 minutes, key `long:mail:<principal>`, 429
    `mail.limited` with `Retry-After`), the mailbox reached with `mail.read`
    (`access.for_use`), the pause asked, then the transaction ended: while the provider
    answers, the request holds no transaction and no connection from the pool. The gate
    (`gate.calling`) admits 8 calls per process, 2 per mailbox and 2 per person (429
    `mail.busy`, `Retry-After: 5`); the person's share (`gate.person`) also applies to
    the child process that reads the mail and to cutting and checking an attachment,
    and a person holds at most 2 open downloads (`gate.download`, free when the stream
    ends; review M11 R12-2).
  - Cursor (`mail/cursors.py`): the provider's cursor, sealed with HMAC-SHA-256 under a
    key derived from `HERD_SECRET_KEY` over mailbox, list and search text; any other
    422 `validation_failed`. A list cursor of another UIDVALIDITY 409
    `mail.cursor_stale`.
  - Reading: at most `HERD_MAIL_TEXT_FETCH_BYTES` of the mail (IMAP `BODY.PEEK[]<0.N>`,
    Gmail `format=raw` only within the budget), read in the child process
    (`mime_bounded.read_bounded`); over `HERD_MAIL_MAX_BYTES` or given up by the child
    process: only the head (`problems` `mail.too_large` or `mail.too_costly`).
    `inbox.read_for(ref, access, remote_id)` reads without a session (for Tasks 14,
    15b, 18).
  - Attachment: first the mail is fetched as for reading. If it came whole (within
    `HERD_MAIL_TEXT_FETCH_BYTES`), the attachment is cut from these bytes. Otherwise
    there is only an attachment the view names (else 404
    `mail.attachment_not_found`, before the whole mail is fetched; a head alone names
    none, review M11 R12-3); then the provider writes the whole mail (over
    `HERD_MAIL_MAX_BYTES` 422 `mail.too_large`, before it is fetched) into a file, the
    child process cuts the attachment into a second one (a missing index 404), then the
    virus check, then the stream.
  - Failures as codes: a mail that no longer exists 404 `mail.not_found`; too large or
    a search too broad 422; a provider that makes you wait 503 `mail.throttled` with
    `Retry-After`; everything else 502 with its code (`details.part`). A refused access
    sets a usable mailbox to `needs_reconnect`, unless its route (`route_version`)
    changed since the call began.
  - Pause (`mail/backoff.py`, migration `a3d7f1c9e5b2`: `mailbox.timeouts`,
    `mailbox.not_before`): after three timeouts in a row for a minute, after
    `Throttled` as long as asked (at most an hour), a mailbox answers at once 503
    `mail.backing_off` with `Retry-After`; every other answer of the provider resets,
    but only for a call that began after the pause was set (one begun earlier leaves
    pause and count standing, review M11 R12-1). These writes run in short transactions
    of their own and never raise `mailbox.version`.
- Drafts (`mail/drafts.py`, `draft_router.py`, `draft_reach.py`, `draft_texts.py`,
  Task 13; migration `b9e4c2a7d5f1`; all routes `COUNTED`, guard `session`, answers
  `Cache-Control: no-store`):
  - Table `mail_draft`: `mailbox_id` (deleted with the mailbox), `author_type`/
    `author_id`, `to`/`cc` (JSON, each ≤ 50 of `name` and `address`), `subject` (≤ 500),
    `text`, `in_reply_to`, `references` (≤ 20), `thread` (Gmail's thread of an answer),
    `message_id` (made at creation on the mailbox's domain), `state` (`draft`,
    `sending`: a sending runs, `sent`, `failed`, `unknown`: it may have gone out,
    `discarded`; migration `c4f8a2d6e1b9`, review R13-1), `sending_at`,
    `ended_at` (sent or discarded; deleted 30 days afterwards,
    `core/retention.py`), `last_code`, `version`. A `sending` draft whose
    `sending_at` lies `SEND_STALE` back (2 minutes, longer than any sending: the gate's
    waiting time, the sending and the filing) counts as `unknown` when read
    (`draft_models.state_at`; its worker was lost).
  - Table `mail_send_attempt` (review R13-3): one row per sending begun
    (`mailbox_id`, `at`), also per repeated one; the daily limit counts them; deleted
    after two days.
  - `POST /api/mailboxes/{id}/drafts` (201), `POST …/messages/{remote_id}/reply`
    (`all`; the mail read as by the inbox, with `mail.read`, counted as there),
    `GET /api/mailboxes/{id}/drafts` (without discarded ones, newest first, `limit`,
    `cursor`), `GET|PATCH /api/mail/drafts/{id}`, `DELETE …/{id}?version=` (204),
    `POST …/{id}/send` and `POST …/{id}/resend` (each `version`; the answer is the
    draft).
  - Rights (`draft_reach.py`): the mailbox with `mail.send` (`access.reached`; a
    personal one only its person, as long as she holds `mail.connect`; an administrator
    without membership recorded). A mailbox you do not reach this way 404
    `mailbox.not_found`, such a draft like an unknown one 404
    `mail.draft_not_found`.
  - Changing only `draft` and `failed` (else 409 `mail.draft_state` with
    `details.state`), at `version` (409 `mail.draft_version_conflict` with
    `details.current_version`); every change raises `version` and makes a failed one a
    draft again. Discarding works for everything except `sent` and
    `discarded`, also `unknown` (audit `mail.unknown_discarded`, only IDs), never while
    a sending runs (`sending`, not expired: 409 `mail.draft_sending`, review
    R13-2). At most 200 open ones (`draft`, `failed`, `sending`, `unknown`) per mailbox
    (409 `mail.draft_limit`). A Gmail mailbox before the consent (without an
    address) takes none (409 `mailbox.unavailable`).
  - Checks when saving: > 50 recipients per field 422 `mail.recipients_too_many`,
    an address twice (ignoring case) 422 `mail.recipient_twice`,
    NUL in the text 422 `mail.text_invalid`, otherwise the checks of writing
    (`mime/writing.check`: `mail.header_invalid`, `mail.address_unsupported`). An
    answer is prefilled unchecked (addresses and identifiers from the mail, only valid
    identifiers, the last 20 references, the quote in a fixed form) and checked when
    sending; more than 50 recipients ("reply all", also a long `Reply-To`)
    422 `mail.recipients_too_many`, never silently cut.
- Sending (`mail/sending.py`, `transmitting.py`, decision 15): three steps.
  - `begin` (one transaction): `mailbox`, then `mail_draft` locked; a `route_version`
    bound by a release that no longer holds 409 `mail.draft_stale`
    (Task 19); state (`send` from `draft`/`failed`, `resend` from `unknown`, `failed`
    or an expired `sending`, never while a sending runs; else 409
    `mail.draft_state` with `details.state`), `version`, a usable mailbox (409
    `mailbox.unavailable`), its pause (503), the mail from the mailbox's address
    (`compose`, no recipient 422 `mail.recipients_missing`), then the limits:
    `HERD_MAIL_SEND_PER_DAY` in 24 hours through `mail_send_attempt` (every attempt
    counts, unknown and repeated ones too) and
    10 in 10 minutes (`RateLimiter` `long:mail-send:<mailbox>`, wall clock), else 429
    `mail.send_limited` with `Retry-After`. The draft becomes `sending` (`sending_at`,
    `version` + 1), the attempt is written, both committed **before** the
    sending.
  - `transmit` without a transaction through the gate: sent, surely refused
    (`SendRefused`, also the gate's `mail.busy`) or unknown (`SendUnknown` and any
    other failure); afterwards, if `file_sent`, the filing (a failure there only
    `last_code` `mail.sent_copy_failed`).
  - `finish` (one transaction): first the mailbox (`backoff.after_call`; a refused
    sign-in `needs_reconnect`), then the draft, only as long as it is still
    `sending` with the version from `begin` and not expired: `sent` (`ended_at`,
    audit `mail.sent` with mailbox and number of recipients), `failed` with the code or
    `unknown` with the code; `version` + 1. `resend` sends the same mail with the same
    `Message-ID`. A call broken off between the steps leaves `sending`
    standing, read as `unknown` after `SEND_STALE`; nothing sends it again on its
    own.
  - Gmail: an answer carries the `threadId` of the mail answered (`mail_draft.thread`).
  - As long as a sending of the mailbox runs (a draft `sending`, not expired),
    a new route (`PATCH` with server, port, security, user name or
    password), "Connect again" and disconnecting (`DELETE /api/mailboxes/{id}` like
    `POST /api/admin/mailboxes/{id}/disconnect`, `mailbox_rules.not_sending`; review
    M11b MB-3) are 409 `mailbox.sending`; an `unknown` holds nothing up.
- Taking over (`mail/takeover.py`, `takeover_router.py`, `quoting.py`,
  `ref_repository.py`, Task 14, decision 16; migration `d7a3f9c1b5e2`; all routes
  `COUNTED`, guard `session` or, for the list, the ticket's, answers
  `Cache-Control: no-store`):
  - Table `mail_ref`: `mailbox_id` (`NULL` when the mailbox is deleted: the copy
    stays), `remote_id`, `message_id` (≤ 998, the mail's `Message-ID`; if it is
    missing, `NULL`), `message_id_hash` (SHA-256 of the `Message-ID`, if it is missing,
    of `remote:<remote_id>`), exactly one of `ticket_id` and `message_id_row` (check
    `ck_mail_ref_target`, both deleted with their target), always `space_id`,
    `created_at`. Unique `(mailbox_id, message_id_hash)` for tickets. Deleted with
    the ticket, the message or the space (`core/retention.py`).
  - `POST /api/mailboxes/{id}/messages/{remote_id}/ticket` (`space_id`; 201
    `TakenOut` with `ref`, `ticket_number`, `ticket_key`): first `ticket.create` in the
    space (403/404, before the mail server is asked), then the mail read as by the
    inbox (`mail.read`, counted, no transaction while the provider
    answers), then the mailbox locked by the rights as they are now, the ticket and
    `mail_ref` in one savepoint. A second time from the same mail 409
    `mail.already_taken`, `details.key` and `details.number` only for a person who may
    read the ticket; whoever loses at the unique index keeps no ticket and gets the
    same answer.
  - `POST …/{remote_id}/thread` (`conversation_id`, `thread_root_id`; 201 `TakenOut`
    with `message_id`, `conversation_id`): a channel of a space where she may write,
    checked before the mail server; a direct message 422
    `mail.thread_invalid`. The message is hers (`MessageService.post`, without
    mentions), at most 20,000 characters.
  - Form (`quoting.py`, pure): title ≤ 200 (`NO_SUBJECT` `(ohne Betreff)`, longer ones
    with "…"), description ≤ 100,000: `Von <code span> am <UTC>`, `Hinweise:` with the
    reading's codes, the text in the fence (longer than any backtick run in the text),
    `Anhänge:` with the names as code spans; names, addresses and subject as code spans
    (longer than any backtick run, padded); cut with the note
    `(gekürzt, Original im Postfach)` after the fence. The interface does not read
    mention tokens, ticket keys and links in code (`MessageMarkdown`,
    `mentionsIn`, `ticketRefs`).
  - `GET /api/tickets/{number}/mail-refs` (whoever reads the ticket, else 404
    `ticket.not_found`; oldest first, `limit`, `cursor`): `MailRefOut` with `kind`,
    `space_id`, `created_at` and `can_open` (she reads the mailbox now,
    `access.may_read`); only then `mailbox_id` and `remote_id`.
  - Answers from the ticket: `POST …/messages/{remote_id}/reply` with `mail_ref_id`
    (a reference of a ticket she reads to exactly this mail, else 404
    `mail.ref_not_found`; if the mail there carries another `Message-ID`, 409
    `mail.ref_moved`); the draft remembers it (`mail_draft.mail_ref_id`,
    `DraftOut.mail_ref_id`, `NULL` when the reference is deleted).
  - Audit `mail.taken_over` (target `mail_ref`) with mailbox, space, ticket or
    message, only IDs; the events of ticket and message carry IDs as always.
- For the intake (M11 Task 15a, migration `f1c5a9e3d7b4`, still without a writer; the
  intake itself is Task 15b):
  - `tickets/intake.create_from_outside(session, org_id, space_id, *, title,
    description_md)` creates a ticket with the system as the reporter
    (`work_item.reporter_type` `system`, ID `UUID(int=0)`): kind `task`, priority
    `normal`, the space's first open status, event `ticket.created` and audit
    `ticket.created` as usual; a title over 200 or with NUL is a `ValueError`. Outputs
    name the reporter as `{type: system}`; `read_ticket` and `/mcp` write "system",
    the interface "E-mail intake". The system never gets a notification; its event is
    nobody's own (no `run_id`).
  - `messaging/mail_messages.post_mail(session, conversation, *, body, client_id)`
    writes a message of the kind `mail` (`author_type` `system`, without an author)
    into a ticket's thread: only a text whose content stands wholly in one fence (as
    `mail/quoting.py` writes it, checked by `fenced_body`; else `ValueError`), without
    mentions, cards or triggers;
    the same `client_id` writes once (in another conversation `ValueError`).
    It counts as unread, notifies assignees and reporters with `ticket_comment` (only
    IDs) and is found (index `ix_message_search_text`); whoever moderates can delete
    it, nobody can edit it.
  - `mail/notifications.py`: `notification.mailbox_id` (deleted with the mailbox),
    reason `mail_paused`, once per person and mailbox (written anew at every change),
    announced as the system. It is told when a usable mailbox turns `needs_reconnect`
    (an access refused when reading or sending, only at the call's `route_version`;
    "Check" with a refused password; a changed mail app) and when a mailbox that waits
    for an access is resumed. The activity shows `ActivityOut.mailbox` (`id`, `label`,
    `space_id`, `state` as now, `last_code`), never the address
    (`messaging/activity_mail.py`; proof `tests/test_private_path_mail_activity.py`).
- The intake (M11 Task 15b, decision 17, migration `b6f2d8a4c1e7`):
  - `mailbox` in addition: `intake` (only with `space_id` and `intake_since`, check
    `ck_mailbox_intake_team`), `intake_since`, `poll_cursor` (the provider's cursor,
    ≤ 512), `last_polled_at` (start of the last poll that read everything),
    `next_poll_at`, `leased_until`, `failures`, `stuck_remote_id`, `stuck_tries`,
    `poll_skipped` (migration `e5b1c7d3f9a2`: the remote IDs skipped in the open batch,
    ≤ 50, forgotten as soon as the cursor moves). `PATCH
    /api/mailboxes/{id}` takes `intake` (`mail.moderate`; a personal mailbox 422
    `mailbox.intake_team_only`; switching on sets `intake_since` to now and forgets
    cursor, failures and the stuck mail, switching off takes `next_poll_at`; audited as
    `mail.changed` with the field `intake`). A change and "Check" make the mailbox due,
    never before `not_before`, and let a running lease go
    (`intake_switch.changed`, at every change that raises `version`: a worker that died
    with it holds nothing up); "Check" and a new Gmail consent resume a mailbox stopped
    after failures and reset the failures
    (`mailbox_check.settle`; review M11b MB-2), but leave `mail.intake_limited`
    standing (`forget_code`, MB-4). A new IMAP host, port or user name
    (`intake_switch.moved`, MB-5) forgets cursor, `last_polled_at`, stuck and skipped
    mail and, with the intake switched on, sets `intake_since` to now: the new server is
    read from the move on, never with the old one's cursor.
    `MailboxOut` shows `intake`, `intake_since`, `last_polled_at`.
  - Due (`Mailbox.due`): intake on, a space, `active` or `failing`, an access, the
    organisation's mail switch on, `next_poll_at` reached, no `not_before` open.
    `lease_repository.claim` (`SKIP LOCKED`, lease 10 minutes, only kinds the worker
    serves). Per mailbox a short transaction that copies what the poll needs
    (`poll_reading.to_poll`: nothing at another version), then `news(cursor, floor)`
    (floor: IMAP `intake_since`, Gmail the later of `intake_since` and
    `last_polled_at` minus an hour, `FLOOR_MARGIN`: Gmail dates a mail when it accepts
    it, the worker's clock may run ahead), per mail `fetch_text` and the reading in the
    child without a transaction; per mail one transaction with a savepoint, only for the
    lease and version of the start (a change by the moderators in between wins: the
    lease goes, nothing is written; a lost lease writes nothing). The cursor moves only
    after a batch read whole; a broken-off batch is read again, and what is already
    taken over is recognised before fetching by Message-ID and remote ID
    (`duplicate`). A poll ends after `SHARE` (60 s), `PER_ROUND` (50 mails) or
    `MARGIN` (2 minutes) before the end of the lease and is then due again at once.
  - `intake.take` (lock order 4: `mailbox` → ticket → `mail_ref`): `own`,
    `duplicate`, `reply` (through `mail_ref.message_id_hash` or `mail_draft.message_id`
    → `mail_ref_id`, only of this mailbox and only to a ticket in the mailbox's space,
    else a new ticket; a reference to a message, `message_id_row`, leads through its
    thread to that thread's ticket, only for a ticket's thread,
    `IntakeRepository.tickets_by_hash`, review M11b MB-1; `post_mail` with a `client_id`
    from mailbox, the mail's identifier and thread; a `mail_ref` on the message),
    `ticket` (`create_from_outside`, `quoting.as_ticket`; mails too large or unreadable
    with the head as the title and the code instead of text), `id_reused` (the same
    Message-ID from another mail: a ticket under the SHA-256 of its bytes; an IMAP mail
    of another UIDVALIDITY is the mail already taken over only if its INTERNALDATE is
    unknown or lies no later than the reference's `created_at` plus an hour,
    `RENUMBERED_MARGIN`), `limited` (60 tickets and answers together per hour, counted
    by the intake's `mail_ref`, `written_since`, before an answer as before a ticket:
    nothing written, the cursor stays, `last_code` `mail.intake_limited`, one
    `mail_paused` to the moderators; the activity says so; only the poll clears the
    code, when it writes again or reads everything, never another answered call). A
    mail without a Message-ID counts under the SHA-256 of the bytes that `fetch_text`
    returned (the same after every renumbering); a reference by hand under
    `remote:<remote_id>` keeps counting.
  - Failures: if a mail itself fails (`mail.not_found`, `mail.too_large`, its writing,
    or `mail.protocol`/`mail.timeout` after another mail was fetched in the same poll)
    → `stuck_remote_id`/`stuck_tries`, after three attempts it is skipped (`skipped`,
    in `poll_skipped` until the cursor moves). Everything else (`Throttled`,
    `NotAuthorized`, `mail.unreachable`, `blocked`, `tls`, a timeout without such a
    success) is a failure of the mailbox and never counts against the mail.
    A poll that fails: `failures` + 1, `failing`, back-off 5 minutes doubled up to
    `max(interval, 1 hour)`; the
    fifth `paused` with `pause_code` `failures`, `version` + 1, `mail_paused` to the
    moderators. `Throttled` sets `not_before` (a "Check" before it does not ask);
    a refused access `needs_reconnect` (as when reading). Proofs:
    `tests/test_mail_intake.py`, `test_mail_poll_loop.py`, `test_mail_poll_real.py`,
    `test_mail_intake_switch.py`, `test_mail_intake_metrics.py`,
    `test_private_path_mail_intake.py`, `test_mail_intake_fixes.py`, the review's
    proofs `test_review_m11_task15b.py`, `test_review_m11_task15b_gmail.py`.
- Lock order: switch → advisory lock → `mailbox` → access; `mailbox` →
  `mail_draft`; `mailbox` → ticket → `mail_ref`.
