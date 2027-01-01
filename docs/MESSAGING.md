# Messaging: use and operation

**English** · [Deutsch](de/NACHRICHTEN.md)

Channels, direct messages, page discussions and the activity view have existed since
milestone 3. This page describes who may do what, what arrives live and what does not,
the administration's inspection of direct messages, the worker with the outbox and how
live delivery (SSE) is run behind a reverse proxy. The rules themselves are in the
specification (sections 4.3, 5.3, 5.5, 6) and in plan M3
(`docs/superpowers/plans/2026-11-13-m3-nachrichten.md` (German), "Entscheidungen").

![A channel with an open thread and a ticket card in a message](images/tour/en/11-channel-thread.webp)

![The activity: mentions, replies, comments and an answer to an invitation](images/tour/en/13-activity.webp)

## Use

### Conversations and who sees them

The sidebar shows "Activity" at the top and the groups "Channels" and "Direct messages",
each entry with a counter for unread items (mentions highlighted). A conversation with
something unread stays visible while its group is folded.

| Conversation | seen by | written by |
|---|---|---|
| Channel (`#name`) | whoever may read the space | from Reader up (`channel.post`): write, reply, react |
| Direct message | only the participants | the participants |
| A page's discussion | whoever may see the page (drafts only with `page.edit`, nothing in the trash) | as in the space's channels (`channel.post`) |

- **Channels** belong to a space. Moderators and managers of the space
  (`channel.manage`) may create, rename and archive them; they may also delete other
  people's messages (recorded in the audit as `message.moderated`). The name is 1 to 80
  characters long and unique per space, regardless of upper and lower case. Personal
  spaces have no channels. The organisation's open space has `#allgemein` from setup
  on. Nobody writes into an archived channel any more. Renaming and archiving exist so
  far only through the API, not in the interface.
- **Direct messages** have 2 to 9 participants (yourself and up to 8 others), who never
  change. If a conversation of these people already exists, "Start a direct message"
  opens that one. Guests can reply in direct messages but cannot start one.
  Administrators have no right to read other people's direct messages, only the
  inspection (below).
- For someone who may not see a conversation, it does not exist: the API answers 404
  `conversation.not_found`, never 403, and neither lists nor counters nor search name
  it.

### Messages, threads, mentions, reactions

- Enter sends, Shift+Enter starts a new line. Markdown is shown with the same safe
  renderer as in the wiki (no raw HTML, only permitted link targets; images only from
  this installation, for other addresses only the image text appears). A message has at
  most 20,000 characters. What you type stays as a draft per conversation as long as
  the tab is open.
- A sent message is visible at once; if sending fails, the message shows "Send again".
  Sending again sends the same message (same `client_id`), never a second one.
- Only whoever wrote a message may edit it; it may be deleted by them or a moderator. A
  deleted message shows "This message was deleted.", its replies in the thread stay.
- **Threads:** "Reply in thread" opens the thread panel on the right. Replies are
  counted on the message ("2 replies"). The message itself is at the top of the panel,
  even if it is not in the loaded history (an older message, a link from the activity
  view or search): the panel then fetches it on its own (`GET /api/messages/{id}`, the
  same rights as the conversation, otherwise 404). Threads have exactly one level; the
  database checks that too (trigger `message_one_level_threads`).
