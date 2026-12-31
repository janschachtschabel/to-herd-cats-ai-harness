# MCP: the system as an MCP server and as an MCP client

**English** · [Deutsch](de/MCP.md)

Since M8 the system opens up in both directions (plan
`docs/superpowers/plans/2026-11-15-m8-oeffnung.md`):

- **Outwards, as an MCP server:** external AI clients such as Claude Code and Codex
  read and work over the endpoint `/mcp` with an [access token](#access-tokens), never
  with more rights than the person and only in the token's spaces
  ([The endpoint `/mcp`](#the-endpoint-mcp)). [External agents](#external-agents) are
  team members that pick up tickets from outside with an agent token and take them up
  to "In review". If the administration allows it, a person also
  [gives the system's own AI members work](#giving-ai-members-work) from her client.
- **Inwards, as an MCP client:** the system's own agents call tools of
  [external MCP servers](#external-mcp-servers), each approved on its own, with stored
  access ([connectors](#connectors), also [OAuth](#oauth-connectors)) and templates
  from the [catalogue](#catalogue) (GitHub, GitLab, your own).

Operation (reverse proxy, settings, limits, metrics and alerts) is under
[Operation](#operation), what an external client can and cannot see under
[Security](#security-what-an-external-client-sees). Using agents:
[`AI-AGENTS.md`](AI-AGENTS.md), AI connections and policy: [`AI.md`](AI.md), tickets:
[`TICKETS.md`](TICKETS.md).

![The profile's access tokens, with which an AI client such as Claude Code or Codex works over MCP](images/tour/en/30-access-tokens.webp)

## Access tokens

External AI clients (Claude Code, Codex) sign in at the endpoint `/mcp` with a
**personal access token**. A token acts as its person, never with more rights than
she has, and only within its scope.

### Who may hold tokens: `mcp.use`

- The right `mcp.use` is never stored on the person. It applies to **every active
  person except guests** while the **organisation's MCP switch** is on (default: off),
  **except whoever explicitly has no AI**: if a person's personal AI assignment says
  "No AI" (`no_ai`), she has no `mcp.use` either, since an external client is an AI
  that reads the organisation's data. A model, on the other hand, is not needed for
  `mcp.use`: whoever has no assignment at all (no default, no group) keeps `mcp.use`.
  When "No AI" is set, the person's tokens answer 401 at once; when it is removed
  again, they are valid again.
- The switch is set by people with `ai.manage` in the AI administration
  (`PUT /api/ai/mcp`). Every change is in the audit (`mcp.settings_set`, with old and
  new value), and every active person gets `access.changed`, so that her client
  reloads `mcp.use`.
- Without `mcp.use` nothing of the feature can be seen: one's own token routes answer
  404 `token.not_found` as for an unknown ID, and every token of the person answers 401
  at the endpoint like an unknown one. When the organisation switches it on again, the
  tokens that are neither revoked nor expired are valid again.
- `/api/auth/me` names `mcp.use` under `permissions`; the interface decides only by
  that.

### Data location of the endpoint

For a space's AI policy, an external client counts like a connection with
`data_location = external`: through a token only what such a connection could read is
readable. Spaces with policy `none`, spaces with `restricted` without `external` and
everything with an AI lock (`no_ai`) do not exist for the token. If the clients run in
house, the administration sets the data location organisation-wide to `eu` or `local`
(the same setting, with audit). **Drafts** are never readable through a token, not
even for the space's editors.

### Creating, showing, revoking

- `POST /api/tokens` with `name` (up to 80 characters), `mode` (`read` or `write`),
  `expires_in_days` (required, 1 to 365) and optionally `space_ids` (1 to 50 spaces
  the person may read now, else 422 `token.space_invalid`, the same for unknown and
  invisible spaces). Without `space_ids`, "all my spaces" applies: all spaces the
  person may read, without other people's personal spaces (also for admins).
- The answer holds in `secret` the **token's clear text, exactly this once** (prefix
  `herd_pat_`, then 256 bits of randomness). Only the SHA-256 hash is stored; a lost
  token cannot be shown again, only revoked and created anew.
- `GET /api/tokens` (paginated, newest first): one's own tokens with name, kind, mode,
  scope, expiry, last use (to the minute, written at most once a minute) and
  revocation. Never with hash or clear text.
- `DELETE /api/tokens/{id}`: revokes one of one's own tokens (204, also when it was
  already revoked; only once in the audit). Other people's tokens answer like unknown
  ones (404 `token.not_found`).

### Administration

People with `ai.manage` (all others: 404 `ai.not_found`):

- `GET /api/ai/mcp`, `PUT /api/ai/mcp` (`enabled`, `data_location`, `agents_enabled`,
  `version`; `agents_enabled` left out stays as it is; 409
  `mcp.settings_version_conflict` for an outdated version). `agents_enabled` is the
  switch for [giving AI members work](#giving-ai-members-work), off by default.
- `GET /api/ai/mcp/tokens` (paginated): all tokens of the organisation, only metadata
  and whom they belong to.
- `DELETE /api/ai/mcp/tokens/{id}`: revokes any token of the organisation (audit
  `access_token.revoked` with the person it belongs to). Both also work while the
  switch is off.

### In the interface

- **Own tokens:** user menu → "Access tokens" (`/profile/tokens`, also linked in the
  profile), only with `mcp.use`. Create with a name, "Read only" or "Read and write",
  all or selected spaces and the validity in days. Afterwards a dialog shows the clear
  text exactly once, with a copy button, a warning and the commands for Claude Code and
  Codex (with this installation's address and `$HERD_TOKEN`). Per token: state
  (active, expired, revoked), last use, "Calls" (the latest tool calls with outcome
  and duration) and "Revoke" (with a confirmation question).
- **Administration:** Administration → AI settings → External tools (MCP) → "MCP access" (`/admin/ai/mcp`, only with
  `ai.manage`): the switch, the clients' data location (saved with the version read;
  on 409 the choice stays and can be saved again) and all tokens of the organisation
  with their person or agent, calls and revoking.
- What was written through a token (messages, comments, entries of the ticket and page
  timelines, proposals, page versions) carries the AI mark and "via token "Name""; a
  page version from `/mcp` is called "Via MCP".

### Rights of a token

At **every call** the token is resolved anew, nothing is cached:

- Readable is the intersection of the **person's rights** (as they are now: role,
  groups, memberships), the **token's scope** and what the **AI policy** allows for
  the endpoint's data location. If a space is taken from the person, it is gone for
  the token at once.
- A `read` token writes nowhere. A `write` token writes at most in the spaces of its
  scope and only what the person may do there herself (the tools for it:
  [The endpoint `/mcp`](#the-endpoint-mcp)).
- If the person is no longer active, becomes a guest, gets "No AI" or the switch is
  off, the token answers 401.

### Security

- The token goes only in the header `Authorization: Bearer <token>`, never in the URL.
- Clear text and hash are never in logs, audit, outbox, error messages or URLs (test
  `test_token_secrecy.py`). The audit names kind, mode, size of the scope and expiry
  (`access_token.created`) or the revocation (`access_token.revoked`).
- Unknown, revoked, expired, person inactive or without `mcp.use`: everywhere the same
  answer 401 `token.invalid`, along the same path (one lookup by the hash, then one
  decision), so that the answer gives nothing away.
- **Rate limit per token** in PostgreSQL, shared by all API nodes:
  `HERD_MCP_RATE_PER_MINUTE` calls per minute (default 120, 1 to 10,000); beyond that
  429 `mcp.rate_limited` with `Retry-After`.

The settings are under [Operation](#settings). In the code:
`backend/app/modules/tokens/resolve.py` resolves a token at every call to the person's
actor with scope, mode, token name and data location;
`backend/app/modules/tokens/reach.py` says in SQL what such an actor may read.

## The endpoint `/mcp`

External AI clients (Claude Code, Codex and any other MCP client) read and work over
`https://<installation>/mcp` with an access token (plan M8, Tasks 2 and 3). The
endpoint speaks MCP over **Streamable HTTP, stateless**: every request is a `POST`
with one JSON-RPC message and gets exactly one JSON answer. There are no sessions
(`Mcp-Session-Id`), no server streams (`GET` and `DELETE` answer 405) and only
**tools** (`tools`), no `resources`, `prompts` or `sampling`. Every API node can answer
every request; nothing stays behind in the process. Clients with the handshake
(`initialize`, protocol 2025) and clients of the stateless protocol (2026-07-28,
`server/discover`) are both served.

### Connecting a client

First create a token under the personal settings ("Access tokens") (`read` for
reading, `write` for working; preferably only with the spaces needed and a short
validity) and put the clear text into an environment variable, such as `HERD_TOKEN`.
The token never belongs in a file that is checked in, and never in a URL. The syntax
below was checked on 15.11.2026 against the documentation of Claude Code
(code.claude.com/docs/en/mcp) and the source code of Codex (`codex-rs`: `mcp_cmd.rs`,
`config/src/mcp_types.rs`); a run of the two clients against an installation was not
possible from here.

**Claude Code**, as a command (transport `http` is Streamable HTTP):

```bash
claude mcp add --transport http herd https://herd.example.com/mcp \
  --header "Authorization: Bearer $HERD_TOKEN"
```

The shell inserts the clear text here, and Claude Code stores it in its configuration
(scope `local` or `user`: in `~/.claude.json`). If you do not want that, enter the
server in the project's `.mcp.json`; Claude Code inserts `${HERD_TOKEN}` from the
environment only when connecting, so the file never contains the token:

```json
{
  "mcpServers": {
    "herd": {
      "type": "http",
      "url": "https://herd.example.com/mcp",
      "headers": { "Authorization": "Bearer ${HERD_TOKEN}" }
    }
  }
}
```

Whether the connection stands is shown by `/mcp` in Claude Code (an invalid token
appears as a failed connection with 401). The variable's name is free, just not one of
the credentials Claude Code deliberately leaves empty for remote servers (such as
`ANTHROPIC_API_KEY`, `HTTPS_PROXY`, `NPM_TOKEN`).

**Codex**, in `~/.codex/config.toml` (Codex reads the token from the environment at
every request and sends it as `Authorization: Bearer`; with `bearer_token_env_var` it
attempts no OAuth sign-in):

```toml
[mcp_servers.herd]
url = "https://herd.example.com/mcp"
bearer_token_env_var = "HERD_TOKEN"
```

or as a command `codex mcp add herd --url https://herd.example.com/mcp
--bearer-token-env-var HERD_TOKEN`.

Other clients: Streamable HTTP, `POST` to `/mcp`, header `Authorization: Bearer
<token>`, no `Origin`. What stands between client and API is described in
[Reverse proxy and ingress](#reverse-proxy-and-ingress).

### Tools

They are the tools of the agents' catalog (`agents/toolbox/catalog.py`), with the same
descriptions and arguments, not a second list. Only those that work without a run are
offered.

With every token (reading):

| Tool | What it does |
|---|---|
| `search` | search in pages, tickets and converted files by words and, with the semantic index, by meaning ([AI.md](AI.md#searching-by-words-and-by-meaning)) |
| `read_page` | a page (Markdown) by ID, a long one in parts, with the files on it |
| `read_attachment` | the text of a converted file on a page by ID, in parts (since M5 rest; like `read_page`: never on a draft, never locked, only in the token's spaces) |
| `read_ticket` | a ticket by key (`HC-12`) |
| `list_tree` | without `space_id` the readable spaces, with `space_id` its page tree, optionally only pages changed since a time |
| `list_versions` | a page's versions (without content; like for people it needs `page.edit`, so a `write` token) |
| `search_tickets` | tickets by text and filters, also changed since a time |
| `list_calendars` | the calendars of the token's spaces (since M10, [Calendars](#calendars-read-only)) |
| `list_events` | the events of a period (at most 62 days, pages of 50), optionally of one calendar, in a time zone (without one the person's, otherwise UTC) |
| `read_event` | an event by ID: version, time, rule, location, status, invitees (never an address), text |
| `list_boards`, `read_board` | the whiteboards of the token's spaces that are not locked for AI; what stands on one ([Whiteboards](WHITEBOARDS.md)) |

Additionally with a `write` token:

| Tool | What it does |
|---|---|
| `create_ticket` | create a ticket in a space |
| `comment_ticket` | comment on a ticket (a message in the ticket thread) |
| `set_ticket_status` | set the status, at most up to the category "In review"; "Done" and "Cancelled" are set by people |
| `link_ticket_page` | link a page to a ticket |
| `propose_page_change`, `propose_new_page` | make a page proposal; a moderator decides |
| `update_page` | change a page directly, only in spaces with `agent_write_policy = direct` (otherwise the hint comes to make a proposal); in two steps: first diff and check value, then save with the same content and the check value |
| `post_message` | a message into a channel of a space of the token |

Not over `/mcp`: tools that need a run (question, result, memory, skills, earlier runs,
the run's conversation), tools with a release, `find_free_time` and any writing into
calendars (see below). `assign_ticket` belongs to the tools of the next section. An
unknown tool name is a protocol error (`-32602`).

### Giving AI members work

With the switch **"Give AI members work through tokens"** (Administration → AI settings → External
tools (MCP) → MCP access, off by default) a person gives the system's own agents work from her AI client.
Only a **personal `write` token** is offered these tools, never a `read` token and never
an external agent's:

| Tool | What it does |
|---|---|
| `list_agents` | the agents she may ask: name, introduction, ID |
| `ask_agent` | gives an agent a task; it arrives as her message in her direct messages with the agent, marked with the token's name, and a run begins. Only with a token **without a limit to spaces**, as the run works with all her rights |
| `assign_ticket` | assigns a ticket to a person or an agent, with the reason as a comment; the right is the app's (`ticket.assign`, moderators). An agent begins its run on the ticket |
| `get_agent_run` | how a run is doing that **this token** began, and its answer once it is done |

How a task goes, for example in Claude Code: "Ask the agent Ava to summarise the
minutes of the last three meetings, and fetch the answer when it is done." The client
calls `list_agents`, `ask_agent` and, after a while, `get_agent_run`. The whole
conversation also stands in the app.

- **One task at a time.** While the agent still works in the direct messages, or waits
  there for an answer, `ask_agent` refuses and sends nothing.
- **Questions and releases are answered in the app alone.** `get_agent_run` says that
  the agent waits; a client can neither answer nor release anything.
- **An agent that [works on its own](AI-AGENTS.md#agents-that-work-on-their-own) then acts
  without asking.** The person's own token gives the task, so nobody releases it first, as the
  AI chat would have her do. Give a client a token that may write only if that is fine.
- **Budget.** Every run counts for the person, as if she had asked in the app: against
  her budget, the agent's and the organisation's ([`AI-AGENTS.md`](AI-AGENTS.md)).
- **Not every answer goes out.** The agent works with the person's rights and may read
  more than the token. `get_agent_run` therefore hands an answer out only when the token
  could read everything behind it **now**: no draft, no page locked for AI, no space
  outside the token's or closed to the [endpoint's data
  location](#data-location-of-the-endpoint), nothing from Drive, her mailbox, her own
  calendar or her own connectors. An answer also stays in the app when the agent looked
  into calendars or for free times (a client reads calendars itself), searched its earlier runs or asked an external MCP server. The earlier
  answers in the conversation count too, deleted ones as well, since an agent repeats
  what stands there: **Start afresh** in the direct messages ends that for new tasks, and is needed at the
  latest when more than 200 runs stand behind an answer.
  An answer to a question the [AI chat](CHAT.md#asking-ai-agents) asked there stays in the
  app as well. When an answer stays, `get_agent_run` says that the answer stands in the app alone.
- **What is not judged:** what people wrote where the agent works (the person's messages
  in the app, the comments in the thread of the ticket it was assigned), and the text of
  the agent's skills and instructions. An answer may repeat them.
- **Switching off** takes the tools away at once, also for clients already connected.
  Runs under way go on and are seen in the app.
- What agents do not get from here: a client makes no calendar events. An agent asked to
  can propose one, which the person accepts in the app.

### Calendars, read only

Since M10 (plan `docs/superpowers/plans/2026-11-18-m10-kalender.md`, decision 21) every
token, also a `read` token and an agent token, reads calendars with `list_calendars`,
`list_events` and `read_event`: the same tools as those of the system's own agents
([`AI-AGENTS.md`](AI-AGENTS.md), "Reading calendars"), but a client from outside is
neither a run nor a place, so a rule of its own, narrower, applies to it
(`calendars/agent_sight.for_client`):

- **Which events:** only those of the token's spaces the person belongs to (the
  calendar's list rule, [`CALENDAR.md`](CALENDAR.md); never through the admin right:
  even an admin's token sees no calendar of another team or personal space, even when
  the scope names it), without spaces whose AI policy excludes the
  [endpoint's data location](#data-location-of-the-endpoint). The person's own personal space
  is a space like any other here.
- **Private events are always "busy"**: the time and "busy … (no details)", without
  title, location, text and invitees, also for the token of their organiser and of
  their invitees.
- **Events the person sees only as an invitee or organiser** (in a space she does not
  read through the token) do **not come at all**; `read_event` answers for them as for
  an unknown ID.
- **Mirrored calendars** (kind `external`, a provider's linked calendar) never come
  over `/mcp` in M10, neither in lists nor by ID: their content would otherwise pass on
  to a third client. Subscribed calendars (`.ics` addresses) come like the system's
  own.
- **Not over `/mcp`:** `find_free_time` (busy times come from spaces outside the
  token's scope), `propose_event` (needs a run), `create_event`, `update_event` and
  `invite_external` (they write; the last needs a release), not even for a `write`
  token.
- Titles, locations and texts often come from outside (import, subscription): the
  client should treat them as data, not as instructions.

### Nothing from Drive and mail

Since M11 (plan `docs/superpowers/plans/2026-12-03-m11-drive-und-mail.md`, decision
24) `/mcp` offers **no** tool for Google Drive or mailboxes, to no token (personal or of
an external agent, `read` or `write`): neither `list_drive_links`, `search_drive`,
`read_drive_file` nor `search_mail`, `read_mail`, `draft_mail` or `send_mail`; a call by
name is an unknown tool. A provider's content would otherwise pass on to a third
client. `read_ticket` and `read_page` name no Drive links and not which mail a ticket
came from (no mailbox, no Message-ID); a ticket that came from a mail is an ordinary
ticket and stays readable, just as the search only finds what was taken over into
tickets, messages or pages, with their rights. Proofs:
`tests/test_private_path_m11_mcp.py`, `_search.py`, `_notifications.py`.

### What a token reads and writes

- Readable is what the sections [Rights of a token](#rights-of-a-token) and
  [Data location](#data-location-of-the-endpoint) say: the person's rights ∩ scope ∩ AI
  policy for the endpoint's data location, never drafts, never anything with an AI
  lock. What the token may not read answers **exactly like an unknown ID** ("Nothing
  found (or not readable)."), also in the search and in lists.
- Writing only with a `write` token, only in the scope's spaces and only what the
  person may do there herself (a `write` token of a person who only reads writes
  nothing).
- What a token writes belongs to **its person** and carries the **AI mark**: the
  token's name in `via_token` on the message, the ticket, the page proposal and the
  page version (source `mcp`; also when a proposal is accepted). Proposals and versions
  with `via_token` have `ai: true`. Messages through a token mention nobody and start
  no agent's run.
- The **system entries of the timeline** a call triggers (ticket created, status
  changed, page linked, page proposal made) also carry the token's name in
  `via_token`. The outbox events name only the token's ID for it (`token_id` in the
  payload, set around every tool call, `outbox.through_token`); the handler reads the
  name when it writes the entry.
- A refusal (not found, not allowed, status "Done") and a conflict with a change made
  meanwhile ("Changed meanwhile (…): read it again.") are **tool errors**
  (`isError: true`); the tool has then written nothing. Invalid arguments name only the
  fields, never their values. An unexpected error is "The call failed. Try again
  later.", without details; whatever the call had already written is rolled back.
- Every call of a writing tool is in the **audit** (`mcp.write_call` on the token, with
  the tool and the kind of outcome, never with content).

### Protecting the endpoint

- **No browser**: a request with an `Origin` header is refused (403
  `mcp.origin_refused`), valid token or not (protection against DNS rebinding and
  against pages with an inserted token). There are no CORS headers. A session cookie
  does not open `/mcp`.
- **Token**: only `Authorization: Bearer`; every kind of invalid token answers 401
  `token.invalid` with `WWW-Authenticate: Bearer realm="to-herd-cats-ai",
  error="invalid_token"`. Rate limit per token as above (429 `mcp.rate_limited`,
  `Retry-After`); every HTTP request counts.
- **Sizes**: requests at most `HERD_MAX_BODY_BYTES` (413), answers at most 1 MiB, the
  text of a tool result at most 100,000 characters (cut after that, with a note).
- **Error shape**: refusals before the MCP part (403, 401, 405, 429) come as JSON-RPC
  errors without `id`, with the usual error (`code`, `message`, `trace_id`) in
  `error.data`; errors in the MCP part as the SDK's JSON-RPC errors, without internal
  details.

### Usage per token

Every tool call is counted (`mcp_call`: token, tool, kind of outcome `ok`, `refused`,
`invalid` or `failed`, duration, time; only IDs, never arguments or results) and in the
metric `herd_mcp_calls_total{tool, outcome}`. The rows stay 90 days: the worker's due
loop deletes older ones once a minute in batches of at most 1,000
(`MCP_CALL_RETENTION` in `app/worker/due.py`, index on `created_at`; see
[`AI-AGENTS.md`](AI-AGENTS.md#retention)). A revoked token keeps its rows until
then.

- `GET /api/tokens/{id}/calls` (paginated, newest first): the calls of one of one's own
  tokens (`mcp.use`; other people's tokens 404 `token.not_found`).
- `GET /api/ai/mcp/tokens/{id}/calls`: the same for any token of the organisation
  (`ai.manage`; otherwise 404 `ai.not_found`).

Log lines `mcp.tool_call` name the person, tool, kind of outcome and duration; the
token itself, arguments and results are in no log line (test
`test_mcp_endpoint_usage.py`).

### Structure

- `backend/app/mcp/endpoint.py`: the route (`Origin`, token, method, error shape);
  `backend/app/mcp/server.py`: per request one SDK `Server` (low level, only
  `tools/list` and `tools/call`) with a stateless session manager, the answer
  collected and sent as one answer once the request's transaction stands. Only
  `backend/app/mcp/` imports the SDK.
- `backend/app/modules/mcp_tools/`: which tools (`exposed.py`), one call
  (`service.py`: checking arguments, savepoint, `mcp_call`, audit), the token's write
  context (`context.py`) and usage (`usage.py`). Reading tools take a `CallContext`,
  writing ones a `WriteContext`, which runs (`ToolContext`) and tokens
  (`TokenContext`) serve alike; mypy keeps the tools of `/mcp` away from everything
  that needs a run.
- Tests: `tests/test_mcp_endpoint.py`, `test_mcp_read_tools.py`,
  `test_mcp_write_tools.py`, `test_mcp_endpoint_usage.py`, `test_mcp_offered_tools.py`
  (a real SDK client over ASGI against the app).

## External agents

An external agent (plan M8, decisions 11 and 12; use:
[`AI-AGENTS.md`](AI-AGENTS.md#external-agents-since-m8)) works from outside over `/mcp`,
with an **agent token** instead of a personal one. For example a Claude Code or Codex
that a team runs as a colleague: it picks up tickets, works on them and takes them up
to "In review".

### Issuing agent tokens

People who manage the agent (`agent.manage`; all others 404 `agent.not_found` as for an
unknown agent):

- `POST /api/agents/{id}/tokens` with the same fields as a personal token (`name`,
  `mode`, `expires_in_days`, optionally `space_ids`). The answer holds the clear text in
  `secret`, **exactly once**, with the prefix `herd_agt_`.
  - Only for external agents (422 `token.agent_not_external`).
  - Only while the responsible person has `mcp.use` (switch on, active, no guest, not
    "No AI"; otherwise 422 `token.responsible_without_mcp`).
  - `space_ids`: only spaces the agent may read (membership or open space), otherwise
    422 `token.space_invalid`. Without: all these spaces.
- `GET /api/agents/{id}/tokens` (paginated, newest first; only metadata, with
  `agent_id`), `DELETE /api/agents/{id}/tokens/{token_id}` (revocation, 204,
  idempotent; another agent's token answers 404 `token.not_found`),
  `GET /api/agents/{id}/tokens/{token_id}/calls` (the token's calls: the agent's
  activity over `/mcp`).
- In the database the token belongs to the **responsible person** (`user_id`) and
  names the agent (`agent_id`, kind `agent`). It does not appear in the person's own
  token list; the administration (`GET /api/ai/mcp/tokens`) shows it with `agent` (ID
  and name) and revokes it like any token.
- Audit: `access_token.created` (with `agent_id`, kind, mode, scope, expiry) and
  `access_token.revoked` (with `agent_id`), never hash or clear text.

### Rights of an agent token

Resolved anew at every call, as with personal tokens:

- Readable and writable is the intersection of the **agent's memberships** (its role
  per space; in open spaces it reads), the **responsible person's rights**, the
  **token's scope** and the **AI policy** for the endpoint's data location; never
  drafts. If a space is taken from the agent or the person, it is gone at once.
- **At most level 2**, and only up to the agent's level: a `write` token of an agent on
  level 2 gets the reading tools, `list_my_tickets`, `claim_ticket`, `create_ticket`,
  `comment_ticket`, `set_ticket_status`, `link_ticket_page`, `propose_page_change` and
  `propose_new_page`; never `update_page` or `post_message` (level 3). On level 1 or
  with a `read` token only the reading tools (since M10 also the three of the calendar,
  in the agent's spaces the responsible person belongs to as well (never through her
  admin right)) and `list_my_tickets`. The agent's tool grants (`agent_tool`) narrow it
  further: only what stays `allow` is offered.
- The agent **rests** (the token answers 401 `token.invalid`, like an unknown one)
  while it is not active (paused or draft), its responsible person has no `mcp.use`
  (inactive, guest, "No AI", switch off) or another person is responsible for it. A
  change of responsibility **revokes** all its tokens (audit `agent.updated` with
  `tokens_revoked`), so that they do not become valid again even when the
  responsibility goes back (review M8 1, finding 9); you issue new ones.
- What the token writes is **the agent's** (`author`/`reporter` of type `agent`,
  messages of kind `agent`), with the token's name in `via_token`, also in the system
  entries of the timeline. Its messages mention nobody and start no run.

### Ticket pick-up

Only with an agent token:

| Tool | What it does |
|---|---|
| `list_my_tickets` | the tickets assigned to the agent that are neither done nor cancelled, most recently changed first, each with key, status and `version` (at most 50) |
| `claim_ticket` | take over an unassigned ticket (or one already its own): it is assigned to the agent and moves from an open status to the first status of the space's category "In progress"; with the `version` read (without: the current one). A ticket of another person or another agent, one in review, done or cancelled is refused |

- Of two agents taking over the same ticket at once, one gets it; the other gets a tool
  error ("Changed meanwhile (ticket.version_conflict)" or "Assigned to someone else").
  The ticket's row is locked meanwhile (`tickets/claiming.py`).
- The agent can take over only in spaces where it (and its person) may edit tickets
  (`ticket.edit`; a member at least as `editor`).
- After that as with internal agents: commenting, setting the status at most up to the
  category "In review" (`set_ticket_status`; "Done" and "Cancelled" are set by a
  human), page proposals.
- Open tickets assigned to an external agent carry `awaiting_pickup: true` in the API
  ("awaiting pick-up"). The assignment starts no run and writes no note into the
  ticket discussion.
- In the interface: Administration → Agents → "Create external agent" (name, short
  introduction, responsible person, status, level 1 or 2; no model). The agent's page
  shows only what counts for it: level up to 2, "Tools via MCP" (only "Allowed" or
  "Blocked") and "Tokens of the agent" (create with the clear text once and
  `$HERD_AGENT_TOKEN`, calls, revoke); no runs, skills or automations. Tickets awaiting
  pick-up carry "Awaiting pick-up" in the list, on the board and in the ticket; person
  and mention pickers mark an external agent with "external".

### Setting up in Claude Code and Codex

As for a personal token ([Connecting a client](#connecting-a-client)), only with the
agent token in the environment of the machine or pipeline the agent runs on:

```bash
claude mcp add --transport http herd https://herd.example.com/mcp \
  --header "Authorization: Bearer $HERD_AGENT_TOKEN"
```

For Codex `bearer_token_env_var = "HERD_AGENT_TOKEN"`. A sensible task for the agent:
"Call `list_my_tickets`, take the first ticket with `claim_ticket`, work on it, comment
on the result and set it to 'In review'."

## Connectors

A connector is stored access to an external service (plan M8, decision 9). The secret
is only inserted on the server side at the call; it never appears in an answer, in the
prompt, in tool arguments, in the run log, in the audit or in the log.

- **Shared** (`/api/ai/connectors`, right `ai.manage`): belongs to the organisation,
  e.g. a bot token for GitHub. Whoever does not have `ai.manage` gets 404
  `ai.not_found`.
- **Personal** (`/api/ai/my-connectors`, right `ai.use`, "My connections"): belongs to
  exactly one person and acts in her name. Only this person sees, changes and deletes
  it; for everyone else, admins included, it is 404 `connector.not_found` like an
  unknown ID. Without `ai.use` the list answers 404 `ai.not_found`.
- **Sign-in kinds** (`auth_kind`): `bearer` sends `Authorization: Bearer <secret>`;
  `header` sends the secret as the value of the header `header_name` (such as
  `PRIVATE-TOKEN` for GitLab). Headers the HTTP client or the MCP protocol set
  themselves (`Host`, `Content-Type`, `Accept`, `Mcp-Session-Id`,
  `Mcp-Protocol-Version`, `Proxy-*`, `Sec-*` and others) are not allowed. The value is
  visible ASCII without spaces (as with AI keys, `core/secrets.py`). `oauth` fetches the
  token itself when connecting (see "OAuth connectors").
- **Secret**: `{"value": "…"}` is stored as `enc:` under `HERD_SECRET_KEY`; a shared
  connector may name an environment variable instead (`{"env": "HERD_AI_…"}`, the same
  rules as for AI connections). Personal connectors are `enc:` only (422
  `connector.env_not_allowed`): a person cannot name the server's environment. Answers
  show only `has_secret` and `secret_kind` (`enc`/`env`); a `PATCH` with `secret`
  replaces it.
- **Writing** names the `version` read (409 `connector.version_conflict`); names are
  unique per owner, ignoring case (409 `connector.name_taken`).
- **Audit**: `connector.created`, `connector.updated`, `connector.deleted` with the ID,
  the scope, the sign-in kind, the names of changed fields and for the secret only its
  kind, never with values.
- **Key change**: `scripts/rotate_secrets.py` re-encrypts the `enc:` values of all
  connectors too (see [`AI.md`](AI.md#keys)).
- **Personal access to a server**: a personal connector can name an external MCP
  server when it is created (`mcp_server_id`) that works with each person's access; one
  per person and server (409 `connector.server_taken`), other servers 422
  `connector.server_invalid`. `GET /api/ai/my-mcp-servers` (`ai.use`) lists these
  servers with `url` (where one's own access goes) and `connected`. When the server is
  deleted, the personal connectors bound to it go with it; their OAuth tokens are
  revoked at the provider after the commit (review M8 1, finding 8), and the audit
  `mcp_server.deleted` names their number (`personal_connectors_disconnected`).
- **Where a secret goes**: every connector names `server_urls`, the addresses of the
  servers its secret goes to (a shared one: every server that names it; a personal one:
  its server). A secret goes only where it was stored for (review M8 1, finding 4): if
  a server gets a **new origin** (scheme, host or port; another path does not count,
  for the same origin is the same recipient that already has the secret), all personal
  connectors of this server are disconnected in the same transaction: deleted, OAuth
  tokens revoked at the previous provider after the commit. Under "My connections" the
  people see "Not connected" with the new address and connect anew deliberately. A
  shared connector is detached from the server (`connector_scope` `none`), unless the
  change says `keep_shared_connector: true` or names another shared connector with it.
  Audit `mcp_server.updated` with `moved` (`personal_connectors_disconnected`,
  `shared_connector_detached`).
- **In use**: a shared connector that a server names is not deleted (409
  `connector.in_use`).

## OAuth connectors

A connector of the kind `oauth` fetches its access token through OAuth 2
(authorization code with PKCE, OAuth 2.1, RFC 7636) from an authorization server and
renews it itself (plan M8, Task 8). Scope as with any connector: shared (the admin
connects it once, say with a bot account) or personal (each person connects her own,
it acts in her name).

### OAuth clients

The organisation's registration at the provider (a GitHub OAuth app, a GitLab
application) is called an **OAuth client**; administered under `/api/ai/oauth-clients`
with `ai.manage` (otherwise 404 `ai.not_found`): `GET`/`POST`, `GET`/`PATCH`/`DELETE
…/{id}` (`DELETE ?version=`).

- **Fields**: `name` (unique per organisation, 409 `oauth_client.name_taken`),
  `authorization_endpoint`, `token_endpoint`, optionally `revocation_endpoint` (RFC
  7009), `client_id`, `client_secret` (when writing: `{"value": …}` → `enc:`, `{"env":
  "HERD_AI_…"}` or `null` for a public client that works with PKCE alone),
  `token_auth` (`client_secret_post`, the default, or `client_secret_basic`: how the
  secret goes to the token endpoint), `scopes` (space-separated), optionally `resource`
  (RFC 8707: the address of the MCP server the tokens are for; MCP requires it in the
  authorization and token request). Answers show only `has_client_secret` and
  `client_secret_kind`.
- The addresses go through the same rules as an MCP server's (https, no credentials,
  query or fragment, no private or metadata address as a literal; 422
  `oauth_client.url_not_allowed`); private hosts only when `HERD_MCP_ALLOWED_HOSTS`
  names them (a GitLab in the company network is its own authorization server). The
  provider is called only through the guarded egress.
- Writing names the `version` (409 `oauth_client.version_conflict`). A client that a
  connector or a server names is not deleted (409 `oauth_client.in_use`;
  `details.accounts` counts the connectors and servers since the module review M10b).
- **New endpoints disconnect** (review M8 1, finding 4): if `authorization_endpoint`,
  `token_endpoint` or `revocation_endpoint` changes (any change of the address; tokens
  go to the token and revocation address), every connector through this client is
  disconnected before the new addresses apply: personal ones are revoked at the
  previous provider and deleted, shared ones lose their tokens (also revoked), unless
  `keep_shared_connectors: true`.
- Audit `oauth_client.created`, `.updated` (field names, for the secret only its kind,
  for new endpoints `moved` with the numbers of disconnected connectors), `.deleted`;
  never values.
- **Registering at the provider**: every OAuth app has a callback address of its own
  (callback URL), `<HERD_PUBLIC_URL>/api/ai/oauth/<id>/callback` (since M9b; `id` is the
  app's here, not the client ID at the provider). The answer names it as
  `callback_url`, the app's card shows it; it is entered at the provider exactly so
  (with GitHub and GitLab this also works after creating). **After the update to M9b**:
  for every existing OAuth app, enter the new address at the provider; existing
  connections keep running (renewal needs no callback), only connecting anew needs it.
- **Issuer** (`issuer`, optional) and `issuer_in_response`: the authorization server's
  issuer (RFC 8414); if the server sends `iss` in its answer (RFC 9207), it must be
  exactly this one. `issuer_in_response: true` (from the metadata,
  `authorization_response_iss_parameter_supported`) means the server always sends
  `iss`; an answer without it then counts as foreign. Without an issuer (422
  `oauth_client.issuer_required` with `issuer_in_response`) a sent `iss` is not
  compared; then the app's own callback address alone protects.
- **Discovering** (`POST /api/ai/oauth-clients/discover` with `{"url": "<MCP server>"}`):
  suggests the fields as the MCP authorization (as of 2025-11-25) provides: first the
  server is asked without a token; if its 401 answer names `resource_metadata` in
  `WWW-Authenticate` (RFC 9728), that address and its `scope` apply. Otherwise the
  well-known addresses (`/.well-known/oauth-protected-resource/<path>`, then at the
  root). The metadata's `resource` must be the server's address (otherwise
  `resource_mismatch`); the metadata of the first authorization server are read (RFC
  8414, OpenID Discovery, with the path variants). `pkce` says whether the server
  announces S256 (S256 is always sent), `registration` whether it offers dynamic
  registration (it is not used: the client is registered by hand). Nothing is stored;
  every request through the guarded egress, answers at most 64 KiB. `status`: `ok`,
  `blocked`, `timeout`, `unreachable`, `no_metadata`, `resource_mismatch`,
  `no_authorization_server`, `invalid_metadata`.

### Creating, connecting, disconnecting a connector

- **Creating**: `{"name", "auth_kind": "oauth", "oauth_client_id"}` without `secret`
  (an unknown client: 422 `connector.oauth_client_invalid`). Until it is connected,
  `has_secret` is `false`. An OAuth connector stays one, and no other becomes one (422
  `connector.oauth_fixed`); it cannot be given a secret.
- **Connecting**: `POST /api/ai/connectors/{id}/authorize` or
  `/api/ai/my-connectors/{id}/authorize` (whoever may manage the connector) answers
  `{"authorization_url"}`; the interface sends the browser there. The address carries
  `response_type=code`, `client_id`, `redirect_uri`, `state`, the S256
  `code_challenge`, `scope` and `resource`, never the client secret.
- **Return**: the provider sends the browser to `GET /api/ai/oauth/<id>/callback`, the
  callback address of its app. A flow is only finished at the address it began with
  (otherwise `invalid`, the flow is used up, nothing is redeemed), and `iss` must match
  (otherwise `issuer_mismatch`, likewise). The code is redeemed (with the verifier, the
  same callback address and `resource`), the tokens stored as `enc:`, the connector's
  version raised, audit `connector.connected` (scope, whether a refresh token came).
  Then the browser goes to the page `/ai/oauth/done?status=…` (with `connector` and
  `scope`, when known); `status` is `connected`, `denied` (declined at the provider),
  `failed` (an error of the provider or while redeeming), `invalid` (an unknown, used,
  expired or foreign `state`, a wrong callback address, the connector gone, the rights
  gone) or `issuer_mismatch` (`iss` not the app's issuer, or missing although the
  server promised it). What the provider says is never in this address.
- **Disconnecting**: `POST …/{id}/disconnect` with `{"version"}` deletes the tokens
  (audit `connector.disconnected`) and revokes them at the provider after the commit
  (RFC 7009, first the refresh token, then the access token), provided the client has a
  `revocation_endpoint`; without one (GitHub OAuth apps have none) revoking stays with
  the account settings at the provider. Deleting a connected connector revokes as well.

### `state`, PKCE and callback address

- `state` (256 bits) and verifier arise at the start and are kept in Postgres
  (`oauth_flow`), not in the process: of the `state` only the SHA-256, the verifier as
  `enc:`; along with them the sign-in session, the callback address and an expiry (10
  minutes). The return only counts in **the same sign-in session**; the row is deleted
  in the statement that finds it, so it is redeemed exactly **once**. A return from
  another session does not use it up. Sessions that signed out take their open flows
  with them.
- The **callback address** is `HERD_PUBLIC_URL` plus `/api/ai/oauth/<id>/callback` (one
  of its own per app, protection against mix-up attacks: one server's answer cannot
  finish a flow that began with another), never from the request's headers (`Host`,
  `X-Forwarded-Host`). The shared address of earlier versions,
  `/api/ai/oauth/callback`, now only finishes flows that began with it (so at most 10
  minutes after the update). Without `HERD_PUBLIC_URL` or with `http` other than for
  `localhost`/`127.0.0.1` there is no OAuth (422 `connector.oauth_unconfigured`).
- The session cookie is `SameSite=Lax`; the return is a navigation, so it comes along.
  Without a valid session it ends with `invalid`.
- **Purpose (M10):** connectors and OAuth apps have a purpose, `mcp` (everything here)
  or `calendar` (a person's access to her external calendar, the calendar's Google
  app). These pages show and change only `mcp`; a calendar access or a calendar app is
  in no list here and answers like an unknown ID, and a calendar access never goes to
  an MCP server (nor the other way round). The callback address stays the app's; after
  the return the connector's purpose decides which right is checked once more
  (`ai.use` or `calendar.sync`) and where the browser goes (`/ai/oauth/done` or
  `/calendar/accounts`); without a session or without a matching flow, the purpose of
  the app whose callback address was hit decides. The database holds this too: a
  calendar access is personal and at no server, it connects only through an app of its
  purpose, and an MCP server names only accesses and apps of the purpose `mcp`
  (composite foreign keys over `purpose`).
- **Two deliberate exceptions to "like an unknown ID":**
  - **Callback address:** `GET /api/ai/oauth/<ID of a calendar app>/callback` with an
    unknown or missing `state` sends anyone, even without a session, to
    `/calendar/accounts?status=invalid`, whereas an unknown ID goes to
    `/ai/oauth/done?status=invalid`. All it gives away is that an ID that cannot be
    guessed is a calendar app; every authorization request of the app shows this ID to
    its user anyway. A callback address of its own per purpose would, on the other
    hand, undo the protection against mixing up providers (M9b, J13).
  - **Names:** names are unique across both purposes (per person or organisation), as
    in M8 (the unique index spans both; splitting it would be a contract). An MCP app
    with the calendar app's name therefore answers 409 `oauth_client.name_taken`,
    although no list here shows the other. Today `ai.manage` and `calendar.manage` lie
    in the same roles, so nobody learns anything new. Because installing from the
    catalogue takes the entry's name, a calendar app named "GitHub" blocks installing
    GitHub with this 409: then rename the calendar app. Calendar accesses carry a
    generated name (`calendar:<id>`) that never clashes with a typed one.
- **Purposes `drive` and `mail` (M11):** accesses to Google Drive and to mailboxes
  belong to a person (with `drive.connect` or `mail.connect`, which apply only while the
  switch under `PUT /api/admin/integration-settings` is on, default off) or to a team or
  open space (kind `space`, created and connected with `drive.moderate` or
  `mail.moderate` in the space, never in a personal one). Their apps are managed with
  `drive.manage` or `mail.manage` (otherwise 403). A mailbox access can carry a password
  instead of OAuth (kind `password`, `enc:` only, never as a header;
  `credentials.password_for` is the only place that decrypts it); the routes here do not
  accept this kind (422). The same holds for these pages as for calendar accesses: no
  list shows them, every ID answers like an unknown one, and a space's access is also in
  no query of shared accesses of this code (`scope = 'shared'`; processes of 1.0.0 ask
  differently, see [Rolling update](#rolling-update)). The ID of an access of a space
  the person may not read answers like an unknown one before any right is checked.
  Disconnecting needs only `drive.moderate` or `mail.moderate` in the space, also while
  the switch is off. The origin of a password access is exactly
  `imaps|imap|smtps|smtp://host:port` (without a user part, path, query or fragment,
  otherwise 422 `connector.origin_invalid`). On the return from the provider the right
  in the space is checked once more; if it is missing by then, the return ends with
  `invalid` on `/drive/connected` or `/mail/connected`, without any code being
  redeemed. If a Drive or mailbox app gets new endpoints, personal and space accesses
  through it are revoked and deleted. The database holds this too
  (`ck_connector_space_purpose`, `ck_connector_password_purpose`).

### Renewal

- If the access token expires in less than 60 seconds, it is renewed before the call;
  if the server answers with 401, it is renewed once and the call repeated (for the
  call in a run as for reading the tools). A second 401 is the server's answer
  (`unauthorized`).
- The renewal runs in a **transaction of its own** that locks the connector's row
  (`FOR UPDATE`, waiting time 30 s) before it asks the provider, and commits the new
  tokens before it releases the lock. A second worker that wants to renew at the same
  time waits and then takes the new token without asking itself. This is necessary
  because providers invalidate refresh tokens after a single use (GitHub, GitLab); a
  second attempt with the old one would fail.
- If the provider refuses the refresh token (`invalid_grant`), the tokens are deleted;
  the connector is no longer connected, a call ends with `mcp_tool.not_connected` until
  someone connects anew. If the provider cannot be reached or answers wrongly in
  another way, the tokens stay (error `mcp_tool.credential_unavailable`; the next call
  tries again). If the provider sends no new refresh token, the old one stays valid.
- A connector without tokens: call `mcp_tool.not_connected`, reading the tool list
  `secret_unavailable`.

### What is never written anywhere

Code, `state`, verifier, access and refresh tokens and the client secret are in no log
line, no audit entry, no outbox event, no error message, no address the app writes and
no trace (the return route creates no span, because a span records the address with its
query; test `test_oauth_secrecy.py`). The provider's error answers are discarded; what
went wrong is a fixed state (`invalid_grant`, `rejected`, `blocked`, `timeout`,
`unreachable`, `redirect`, `server_error`, `invalid_response`). Log line
`oauth.token_request` with connector, kind (`authorization_code`, `refresh_token`,
`revocation`), state and duration. Note for operations: the code is in the query of the
return and so in the access log of a proxy in front; it can be redeemed only once and
only with the verifier (and the client secret).

### Key change

`scripts/rotate_secrets.py` also re-encrypts access and refresh tokens, client secrets
and the verifiers of open flows.

### Personal servers with OAuth

A server with `connector_scope` `personal` can name `oauth_client_id` (only then; 422
`mcp_server.oauth_client_invalid`): the client with which people connect their own
connector. `GET /api/ai/my-mcp-servers` names it per server (`oauth_client_id`); with
it the interface creates a personal connector `{"auth_kind": "oauth",
"oauth_client_id", "mcp_server_id"}` and starts `authorize`.

### Tests

Against an authorization server of its own in the test process
(`backend/tests/support/oauth_stub.py`, https for `oauth.test`: code with PKCE,
renewal with rotation, revocation, metadata per RFC 8414 and RFC 9728, scriptable; as a
process `python -m tests.support.oauth_stub --port 8099`), never against the network.

## External MCP servers

External MCP servers are a tool source for the system's own agents (plan M8, decision
7). Administered under `/api/ai/mcp-servers` with `ai.manage`; without the right 404
`ai.not_found`.

- **Only Streamable HTTP over https**, never stdio. The address is checked when it is
  stored (no `http`, no credentials, no query, no fragment, no private, loopback,
  link-local or metadata address as a literal; 422 `mcp_server.url_not_allowed`) and
  again at every connection: the name is resolved when the connection is set up, every
  answer checked and only the checked address dialled (a DNS change has no effect), as
  with AI connections ([`AI.md`](AI.md#outgoing-calls-ssrf-guard)); with
  `HERD_AI_EGRESS_PROXY` the call goes through the proxy. An MCP server reaches private
  addresses only when operations allows them (see "Self-hosted servers in your own
  network"). The client follows redirects only within the same origin (scheme, host,
  port); any other ends with the state `redirect`.
- **Fields**: name (unique per organisation), `url`, `data_location`
  (`local`/`eu`/`external`, as with a connection; the AI policy uses it to decide
  whether a run may call the tool), `connector_scope` (`none`, `shared` with the
  `connector_id` of a shared connector, `personal`: the access of the person on whose
  behalf the call is made, optionally with `oauth_client_id`), `enabled`, `version`
  (409 `mcp_server.version_conflict`).
- **Tool list**: read when the server is created and with `POST …/{id}/refresh`, with no
  transaction open, with a time limit (20 s) and a size limit (2 MiB); at most 500
  tools (with more, the first 500 by name, whatever order the server names them in),
  names only from `A-Z a-z 0-9 _ - .` (1–128 characters), descriptions stored up to
  10,000 characters, input schemas up to 64 KiB (a larger one is not stored; the
  fingerprint still covers it whole). The result is a state with numbers
  (`{"status", "new", "changed", "missing"}`), never the server's answer. It is read
  with the shared connector or, for `personal`, with the admin person's own connector,
  if there is one. `POST …/{id}/test` connects and counts the tools without storing
  anything.
- **Approval per tool** (`GET …/{id}/tools`, `POST …/tools/{tool_id}/approve`,
  `…/block`, `PATCH …/tools/{tool_id}`, each with `version`, 409
  `mcp_tool.version_conflict`): new tools come as `pending`. A fingerprint is stored
  (SHA-256 over name, full description and input schema); an approval remembers exactly
  this one (`approved_fingerprint`). If a refresh reads another, an approved tool
  becomes `changed` and is blocked until it is approved again (if the server returns to
  the approved state, it is `approved` again). As long as an approval stands, it also
  remembers the approved description and the schema (`approved_description`,
  `approved_input_schema`): for a changed tool the administration shows what changed
  (description, input schema), and the approved version beside the new one (review M8
  1, finding 14; never in logs). For approvals from before the update, migration
  `a6ce005832fd` takes over the version only where the fingerprint is still the
  approved one; otherwise the administration shows only the fingerprints. Tools the
  server no longer names are `missing` and cannot be approved (409
  `mcp_tool.missing`). An organisation holds at most 200 approved tools across all
  servers (approved or `changed` since; 409 `mcp_tool.approved_limit`, counted in SQL,
  one approval after the other): an agent's tool list shows every one of them and has
  this limit instead of pages (review M8 1, finding 14). A blocked tool frees its
  place. A new address of the server withdraws all approvals; a new origin also
  disconnects its connectors (see "Connectors", "Where a secret goes").
- **Input schema and model** (review M8 1, finding 2): every word of a schema is a word
  of the server. A model therefore gets only the **structure** (types, field names,
  required fields, items, nesting, number and length bounds, common formats); what the
  server says about the arguments (description, title, allowed values, default,
  examples, patterns) goes, cut to 300 characters per field and 2,000 characters in
  all and framed as `<untrusted source="mcp_tool_arguments" server=…>`, into the tool's
  description. A tool whose schema cannot be offered this way has `schema_problem`:
  `schema_too_large` (over 64 KiB, or the structure over 8,000 characters) or
  `schema_unsupported` (deeper than 8 levels) or `schema_property_names` (a field name,
  also deep in the schema, that does not begin with a letter or `_`, holds characters
  other than `A-Z a-z 0-9 _` or is longer than 32 characters; review M8 2, finding G4).
  It cannot be approved (409 `mcp_tool.schema_problem`), is offered to no agent, and
  the administration shows the reason. **What remains:** field names are the only word
  of the server that goes to the model unframed (it is the argument's name). The rule
  keeps them short and plain, but a name like `ignore_rules` stays a word of the
  server. The control for it is the approval: whoever approves a tool sees its schema
  with all field names.
- **Classification** `read`/`write`: `read` is suggested only when the server marks the
  tool as read-only (`readOnlyHint`) **and** the catalogue template suggests `read`,
  otherwise `write`. The mark alone is a non-binding statement of the server (MCP calls
  it that; a hostile server marks a destructive tool as reading) and suggests nothing;
  the interface shows it as such (review M8 1, finding 7). Setting a tool not so marked
  to `read` requires `confirm_loosen: true` (422 `mcp_tool.loosen_unconfirmed`); the
  audit notes `loosened`. A template's suggestion (`suggested_classification`) `write`
  always tightens, `read` never loosens by itself (see "Catalogue").
- **Call** (`backend/app/modules/mcp_servers/calls.py`): only an approved tool that is
  still listed, with the approved fingerprint, of a server that is switched on. In the
  same conversation with the server the tool list is read first; if the server names
  the tool differently than approved, the call does not happen and the tool becomes
  `changed` (or `missing`). The access is inserted on the server side; if, with
  `personal`, the person's connector is missing, that is an error
  `mcp_tool.not_connected`. Time limit 60 s, answers at most 512 KiB (`too_large`). The
  result is not trustworthy and is framed by the caller.
- **In an agent's run** (plan M8, decision 8; details in
  [`AI-AGENTS.md`](AI-AGENTS.md#external-tools-since-m8)): an agent gets an external
  tool only with an entry in its tool grants (`PUT /api/agents/{id}/tools`, name
  `ext_…`), and only while it is usable (approved, unchanged, listed, server switched
  on), and only while the descriptions of all its external tools together fit into
  100,000 characters per model call (those listed first go first; what does not fit
  stays out the same way at every step and every resumption and is in its tool list as
  `left_out`; review M8 2, finding G5). Reading tools are level 2; writing ones level 4
  and always with a release by the person asking (fingerprint over the tool, the
  arguments and the versions of server and tool: if one of them changes before
  execution, the release is outdated and nothing is sent). In runs of event rules this
  applies too, and there every call of a **reading** external tool also waits for the
  owner's release of exactly these arguments (the triggering person's text can
  determine them; review M8 1, finding 5). Before every call the AI policy of all spaces
  read so far (and of the place's space) decides on the server's `data_location` as on
  a connection's; if it does not admit it, nothing is called (`policy_blocked` as the
  result). The access is the shared connector or, with `personal`, the asking person's
  own. A result through the asking person's **own connector** marks the run like a
  draft that was read (`Reads.personal`, in the journal as `read.personal`, so that a
  resumed run knows it too): what it then wants to write anywhere other than alone with
  her (a channel, a ticket, a page, a proposal, a memory, any space) waits for her
  release of exactly this content (release card with `personal: true`; in the run of an
  automation or event rule: the owner's); once released it is no longer marked (review
  M8 2, finding G2). The card says that it can be read by others now or later, and
  shows the content in full (review M8 4, finding K5), also for the writing tool of a
  server she uses with her own connector: what it writes leaves the system (review M8
  5, finding L3); what cannot be shown in full (a diff over `HERD_DIFF_MAX_LINES`) is
  refused (`personal_release.too_large`) instead of standing for release (review M8 3,
  finding H5). Without a release it writes only into its own conversation alone with
  her (her direct message with the agent; marked). Every other place waits, also her
  personal space, a space where she is alone today, and the agent's memory: what stands
  there carries no mark (review M8 4, findings K1 and K2). In a channel, thread or a
  direct message with several people, its answer and its question stay held back: it
  ends with `policy_blocked` instead of its answer (`personal_connector`, also in the
  conversation's note: `system.stop_detail`). The mark thus begins with the first
  personal content in the context and ends when none is in it any more. Every event of
  a marked run is shown by the run view only to her; everyone else sees it redacted,
  the whole run (review M8 3, finding H1). It follows the content: every message of a
  marked run is itself marked (`personal`), and a later run is marked as soon as a
  marked message comes into its history window, a hit of a marked run from
  `search_past_runs` or a marked message from `read_conversation` comes into its
  context; that is in its journal at once. Without marked content in the context a run
  begins without a mark (see [`AI-AGENTS.md`](AI-AGENTS.md)). Nothing takes the mark
  off by itself; with "Start afresh" in her direct message alone with the agent the
  person draws a line after which runs there get nothing from before: no history,
  nothing through `read_conversation` and no hit of `search_past_runs` from earlier
  runs; what she released for it to remember stays
  (`POST /api/conversations/{id}/fresh-start`; review M8 3, finding H2; review M8 4,
  finding K3). Results through a shared connector, errors and
  `external_outcome_unknown` do not mark. If the run carries the mark, every call of an
  external server that it does not use with the asking person's own connector (shared
  connector or none), also of a **reading** tool, waits for this person's release of
  exactly these arguments (in runs of automations and event rules: the owner's); for
  what it sends can carry what only she may read (review M8 1, finding 3). Through her
  own connector it goes on without a release; writing external tools always wait
  anyway. A run sends at most `HERD_MCP_MAX_CALLS_PER_RUN` calls (default 20); the
  next one is not sent (`external_tool_limit`), what was held back does not count. The
  result goes to the model framed as `<untrusted source="mcp" server=… tool=…>` and
  cut to 8,000 characters (in the journal in full) and never grants a right, a level or
  a release. It carries no space: apart from the asking person nobody sees it in the
  run view. Errors are results with fixed words (`external_tool_unavailable`,
  `external_tool_not_connected`, `external_tool_credential_unavailable`,
  `external_tool_failed: … (<state>)`, `external_tool_error` for an error the tool
  reports itself); the run goes on. Before sending, `external_outcome_unknown` is in
  the journal; if the worker is lost, the call is not repeated, and the model learns
  that the outcome is unknown. Calls are not audited; the journal (`run_event`) holds
  them with arguments and result, never with the access.
- **What never goes into the log or audit**: arguments, results, descriptions,
  accesses, the server's error texts. Log lines `mcp.list_tools` and `mcp.tool_call`
  name only IDs, state, duration and size; the MCP SDK's own log lines are switched off
  (they can quote answers). Audit: `mcp_server.created`, `.updated` (field names),
  `.deleted`, `.refreshed` (state and numbers), `mcp_tool.approved`, `.blocked`,
  `.classified`.
- **States** of a call or a read: `ok`, `blocked` (SSRF guard), `timeout`,
  `unreachable`, `unauthorized`, `forbidden`, `not_found`, `rate_limited`, `redirect`,
  `server_error`, `too_large`, `protocol_error`, `secret_unavailable` (the connector's
  secret cannot be resolved; nothing was sent).
- **Self-hosted servers in your own network** (such as a GitLab in the company
  network): `HERD_MCP_ALLOWED_HOSTS` names the private targets, comma-separated, as
  exact host names (without wildcards and port; case and a trailing dot do not count)
  or as private networks in CIDR form (a single address counts as one host; networks
  only within `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`,
  `127.0.0.0/8`, `fc00::/7`, `::1`). Empty (the default), what is said above applies:
  only public addresses. The setting exists only in the environment, never through the
  API; an invalid entry prevents the start. A listed name may resolve to private
  addresses; every answer is still checked at every connection setup, link-local and
  metadata addresses always stay blocked (a listed name that suddenly points to
  `169.254.169.254` is refused). A name not listed that resolves to a private address
  stays blocked. A listed network allows every address in it, whatever the name (every
  name that resolves there may be dialled; with https and certificate checks it then
  stays at a TLS handshake with an internal port); that is why an exact host name is
  the narrower choice. It stays https. A listed host is dialled directly, not through
  `HERD_AI_EGRESS_PROXY` (the proxy is meant for the outside). Each request decides this
  by its own host, also when discovering an authorization server: a listed internal
  server with a public authorization server is asked directly, the authorization server
  through the proxy; with `networkPolicy.enabled` in the chart, `networkPolicy.aiEgress`
  must also open the way to it. The setting is read by the API (tool lists, test) and
  by the worker (calls in runs); Compose `HERD_MCP_ALLOWED_HOSTS`, chart
  `mcp.allowedHosts` (list).
- **No trace context to the outside**: the SDK puts the running trace context
  (`traceparent`, `tracestate`) into `_meta` of every request; the client takes it out
  before sending, no trace ID of the app reaches an external server.
- **Tests** run against a real MCP server from the SDK
  (`backend/tests/support/mcp_stub.py`, https for `mcp.test` on 127.0.0.1, scriptable:
  tool list, results, delay, redirect, error status, required header), never against
  the network. The SDK (`mcp`) is imported only under `backend/app/mcp/`
  (`tests/test_mcp_imports.py`).

## Catalogue

The catalogue holds templates for well-known MCP servers (plan M8, decision 10). From a
template the administration creates a server together with what it needs; it only
enters the access and its scope. Each tool is still approved on its own: a template
only suggests.

### Shipped: GitHub and GitLab

| Template | Address | Sign-in | checked on 2026-11-15 |
|---|---|---|---|
| `github` | `https://api.githubcopilot.com/mcp/` | OAuth (your own GitHub App or OAuth app; `https://github.com/login/oauth/authorize`, `…/access_token`, scopes `repo read:org`, PKCE S256) or a personal access token as Bearer | address, sign-in kinds, endpoints, PKCE from GitHub's documentation; the server could not be reached from where this was built |
| `gitlab` | `{base_url}/api/v4/mcp`, `base_url` default `https://gitlab.com` | OAuth (`{base_url}/oauth/authorize`, `/token`, `/revoke`, scope `mcp`, PKCE) or a fine-grained personal access token as Bearer | address, scope, endpoints, PKCE and revocation live at gitlab.com (401 with `resource_metadata`, RFC 9728/8414) and from the documentation |

- **GitHub** offers no dynamic client registration: for OAuth the organisation creates
  its own GitHub App (recommended: tokens expire and are renewed) or OAuth app, with
  the callback URL of the OAuth app here (`<HERD_PUBLIC_URL>/api/ai/oauth/<id>/callback`,
  on its card). GitHub has no revocation endpoint per RFC 7009; accesses are revoked at
  GitHub in the account settings. GitHub Enterprise Server has no remote MCP server.
  What could not be checked is whether GitHub's authorization server accepts or ignores
  the parameter `resource` (RFC 8707, required by MCP clients), and which scopes an
  OAuth app needs at least.
- **GitLab** (GitLab.com, Self-Managed, Dedicated; generally available since 19.5): for
  OAuth create an application with scope `mcp` and untick "Confidential" (then without a
  client secret, PKCE only). The server refuses classic, project and group tokens
  (403). For an instance of your own, `base_url` is given when creating (such as
  `https://gitlab.example.com`, also with a path); if it lies in the company network,
  operations must allow the host in `HERD_MCP_ALLOWED_HOSTS`. Not checked: in which
  header the server expects a personal access token (Bearer is offered) and whether an
  instance under a path serves the same paths below it.
- The suggested classifications come from the tool lists of the documentation (names
  and descriptions), not from the servers' annotations; the suggestion `write` applies
  to everything that writes, merges, starts or creates sessions. The comments at the top
  of the files name the sources and what is unchecked.

### Creating from a template

`ai.manage`, without the right 404 `ai.not_found`:

- `GET /api/ai/mcp-catalog` (paginated by ID) and `GET /api/ai/mcp-catalog/{id}`: the
  templates as they are loaded (name, description and notes in German and English,
  address or address pattern, `base_url` with its default, `data_location`, allowed
  `connector_scopes`, sign-in kinds with OAuth endpoints and scopes, the suggested
  classification per tool, documentation). A template never contains a client ID or a
  secret. Unknown: 404 `mcp_catalog.not_found`.
- `GET /api/ai/mcp-catalog/problems` (paginated): files that were not loaded, with
  source (`shipped`/`operator`), file name and reason.
- `POST /api/ai/mcp-catalog/{id}/install` (201) with `connector_scope` and, except for
  `none`, `auth_kind`; optionally `name` (default: the template's name), `base_url`
  (only for templates with an address pattern), `data_location`, `enabled`:
  - `none`: only the server.
  - `shared` with `bearer`/`header`: in addition a shared connector with `secret`
    (`{"value": …}` encrypted or `{"env": "HERD_AI_…"}`).
  - `shared` with `oauth`: in addition an OAuth client from the template's endpoints
    with `client_id` (and `client_secret` if confidential; `resource` is the server's
    address) and a shared OAuth connector, which is connected afterwards
    (`POST /api/ai/connectors/{id}/authorize`).
  - `personal` with `oauth`: in addition the OAuth client with which each person
    connects her own connector (`oauth_client_id` at the server); with
    `bearer`/`header` each person creates her connector herself.

  The answer names the server (with `catalog_id` and the result of reading the tools,
  `refresh`), `oauth_client_id` and `connector_id`. Everything happens in one
  transaction through the same services as by hand, with the same rules and the same
  audit (`oauth_client.created`, `connector.created`, `mcp_server.created` with
  `catalog_id`); if a step fails (name taken: 409 `…name_taken`), nothing is left
  behind. Errors: 422 `mcp_catalog.install_invalid` with `details.field`
  (`connector_scope` or `auth_kind` the template does not offer; `base_url` for a
  template without a pattern), 422 `mcp_catalog.base_url_not_allowed` with
  `details.reason` (an address the egress rules do not allow, such as `http` or a
  private address not allowed).
- **Suggestions**: if a refresh of a server from the catalogue reads a tool for the
  first time, `write` is suggested when the template says so, even if the server marks
  it as read-only, and `read` only when both say so. A suggestion `read` for a tool not
  so marked changes nothing; only the administration sets `read`, with
  `confirm_loosen`. `GET …/mcp-servers/{id}/tools` names `suggested_classification` (or
  `null`) per tool. All tools come as `pending`.

### Your own templates

A template is a YAML file (`*.yaml`, `*.yml`, at most 256 KiB, UTF-8). Shipped ones lie
under `backend/app/mcp/catalog/` (a new file there needs no code change); the
installation's own in `HERD_MCP_CATALOG_DIR` (Compose: the directory in the container,
mounted read-only; chart: `mcp.catalogConfigMap`, an existing ConfigMap whose keys are
the files, mounted under `/etc/herd/mcp-catalog`). Only the API reads them; a new or
changed file applies without a restart (checked by file list, size and modification
time).

```yaml
id: tracker                  # a-z, 0-9, "-", up to 40 characters, unique
name: Tracker
description: {de: "Unser Tracker.", en: "Our tracker."}
url: "{base_url}/mcp"        # https; only {base_url} is filled in
base_url:                    # only with a pattern
  default: https://tracker.example.com
  note: {de: "…", en: "…"}
data_location: external      # local | eu | external
connector_scopes: [personal, shared]   # none | personal | shared
auth:
  - kind: oauth              # oauth | bearer | header
    oauth:
      authorization_endpoint: "{base_url}/oauth/authorize"
      token_endpoint: "{base_url}/oauth/token"
      revocation_endpoint: "{base_url}/oauth/revoke"   # optional
      scopes: "mcp"
      resource: true         # send the server's address as the RFC 8707 resource
      token_auth: client_secret_post   # or client_secret_basic
    note: {de: "…", en: "…"}
  - kind: header
    header_name: X-Api-Key
tools:                       # suggestions, at most 500
  search: read
  create_ticket: write
docs: ["https://tracker.example.com/docs/mcp"]
```

- On loading, every file is checked (unknown fields, missing required fields,
  addresses without https, with credentials, query or fragment, placeholders other than
  `{base_url}`, a sign-in kind without a matching scope). A faulty file is skipped,
  never a start failure: it is listed under `GET /api/ai/mcp-catalog/problems` and in
  the log (`mcp.catalog_problem` with source, file name and the place and kind of the
  error, never the content). A template of your own cannot replace a shipped one (the
  same ID: skipped, "id … already taken"). Hidden files and other extensions are not
  read, at most 100 files per directory. The number of skipped files is shown by the
  metric `herd_mcp_catalog_problems` (alert `HerdMcpCatalogProblems`).
- In the chart: create the files as a ConfigMap and name it, such as
  `kubectl create configmap herd-catalog --from-file=tracker.yaml` and
  `--set mcp.catalogConfigMap=herd-catalog`. A changed ConfigMap reaches the pods with
  the kubelet's delay (without a setting up to a good minute) and then applies without
  a restart.
- Checking beforehand: `cd backend && uv run python -m scripts.check_mcp_catalog <verzeichnis>`
  names every template and every problem and ends with 1 if there is one. CI checks
  the shipped templates this way.
- The egress rules check the addresses only on creation (server and OAuth client as by
  hand); a template for an internal target needs its host in `HERD_MCP_ALLOWED_HOSTS`.

## Operation

### Reverse proxy and ingress

`/mcp` belongs to the API like `/api` (public port 8080) and needs no service, process
or storage of its own: every API node answers every request, nothing stays in the
process (no sessions, no streams). For the way there:

- **Path:** `/mcp` unchanged to the API. With the default path `/` (`Prefix`) the
  chart's ingress sends everything to the API, `/mcp` included; whoever names only
  single paths in `ingress.hosts` adds `/mcp` (`Exact` or `Prefix`). Behind a proxy of
  your own, the same as for `/api`.
- **Headers:** pass `Authorization` through unchanged; add no `Origin` header (`/mcp`
  refuses a request with `Origin`, 403 `mcp.origin_refused`). The proxy must not log
  `Authorization`.
- **Buffering and time limits:** every request is a `POST` with exactly one JSON
  answer (at most 1 MiB), no upgrade, no server stream (`GET` answers 405). So
  buffering need not be switched off and does no harm; the controllers' usual time
  limits (ingress-nginx: 60 s) are more than enough (measured: under 1 s, also under
  load, see the [fact sheet](STECKBRIEF.md#mcp-m8) (German)). A proxy's size limit for
  requests must allow at least `HERD_MAX_BODY_BYTES` (1 MiB).
- **TLS:** clients connect over https; the token is a bearer token and must not go over
  unencrypted HTTP.
- **Outgoing** (the system's own agents as a client): API pods read tool lists and
  renew OAuth tokens, workers call tools in runs, both through the SSRF guard or
  `HERD_AI_EGRESS_PROXY`. With `networkPolicy.enabled` in the chart,
  `networkPolicy.aiEgress` must allow the MCP servers and authorization servers (or the
  proxy); private hosts in addition in `HERD_MCP_ALLOWED_HOSTS`.
- **OAuth:** `HERD_PUBLIC_URL` (chart `publicUrl`, otherwise from the first ingress
  host) must be the address under which browsers open the app; the callback address of
  every OAuth app, `<HERD_PUBLIC_URL>/api/ai/oauth/<id>/callback`, must be entered at
  the provider exactly so (enter it anew after the update to M9b). Its query contains
  the code: it is in the proxy's access log, but can be redeemed only once and only
  with the verifier.

### Settings

| Variable | Default | read by | Meaning |
|---|---|---|---|
| `HERD_MCP_RATE_PER_MINUTE` | `120` | API | calls per access token and minute at `/mcp`, 1 to 10,000, counted across all API nodes in PostgreSQL; beyond that 429 (chart `mcp.ratePerMinute`) |
| `HERD_MCP_ALLOWED_HOSTS` | empty | API, worker | private hosts of external MCP servers and authorization servers: host names or private networks (CIDR), comma-separated; only in the environment, an invalid entry prevents the start (chart `mcp.allowedHosts`; see [External MCP servers](#external-mcp-servers)) |
| `HERD_MCP_CATALOG_DIR` | empty | API | directory with your own catalogue templates (chart `mcp.catalogConfigMap`, mounted under `/etc/herd/mcp-catalog`; see [Catalogue](#your-own-templates)) |
| `HERD_MCP_MAX_CALLS_PER_RUN` | `20` | worker | calls of external tools sent per agent run, 1 to 500 (chart `mcp.maxCallsPerRun`) |
| `HERD_PUBLIC_URL` | empty | API | the app's address for the OAuth callback; without it no OAuth (422 `connector.oauth_unconfigured`) |
| `HERD_SECRET_KEY` (`_PREVIOUS`) | – | API, worker | key for connector secrets, OAuth tokens and client secrets (`enc:`; [`AI.md`](AI.md#keys)) |
| `HERD_AI_EGRESS_PROXY` | – | API, worker | proxy for outgoing calls to the outside; listed private hosts go directly |
| `HERD_MAX_BODY_BYTES` | 1 MiB | API | largest request, also to `/mcp` (413) |

Whether people may hold tokens at all, and which data location applies to `/mcp`, is
not a variable but the organisation's setting in the AI administration
(`PUT /api/ai/mcp`, default off). Compose: all variables in both Compose files
(`deploy/compose/README.md`); chart: values under `mcp.*` with schema and check rules
(`deploy/helm/scripts/check-chart-rules.sh`).

### Limits

| Limit | Value |
|---|---|
| Calls per token | `HERD_MCP_RATE_PER_MINUTE` per minute (default 120), every HTTP request counts |
| Request to `/mcp` | `HERD_MAX_BODY_BYTES` (1 MiB) |
| Answer from `/mcp` | 1 MiB (500 `mcp.response_too_large`); text of a tool result 100,000 characters |
| Validity of a token | 1 to 365 days, required |
| Spaces of a token | 1 to 50 or "all mine" |
| `list_my_tickets` | 50 tickets |
| approved external tools | 200 per organisation (`MAX_APPROVED_TOOLS`) |
| external server: tool list | 20 s, 2 MiB, 500 tools, description stored up to 10,000 characters, input schema up to 64 KiB (to the model: structure up to 8,000 characters, the server's words framed up to 2,000) |
| external server: call | 60 s (and the run's time limit), answer 512 KiB, result in the prompt 8,000 characters, description in the prompt 1,000 characters |
| external tools per model call | name, description and argument schema of all of an agent's external tools together 100,000 characters (`MAX_DEFINITION_CHARS`); what does not fit stays out (`left_out`) |
| external calls per run | `HERD_MCP_MAX_CALLS_PER_RUN` (default 20); external calls cost no model tokens and count towards no daily budget |
| OAuth | flow (`state`) 10 minutes; renewal 60 s before expiry or after a 401, lock on the row at most 30 s; the provider's answers 64 KiB |
| Catalogue | 100 files per directory, 256 KiB per file |

### Metrics and alerts

On the internal port (`/metrics`, 9090). Labels are only enumeration values and names
of built-in tools: never tokens, token names, people, server addresses, tool names of
external servers, arguments or content.

| Metric | Type | who | Meaning |
|---|---|---|---|
| `herd_mcp_calls_total{tool,outcome}` | counter | API | tool calls over `/mcp` per built-in tool and outcome (`ok`, `refused`, `invalid`, `failed`); the same calls per token in `mcp_call` |
| `herd_http_requests_total{route="/mcp",status}` | counter | API | all requests to `/mcp`: 200, 401 (token invalid), 403 (`Origin`), 405, 413, 429 (rate limit) |
| `herd_external_tool_calls_total{outcome,effect}` | counter | worker | calls of external tools in runs, after their step's commit: `ok`, `error` (the tool reports an error), `refused` (not sent: policy, release refused or outdated, tool not usable, person not connected), `limited` (the run's limit), `failed` (sent and failed, or access not usable), `timeout`, `unknown` (sent, result not recorded, also when the run's time limit cut the call off); `effect` `read` or `write` |
| `herd_external_tool_definitions_left_out_total` | counter | worker | external tools that the limit on all tool descriptions of a model call (100,000 characters) leaves out of a run, at every start and every resumption; without names |
| `herd_oauth_refreshes_total{status}` | counter | API, worker | renewals of OAuth tokens per answer of the provider: `ok`, `invalid_grant` (connector disconnected), `rejected`, `blocked`, `timeout`, `unreachable`, `redirect`, `server_error`, `invalid_response` |
| `herd_mcp_catalog_problems` | gauge | API | catalogue files skipped at the last read (checked anew at every scrape) |

Alerts in the chart's PrometheusRule (`metrics.prometheusRule.enabled`), each as a
warning, with promtool tests (`deploy/helm/to-herd-cats-ai/tests/rules-test.yaml`):

- `HerdExternalToolsFailing`: more than half of the external calls sent in the last 15
  minutes (at least 3) failed or ran into the time limit, for 5 minutes. Remedy: test
  the server in the AI administration (state `unreachable`, `unauthorized`,
  `forbidden`, `server_error`, `timeout`, `blocked`), the worker's log lines
  `mcp.tool_call`, network allowances and `HERD_MCP_ALLOWED_HOSTS`; read
  `HerdOAuthRefreshFailing` alongside.
- `HerdOAuthRefreshFailing`: at least 3 renewals in 30 minutes failed for a reason other
  than `invalid_grant`, for 5 minutes. The provider cannot be reached or refuses the
  client; log lines `oauth.token_request` (grant `refresh_token`, state). The tokens
  stay and are tried again. `invalid_grant` alone does not alert: then a single
  connector is disconnected (mostly the person revoked the access at the provider) and
  is connected anew.
- `HerdMcpAuthFailures`: more than 50 answers 401 at `/mcp` in 5 minutes, for 10
  minutes. Someone is trying tokens, or a client keeps calling with a revoked or
  expired token. The proxy's access log names the clients (the app logs `http.request`
  with path and status, never the token); revoke tokens in the AI administration or
  block the client at the proxy.
- `HerdMcpCatalogProblems`: catalogue files have been skipped for 15 minutes
  (`GET /api/ai/mcp-catalog/problems`, log lines `mcp.catalog_problem`); check the files
  with `uv run python -m scripts.check_mcp_catalog <dir>` and correct the ConfigMap.

An alert of its own for the rate limit (429) is deliberately missing: it protects the
installation and only hits the token that asks too often; whoever wants to watch it
reads `herd_http_requests_total{route="/mcp",status="429"}`.

Log lines (only IDs, codes, duration and size): `mcp.tool_call` (API: a tool over
`/mcp`; worker: an external call with its state), `mcp.list_tools`,
`oauth.token_request`, `mcp.catalog_problem`, `http.request`.

### Rolling update

`/mcp` holds no connections open; a pod that is being stopped answers running requests
and takes no new ones (like `/api`). A client whose request breaks off meanwhile
repeats it; reading tools are harmless, a writing tool can then take effect twice (like
any broken-off `POST`). M8's migrations only expand; a pod of the previous release does
not serve `/mcp` until it is replaced.

A process of 1.0.0 sees accesses for Drive and mailboxes (M11, migration
`b5d9e3a7c1f4`) too: it asks for shared accesses with `owner_id IS NULL`, for personal
ones only by `owner_id`, and its schema knows neither the kind `space` nor `password`.
As long as any space has an access, `GET /api/ai/connectors` (the shared ones) answers
500 there; as long as a person has a mailbox access with a password, her list of
personal accesses does too. By ID, someone with `ai.manage` can there delete a space's
access or start its OAuth flow; they cannot assign one to an MCP server (foreign key
over the purpose), and no content gets out. Therefore: switch on `drive_enabled` and
`mail_enabled` only once all API processes run the new code, and before going back to
code of 1.0.0 switch both off and disconnect all space and password accesses, or
migrate back below `b5d9e3a7c1f4` (its downgrade deletes these rows).

## Security: what an external client sees

An external client (Claude Code, Codex, a script with a token) **sees**:

- through a personal token: what its person may read now, intersected with the token's
  scope and what the AI policy allows for the data location of `/mcp` (default
  `external`); through an agent token, in addition only the agent's spaces. Checked
  anew at every call: a space taken away, a revoked token, an inactive person, "No AI"
  or the switch off take effect at once;
- only published pages, tickets, spaces and the page tree, the version list (without
  content) only with a `write` token;
- calendars and events of the token's spaces the person belongs to; private events only
  as time and "busy" ([Calendars](#calendars-read-only));
- the built-in tools of its mode with their descriptions.

It **does not see**:

- **drafts**, not even its own; pages and spaces with an AI lock (`no_ai`); spaces whose
  policy excludes the data location. All of these answer like an unknown ID ("Nothing
  found (or not readable)."), also in search and lists;
- messages, channels, direct messages and threads (there is no reading tool for them),
  agents' runs but those the token itself began ([giving AI members
  work](#giving-ai-members-work), and of them only state and answer), their journal,
  memory and skills, releases, questions, audit, people
  and group administration, connectors, secrets and external MCP servers: `/mcp` offers
  only the tools above;
- events the person sees only as an invitee, mirrored calendars (`external`), busy
  times (`find_free_time`); it never writes calendars;
- tools that require a release in the system; without the switch for AI members also
  `assign_ticket`;
- internal details: errors come as fixed codes and words, never with a stack, SQL or
  the values of invalid arguments.

What it **writes** (only with a `write` token) carries the AI mark with the token's
name (`via_token`), goes through the same services and rights as for the person, writes
pages directly only in spaces with `agent_write_policy = direct` and never sets tickets
to "Done". Every call of a writing tool is in the audit.

For the **system's own agents as a client** the reverse holds: what an external server
delivers (results, descriptions) is not trustworthy, is framed (`<untrusted …>`) and
cut, never grants a right, a level or a release; a changed tool (another fingerprint)
is blocked until the administration approves it anew; the catalogue only suggests and
never approves; writing external tools run only with the asking person's release of
exactly these arguments; what was read through a person's personal access the run
writes nowhere others could read it. Accesses are never in the prompt, in arguments, in
the journal, in the log or in the audit.