- **Mentions:** `@` opens the person picker (from the directory, only those who may see
  the conversation's space: `GET /api/directory?space_id=…`; in a direct message only
  its participants; the input field is then a combobox with the list as a popup); the
  text then holds `@[Name](user:<id>)`. If an edit removes a mention, that person's
  still unread notification disappears; one already read stays. At most 50 per message.
  Only those who may see the conversation are notified; the composer names the others
  ("Not notified: … – cannot see this conversation"). This does not reveal whether
  someone belongs to a space: unknown, deactivated and unauthorised people are treated
  alike. If a person with `ai.use` mentions an agent that is a member of the space, it
  answers in the message's thread (M6;
  [`AI-AGENTS.md`](AI-AGENTS.md#mentioning-in-channel-and-thread)); its stop notice then
  appears as a system message in the thread, in channels too.
- **Reactions:** one emoji per click (quick picker in the interface; the API takes any
  single emoji up to 32 code points, no words). Clicking again takes your own reaction
  back.
- **Read:** what was visible in the conversation counts as read. Only other people's
  top-level messages count as unread; mentions also count in threads. The "New" marker
  shows where the unread part began on opening: before the oldest message after your
  own read position (`GET /api/conversations/{id}/read` → `last_read_message_id`,
  `last_read_message_at`, the time of the message read; both empty as long as nothing
  has been read there, in which case the unread counter applies). A conversation you do
  not see (also through an admin's inspection) answers like an unknown one (404
  `conversation.not_found`).

### Page discussion and system messages

Every wiki page has a discussion (the "Discussion" button on the page). It holds posts
and, in grey, what happened to the page: created, published, moved, moved to the trash,
restored, version restored. "Hide system messages" hides these lines. System messages
are written only by the worker, only in page and ticket discussions (the database
prevents them in channels and direct messages). Nobody replies to a system message (422
`message.bad_parent`). They carry the time of the change (in their id too), so they
stand in the order of the changes, even if a worker writes them later or in a different
order. They can be neither edited nor deleted, do not count as unread and notify
nobody. Changes to the content (Markdown or live saving) create no system message. An
import creates no messages per page; the discussions of imported pages start empty. If
a page is in the trash, its discussion is invisible to everyone too until the page is
restored; deleting the page for good deletes the discussion with it.

### Ticket discussion

Every ticket has exactly one discussion, created with the ticket
(`GET /api/tickets/{number}/thread`). Whoever may see the ticket may see it
(`ticket.read` in the space, from Reader up); whoever may write in the space may write
in it (`channel.post`). Whoever leaves the space no longer sees the discussion. The
worker writes a system message for each changed property (created, status, assignee,
priority, kind, parent ticket, due date, title, description, page linked or unlinked)
with the old and new value (the API resolves status, person and ticket names and page
titles when reading; a page the reading person may not see appears without title and
without id); title and description are only named, never reproduced. Tags on a ticket
create no system message. No ticket writes anything into channels and direct
messages. More on tickets: [`docs/TICKETS.md`](TICKETS.md).

### Activity

"Activity" lists mentions and replies in threads you take part in (as
the starter or with an earlier reply), newest first; also assignments of a ticket by
someone else (`assignment`, not when you take it over yourself) and posts in the
discussion of a ticket you work on or reported (`ticket_comment`, not in addition to a
mention or reply), and
changes to pages one watches (`page_watch`, [WIKI.md](WIKI.md#watching-pages)). "Open" jumps to the message, the tick takes an entry out of the open
list, "Mark all as read" resets the counter. An assignment shows who assigned it and no
text excerpt (it points to the system message in the ticket thread). The counter is in
the sidebar and in the window title ("(3) To Herd Cats"); above 99, counters show "99+".
Entries about conversations you may no longer see, or about deleted messages,
disappear. With agents (M6) come `approval` and `question` (cards of a run that ask
you) and `run_stopped` (a run of your own agent on a ticket did not finish or did not
start; for the responsible person, without a text excerpt). With M11 comes
`mail_paused` (a mailbox of your own or of a space you moderate is resting, without an
address, [`docs/MAIL.md`](MAIL.md)); a mail in a ticket's discussion (kind `mail`)
appears as a `ticket_comment` of the "Mail intake", its excerpt as text.

### Search

Ctrl+K searches pages, messages and (since M4) tickets together: channels of readable
spaces, your own direct messages, discussions of visible pages and tickets; an input
such as `HC-42` or `42` puts the visible ticket with that number first
(`GET /api/search`, see [`docs/TICKETS.md`](TICKETS.md#search)). Other people's direct
messages (not even during an inspection), system messages and deleted messages are
never found. With "Only in this space", direct messages drop out. A hit opens the
conversation at the message.

### What arrives live and what does not

Live (without reloading, through `/api/stream`): new, changed and deleted messages and
thread replies, reactions, read position from other tabs, new channels and channel
changes, the activity view and its counter, system messages of the page and ticket
discussion, new and changed tickets (`ticket.created`, `ticket.updated`, to everyone
who may see tickets in the space; only ids of the ticket and its space: the browser
reloads only what can concern the ticket, that is its view, the views of its space and
lists without a space filter, not those of other spaces; review M4 P4), the notice of
an inspection (to the participants, `dm.inspected`) and changed access: whoever is
added to a space, removed from it or has their role changed (directly or through a
group), or whose group membership changes, gets `access.changed`; the browser then
reloads everything shown, a conversation no longer visible says at once "This
conversation does not exist (any more) …", and the sidebar forgets it. The browser
collects events for 250 ms and then reloads each affected view once, not per event.
After every interruption it reloads the open views (`resync`); missed events are not
replayed.

The kind of a space (open, team, personal) never changes (`PATCH` with `kind` is 422);
access changes only through memberships, roles and groups.

## Inspection of direct messages

Only owners and administrators (`dm.inspect`), under "Administration → Direct message
inspection" (specification 5.5, plan M3 decision 6):

1. Search for the person. The list of their direct messages (who with whom, when last)
   is recorded as `dm.admin_lookup` in the audit, once per search.
2. Choose a conversation and give a **reason** of 10 to 500 characters (whitespace at
   the edges does not count). Without a valid reason there is no inspection (422).
3. The inspection is valid for **60 minutes** and only for this person; it shows all
   messages including thread replies, newest first, **read-only** (no input, no
   reaction, no editing or deleting). After that, or for anyone else, the API answers
   404 `dm_inspection.not_found`; a new inspection needs a new reason. A message of an
   agent with a personal mark (`personal`: what the person read through their own
   connector, see [`AI-AGENTS.md`](AI-AGENTS.md)) appears with place, author and mark,
   but without text.
4. The audit records `dm.admin_access` with the reason and the inspection. The
   participants see "Inspected by the administration on … (name)" in the
   conversation.

The inspection does not make the administrator a participant: she gets no live events,
no notifications and no search hits from the conversation.

## Worker and outbox

Every changing action writes an event into `event_outbox` in the same transaction (ids
only, never content). The **worker** distributes it to the handlers: notifications
(`notify_on_message`), system messages (`page_timeline`) and live delivery
(`publish_live`, a `NOTIFY herd_live`). Until M6 the dispatcher runs without DBOS (plan
M3, decision 1).

- **Roles:** `HERD_ROLE=worker` is a process of its own with only the internal port
  (`/health`, `/ready`, `/metrics` on 9090). `HERD_ROLE=all` (Compose) starts the
  worker inside the API process; there it shares the API's database pool (on purpose).
  Several workers are safe: they fetch separate rows (`SKIP LOCKED`), every effect
  becomes visible exactly once. A worker needs up to one database connection per
  handler (currently five), one for distributing, one for the metrics and one more for
  listening on `herd_outbox` (so currently up to eight; the default pool allows 15).
  In role `all` they come from the API's pool.
- **Lanes (review M4 P3, P10):** new events are distributed in batches (up to 500) onto
  lanes, one `event_lane` row per handler that wants them. Each handler works off its
  lane in a loop of its own, independently of the others: a backlog or a hang in one
  handler delays no other (live delivery arrives while `notify_on_message` is stuck on
  a lock).
- **Delivery at least once, effect exactly once:** a batch of a lane (up to 100
  events) is one transaction: delivery records (`event_delivery`), the handler's
  effects and ticking off the lane rows are committed together or not at all. If one
  event fails, only its effect is rolled back (savepoint), its neighbours in the batch
  go through. If the worker dies midway, the next batch fetches the same rows. The
  handlers are idempotent: no duplicate notification, no duplicate system message. An
  event is distributed as soon as none of its lanes is open any more.
- **Order:** a worker passes the events of a lane to the handler in the order they
  arose (as before). After a retry or with several workers there is no order;
  different handlers can be at different events. No handler relies on it (system
  messages carry their time from the event).
- **Timing:** the worker wakes up at every commit with events (`NOTIFY herd_outbox`),
  otherwise every 2 s; each lane also looks for retries that have come due every 2 s.
  If a handler fails on an event, its lane waits 2^attempts seconds for it (at most 5
  minutes); after 10 failed attempts the lane gives it up (log `outbox.failed`, without
  payload). The event counts as "failed" as soon as its other lanes are done.
  Distributed events are deleted after 7 days (at most 1,000 per minute); failed ones
  stay in the table (gauge `herd_outbox_failed`).
- **Time limit per handler:** every handler call has at most
  `HERD_WORKER_HANDLER_TIMEOUT_SECONDS` (default 30 s), enforced in Python and in the
  database (`lock_timeout` and `statement_timeout` of the transaction): a handler stuck
  on a lock is aborted. This counts as a failed attempt (log `outbox.handler_timeout`,
  metric `result="timeout"`), with the usual wait. That lane's batch ends there; its
  other events stay due for the next batch without a counted attempt. Other lanes do
  not wait.
- **Throughput:** one worker distributes a good 400 events per second during a burst
  of new tickets, two about 700 (measured in `docs/STECKBRIEF.md`, the fact sheet
  (German)).
- **Ready (`/ready`)** is the worker as long as its loops run, the last pass of each
  loop reached the database and each has finished a batch or found nothing due within
  four time limits (default 120 s).
- **Updating:** the lanes come with a migration (`event_lane`,
  `event_outbox.routed_at`). A worker of the previous version knows no lanes and still
  delivers by itself; the delivery record prevents duplicate effects until it is
  replaced. The previous version's columns `event_outbox.attempts` and
  `next_attempt_at` were dropped with M9 (migration `5b8d2f6a9c13`, before the first
  release); a worker from before the lanes may no longer run against this schema.
- **Without a worker** messages are still created, but nobody gets them live, and
  notifications and system messages do not appear; the events wait and are caught up
  as soon as a worker runs. A browser then sees new messages only on reloading (or
  after up to 60 s in the open conversation). The alert `HerdWorkerAbsent` reports
  this.
- **Importing handler modules:** the worker knows only handlers whose module is loaded.
  Every module with handlers belongs in `backend/app/worker/handlers.py`, which
  `app/worker/main.py` imports before the start; a test starts a fresh process that
  imports only the worker.
- **Chart and Compose:** in the chart the worker is a Deployment of its own
  `<release>-worker` (`worker.replicas`, default 1; `worker.env`, `worker.resources`)
  with a headless Service `<release>-worker` for the ServiceMonitor; its NetworkPolicy
  allows only DNS and the database. In Compose it is inside `app` (role `all`); the
  overlay `deploy/compose/compose.nodes.yml` starts it as a service of its own beside
  two API nodes (`SMOKE_NODES=1 bash deploy/compose/smoke.sh` checks with it: a message
  to node A, the event in node B's stream).
- **Metrics** (port 9090), only from processes with a worker (role `worker` or `all`;
  an API pod does not report them rather than pretend an empty queue), read from the
  database every 10 s, even while a pass hangs: `herd_outbox_pending` and
  `herd_outbox_oldest_pending_seconds` (open events, the oldest in seconds),
  `herd_outbox_failed` (given-up events in the table; survives restarts),
  `herd_worker_last_pass_timestamp_seconds` (Unix time of the last finished batch or
  pass with nothing due, per worker), and `herd_outbox_dispatch_total{handler,result}`
  with `ok`, `duplicate`, `error`, `timeout`, `failed`. Logs: `outbox.handler_failed`
  and `outbox.handler_timeout` (warning: event, type, handler, error class),
  `outbox.failed`, `outbox.pass_failed`, `outbox.metrics_failed`.
- **Alerts** (the chart's PrometheusRule):
  - `HerdOutboxBacklog`: the oldest open event is older than 5 minutes (critical).
  - `HerdOutboxFailed`: `herd_outbox_failed` has risen in the last 15 minutes
    (warning); it also fires for 15 minutes when a fresh Prometheus sees the value
    above 0 for the first time. A restart or new pod with the same value stays quiet.
  - `HerdWorkerStalled`: a worker has not finished a batch for more than 3 minutes,
    for 2 minutes (warning, per pod).
  - `HerdWorkerAbsent`: API pods are running (`herd_sse_connections`), but no worker of
    their release reports, for 5 minutes (critical; for instance `worker.replicas: 0`).
    The alert matches workers and API by the chart's service names (job
    `<release>-worker` belongs to `<release>-internal`).

## Live delivery (SSE)

Every tab opens a connection `GET /api/stream` (server-sent events) at the public port.
It carries only ids (`{conversation_id, message_id, parent_id}`), never content; the
browser loads what it wants to show with its normal rights.

- **Path of an event:** commit → worker → `publish_live` → `NOTIFY herd_live` → each
  API process (one `LISTEN` connection of its own per process, outside the pool) takes
  what has arrived (up to 200 events), checks for this whole batch with at most two
  queries which of its open connections may see which event (session valid, person
  active, conversation visible now), and sends it only there; what is pending for one
  connection goes out in one write.
- **Falling behind is bounded:** if the oldest waiting event of an API process is older
  than `HERD_LIVE_MAX_LAG_SECONDS` (default 5 s), the process discards everything
  waiting and sends every connection `resync` (log `live.fell_behind`), rather than
  delivering later and later. Measured (100 connections, 50 messages/s,
  `docs/STECKBRIEF.md`, the fact sheet (German)).
- **After a lost connection** the process re-establishes the `LISTEN` connection after
  1 s; the wait grows (up to 30 s) only as long as attempts fail, and starts again after
  every working connection. A message written at one API node thus also arrives at
  every other (checked with two real processes, `tests/test_live_two_nodes.py`).
- **Limits:** at most **5 connections per sign-in** and **10 per person** (across all
  their sign-ins) **per API process**; the next gets 429 `live.too_many_streams`, and
  the interface says "Too many windows open: live updates paused". The limits apply
  per process: behind a load balancer a person can hold ten per API pod. Per
  connection the process buffers at most 100 events; if the buffer overflows,
  `resync` comes.
- **Ending:** when the sign-in ends (signing out, expiry, deactivation), the connection
  gets nothing more from the next event on and is closed after 30 s at the latest; a
  new attempt gets 401. On SIGTERM the API process closes its connections first; the
  browsers reconnect after 5 s (`retry: 5000`), then with a growing wait (5, 10, 30,
  60 s).
- **Metrics:** `herd_sse_connections` (open connections),
  `herd_live_events_total{type}` (received events per type), `herd_live_queue_depth`
  (received, not yet distributed), `herd_live_delivery_lag_seconds` (histogram: from
  the arrival of the `NOTIFY` to the hand-over to the connections),
  `herd_live_resyncs_total{reason}` (`lag`, `overflow`, `reconnect`, `check_failed`).
  Logs: `live.payload_dropped`, `live.check_failed`, `live.deliver_failed`,
  `live.fell_behind`, `live.session_check_failed`, `listen.connection_lost`.
- **Known limit (noted for M6):** the unread counters
  (`GET /api/conversations/unread`) count all unread messages per visible conversation
  on every request; this costs time in proportion to what is unread (measured 13–22 ms
  with 239, 187–237 ms with 200,239 unread in one channel). Live events trigger the
  request; the browser bundles them (one request per 250 ms), the counting itself is
  not yet bounded.
- **Known limit (review M3 N13, review M4 P11; left as a limit with M9): ids as
  position.** Read position and `after` cursor are message ids (UUIDv7, that is time).
  A system message gets the id of the time of its change, not of its entry; the worker
  writes it only afterwards. The window is as large as the outbox's backlog: usually
  milliseconds, with a backlog seconds to minutes. A message that lands behind a
  person's read position in this window never counts as unread for them (system
  messages do not anyway), and a request with `after` skips it; the browser reloads
  pages whole and so sees it. A solution (a sequence in commit order or a window) is
  not planned: only system messages are affected, which never count as unread. The
  endpoint of its own for the read position (N9) was built with M9 (see "Read"). One
  `NOTIFY` per write (review M3 N17) stays; since the lanes the worker sends one per
  batch, identical NOTIFYs of a transaction collapse, and the load test measures the
  write limit (`docs/STECKBRIEF.md`, the fact sheet (German)).

### Operation behind a reverse proxy

`/api/stream` is an ordinary, long GET response (`text/event-stream`). For proxy and
ingress this means:

1. **Buffering off.** The app sends `X-Accel-Buffering: no` (nginx and ingress-nginx
   honour it) and `Cache-Control: no-store`. A proxy that collects or compresses
   responses holds the events back until the buffer is full: switch buffering and
   compression off for `/api/stream` there.
2. **Read timeout:** the app sends a comment (`: ping`) every 15 s. Any idle timeout
   above 15 s is enough; 1 h is recommended so that quiet connections are not
   re-established all the time. A limit on the whole duration of a response (such as
   `timeoutSec` on the GKE ingress) ends the connection regularly; the browser then
   reconnects after 5 s and catches up, nothing is lost.
3. **HTTP/2 to the browser.** Over HTTP/1.1 browsers allow only 6 connections per host;
   every tab holds one of them permanently. With several tabs, other requests then
   wait. TLS with HTTP/2 at the proxy fixes this (towards the app it may stay
   HTTP/1.1).
4. **Several API replicas:** no sticky sessions needed. Each pod needs one additional
   database connection (LISTEN) and at most two short queries per batch of events if it
   holds connections for them.

Example nginx in front of Compose (in addition to the block for live editing in
[`WIKI.md`](WIKI.md#operation-behind-a-reverse-proxy)):

```nginx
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
```

ingress-nginx: `nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"` and
`proxy-send-timeout: "3600"` (as in
`deploy/helm/to-herd-cats-ai/ci/production-values.yaml`; the app's header switches
buffering off per response). The chart sets no annotation by itself; `values.yaml`
describes them under `ingress.annotations`. As for live editing, these notes follow the
controllers' documentation; only direct access and Compose are tested here.

### How to recognise problems

- New messages appear only after reloading or after a minute: the worker is not
  running (the worker's `/ready`, `herd_outbox_pending` grows) or the proxy buffers
  `/api/stream` (in the developer tools no events arrive although the connection is
  open).
- "Live updates interrupted – trying again …": the connection breaks off (proxy
  timeout, restart of a pod); with every reconnect the browser catches up.
- "Too many windows open": more than 5 tabs of the same sign-in (or 10 of the same
  person) at the same API process.
- `herd_outbox_oldest_pending_seconds` rises steadily: a handler fails or runs into the
  time limit (`outbox.handler_failed`, `outbox.handler_timeout` in the worker's log),
  or the worker cannot keep up (more worker replicas help).
- `herd_live_resyncs_total{reason="lag"}` rises: an API process cannot keep up with
  distributing (the pod's CPU, the database); the browsers then reload instead of
  receiving live. `herd_live_delivery_lag_seconds` shows how late delivery is.
