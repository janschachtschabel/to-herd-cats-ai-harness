# AI foundation: connections, assignment, usage, budgets, policy

**English** · [Deutsch](de/KI.md)

Operating and administering the AI connection. Status: M5 whole, with the [semantic
index](#the-semantic-index) and the [search by
meaning](#searching-by-words-and-by-meaning), M6 and M7 (budgets). Setting up OpenAI, Ollama or LM
Studio step by step: [Connecting a language model](#connecting-a-language-model).

Agents, runs, tools, releases, skills, memory and their operation (worker, metrics,
alerts) are in [`AI-AGENTS.md`](AI-AGENTS.md). Since M8: access tokens and the endpoint
`/mcp` for external AI clients, external MCP servers as a tool source, connectors (also
OAuth) and the catalogue in [`MCP.md`](MCP.md).

![AI settings: a connection to a model provider and its model, with the tabs Models, Usage and limits and External tools (MCP)](images/tour/en/36-ai-connections.webp)

## Connecting a language model

Everything here happens under **Administration → AI settings → Connections** ("Set up
connection"), with the right `ai.manage` (owners and administrators). A connection is a
provider that speaks the OpenAI protocol (chat completions with tools); agents need a
model that can call tools. Once a connection is set up:

1. **Fetch models** reads the provider's list; the first model is the connection's
   standard model.
2. **Test** asks the model to call a small tool, as agents need it, and says in words
   what came of it: that the connection works, also with tools for agents, or what is in
   the way (the key, credit, the model's name, a model without tools, the reasoning
   effort). A connection whose models are marked as knowing no tools is asked a short
   question only.
3. Under **Assignments** choose the connection and a model as **"Organisation
   standard"** (or only for some people or groups). Only then does anyone have AI.

Agents are created afterwards under **Administration → Agents**
([`AI-AGENTS.md`](AI-AGENTS.md)).

### OpenAI

| Field | Value |
|---|---|
| Kind | **OpenAI** |
| Address (base URL) | empty (`https://api.openai.com/v1`) |
| Key | "Enter key": your API key from platform.openai.com; stored encrypted (needs `HERD_SECRET_KEY`, [Keys](#keys)) |
| Models | empty gives `gpt-6-luna`, OpenAI's current small model; or one per line |
| Token parameter | Automatic (`max_completion_tokens`) |
| Reasoning effort | The provider's default |
| Data location | External |

Over chat completions, `gpt-6-luna`, `gpt-6-sol`, `gpt-5.6` and `gpt-5.5` call tools only
with the reasoning effort `none`, although their own default is another. With "The
provider's default" the app therefore sends `none` for them in every call with tools; you
need not set anything, for connections made earlier either. An effort you choose yourself
is always sent as chosen: with `low` to `high` these models refuse an agent's tools, and
both the test and the agent's notice say so. `gpt-6-astra`, `gpt-6.1-sol` and other models
whose tools OpenAI offers only over its Responses API cannot run agents here, whatever the
effort: choose one of the models above. Within the EU,
the kind **OpenAI-compatible** takes any provider with the same interface at its https
address, with the data location **EU** where it processes data in the EU only.

### A language model on your own machine

With **Ollama** or **LM Studio** the model runs on your own computer or server and no
content leaves the house: the data location is **Local**, so even spaces whose AI policy
allows only local models can use it. The kind **Local** may use `http` and private
addresses; no key is needed.

The address depends on where the app runs:

- **The app in Docker on the same machine** (every Compose file of this repository): the
  model server is `host.docker.internal`, which the Compose files map to the host
  (`extra_hosts: host.docker.internal:host-gateway`). The model server must listen on
  all addresses, not only on `127.0.0.1`, and a firewall on the host must let the Docker
  network through (`ufw allow from 172.16.0.0/12 to any port 11434`, say).
- **The app without Docker** (from a checkout): `127.0.0.1`.
- **The model on another machine in the network:** its private address, e.g.
  `http://192.168.1.20:11434/v1`.

The model server has no sign-in of its own (Ollama) or only an optional one (LM Studio):
whoever reaches its port can use it. Open it only to the network the app is in.

**Ollama** ([ollama.com](https://ollama.com)):

```bash
ollama pull qwen4:35b-a3b          # Qwen 4, 35 billion parameters (3 billion active), about 37 GB
OLLAMA_HOST=0.0.0.0 OLLAMA_CONTEXT_LENGTH=65536 ollama serve
```

On Linux with the system service, set both variables with `systemctl edit ollama`
(`Environment="OLLAMA_HOST=0.0.0.0"` and `Environment="OLLAMA_CONTEXT_LENGTH=65536"`),
then `systemctl restart ollama`; in the desktop app the context length is a slider in its
settings. Ollama gives a model only 4,000 tokens of context on a machine with less than
24 GiB of graphics memory, too little for an agent's instructions and tools; it
recommends at least 64,000 for agents. `ollama ps` shows the context a loaded model has.

| Field | Value |
|---|---|
| Kind | **Local** |
| Address (base URL) | `http://host.docker.internal:11434/v1` (without Docker `http://127.0.0.1:11434/v1`) |
| Key | No key |
| Models | empty, then **Fetch models** (`qwen4:35b-a3b`) |
| Token parameter | Automatic (`max_tokens`) |
| Reasoning effort | The provider's default |
| Data location | Local |

**LM Studio** ([lmstudio.ai](https://lmstudio.ai)): download the model in the app (say
Qwen 4 35B A3B), load it with a context length of at least 64,000 tokens, and start the
server under **Developer** with **"Serve on Local Network"** switched on, or on the
command line with `lms server start --bind 0.0.0.0`. Then as for Ollama, with port
`1234`: `http://host.docker.internal:1234/v1`. If you switch on its authentication,
enter its key under "Enter key".

![The dialog "Set up connection" filled in for Ollama on this computer: kind Local, address http://host.docker.internal:11434/v1, no key, model qwen4:35b-a3b, data location Local](images/tour/en/50-ai-connection-local.webp)

Qwen 4 35B is a mixture of experts: of its 35 billion parameters only 3 billion work on
each token, so it also runs, more slowly, on the processor and main memory alone. The
4-bit variant `qwen4:35b-a3b-q4_K_M` needs about half the memory of the default one and
fits into 24 GB of graphics memory. A smaller model answers faster on a modest machine
but uses tools less reliably.

## Connections (`/api/ai/connections`, right `ai.manage`)

A connection describes a provider that speaks the OpenAI protocol:

| Field | Meaning |
|---|---|
| `kind` | `openai`, `openai_compatible`, `b_api` (the model name is a route name, never streaming), `local` (may use http and private addresses); cannot be changed |
| `base_url` | e.g. `https://api.openai.com/v1`; without user data, query or fragment |
| `secret` | `{"value": "sk-…"}` (stored encrypted) or `{"env": "HERD_AI_…"}`; `null` removes it. Answers show only `{"set": true, "kind": "enc"}`. It goes only to the server it was given for: a new `base_url` with another scheme, host or port needs `secret` in the same change (422 `ai.connection_secret_required`), an `env:` name too; another path on the same server keeps it |
| `models` | models offered; the first is the connection's default model |
| `param_family` | `max_completion_tokens` (GPT-5/6) or `max_tokens` (older and open models) |
| `extra_body` | additional fields per call (e.g. `reasoning_effort`); no reserved or secret-like keys |
| `data_location` | `local`, `eu`, `external`; decides together with the space's AI policy |
| `purpose` | `chat`, `embedding`, `both` |
| `prices` | per model `{"input": "2.50", "output": "10"}` in currency per million tokens; without a price `cost` stays empty |
| `max_concurrency`, `requests_per_minute` | limits for runs across all workers ([`AI-AGENTS.md`](AI-AGENTS.md#how-a-run-works)) |

- **`b_api`: sign-in method unchecked** (question J4 to Jan, M9). As with all kinds, the
  key goes as `Authorization: Bearer <key>`. Whether the b-api accepts it that way or
  expects a header of its own has not been checked without access; until the answer,
  Bearer applies. The connection kind is optional; `openai_compatible` with the same
  address is the way out if the b-api speaks the OpenAI protocol with Bearer.
- `POST /api/ai/connections/{id}/test` checks with a small call and answers with a state
  and `tools` (whether the model called a tool): a chat with one tool to call and at most
  512 tokens; without a tool and with 16 tokens where `supports_tools` is off; or an
  embedding. States: `ok`, `unauthorized`,
  `payment_required`, `forbidden`, `not_found`, `rate_limited`, `provider_error`,
  `redirect`, `timeout`, `unreachable`, `blocked`, `invalid_response`,
  `secret_unavailable`, `no_model`, `tools_refused`, `effort_refused`,
  `context_too_long`, `request_refused`, `no_tool_call`. Only after `request_refused` does
  it ask once more, without the tool: if that works, it was the tool (`tools_refused`). No
  text from the provider. A slow local model may need more than
  `HERD_AI_CHECK_TIMEOUT_SECONDS`.
- `POST /api/ai/connections/{id}/models` reads the provider's model list (`version`
  required); the default model stays first.
- Deleting (`DELETE …?version=`) fails with 409 `ai.connection_in_use` while an
  assignment or an agent uses the connection.
- Switching off (`enabled: false`), a change of `models` or `purpose`, of the default
  assignment or of the group assignments sends `access.changed` to the people
  affected: their interface reloads `ai.use`.
- While the provider is called, the server holds no database connection.

## Keys

- `HERD_SECRET_KEY` (at least 32 characters, `openssl rand -hex 32`): the key for `enc:`
  values is derived from it with HKDF. Without it only `env:` references are possible
  (422 `secrets.key_missing`).
- `HERD_SECRET_KEY_PREVIOUS`: only during a key change. Procedure: the new value in
  `HERD_SECRET_KEY`, the old one in `HERD_SECRET_KEY_PREVIOUS`, roll out,
  `cd backend && uv run python -m scripts.rotate_secrets`, then remove
  `HERD_SECRET_KEY_PREVIOUS`. The script re-encrypts all `enc:` values (of the AI
  connections and the connectors, shared and personal, including OAuth tokens, OAuth
  client secrets and the verifiers of open OAuth flows, see
  [`MCP.md`](MCP.md#connectors), of the OIDC providers, of the TOTP secrets, see
  [`SIGN-IN.md`](SIGN-IN.md#second-factor-totp), and of the addresses of calendar
  subscriptions, see [`CALENDAR.md`](CALENDAR.md#subscriptions-icalendar-addresses)) in one
  transaction (all or nothing) and names only their number. The image does not contain
  `backend/scripts/`: start the change from a source checkout of the same release,
  with the same database and both keys in the environment.
- `env:` references may only name variables with the prefix `HERD_AI_`, so that no
  database password and not the server key go to a provider; the app's own settings
  with this prefix (`HERD_AI_EGRESS_PROXY`, `HERD_AI_CHECK_TIMEOUT_SECONDS`,
  `HERD_AI_APPROVAL_HOURS`, `HERD_AI_PERSONAL_AGENTS_MAX`, and any further one in
  future) are excluded.
- Where the keys come from: Compose from the optional file `deploy/compose/ai.env`,
  Helm from the Secret `ai.existingSecret` (to API and worker); details in
  [`AI-AGENTS.md`](AI-AGENTS.md#environment-variables).
- Keys never appear in answers, logs, audit entries or error messages; the providers'
  error bodies are read only to choose one of our own fixed words for the cause (such as
  `tools_refused`) and then discarded.
- `HERD_AI_CHECK_TIMEOUT_SECONDS` (default 20): time limit for the test and the model
  list.

## Outgoing calls (SSRF guard)

`backend/app/core/egress.py` resolves the name when the connection is set up, checks
every address and dials only checked addresses (TLS still on the name):

- only `https`; the kind `local` may also use `http` and private addresses (RFC 1918,
  loopback, ULA);
- never: link-local, metadata addresses (169.254.169.254, 100.100.100.200,
  168.63.129.16, fd00:ec2::254), multicast, `0.0.0.0/8`; embedded IPv4 addresses
  (IPv4-mapped, 6to4, NAT64) count like the embedded address;
- no redirects (state `redirect`), answers at most 2 MiB;
- proxy variables of the environment (`HTTPS_PROXY`) are not honoured. Whoever reaches
  providers only through a proxy sets `HERD_AI_EGRESS_PROXY`
  (`http://[user:pass@]host:port` or `https://…`, set and trusted by operations): calls
  to connections other than `local` then go through it with `CONNECT`. Names are then
  resolved by the proxy, not by the server: only the scheme and targets written as an
  address (address literals) are still checked here; what a name behind it reaches is
  the proxy's responsibility. TLS stays end to end on the provider's name. `local`
  connections never go through the proxy and are always checked here.

## Who uses which model (`/api/ai/assignments`, `ai.manage`)

Order: the person's assignment, else that of the first of their groups (by position),
else the organisation's default assignment. A person can be given `no_ai` explicitly.
Guests and deactivated people never have AI.

From this follows the right **`ai.use`**: it is never stored but derived at every check.
A switched-off connection, an embedding-only connection or a model the connection no
longer offers gives no `ai.use` (and there is no falling back to the next assignment).
`/api/auth/me` then names `ai.use` in `permissions` and the model name in `ai_model`;
people without `ai.manage` learn nothing more about connections. All AI endpoints
answer people without the required right with 404 `ai.not_found`.

## Usage (`/api/ai/usage`)

Every model call is stored as a `usage_record` (person, agent, run, space, connection,
model, tokens in/out/cached, duration, cost when a price is set; cached tokens count as
input).

- `GET /api/ai/usage?from=&to=&by=user|agent|space|connection&run_id=` (`ai.manage`):
  sums per UTC day, without `by` only per day, with `by` also per person, agent, space
  or connection (with names where known); paginated. Default: the last 30 days; at most
  365 days (422 `ai.usage_period_invalid`). `cost` is empty when no call had a price;
  `unpriced_calls` counts the calls without a price. Usage is booked to the model the
  call went to (the agent's model at the start of the run).
- `GET /api/ai/usage/me` (`ai.use`): one's own sums, without connection names.

A run books its usage to the person who triggered it, the agent and the space of its
place (channel, page or ticket thread; a direct message has no space), so that since M7
`by=space` also shows the runs.

A call under way when its run is cancelled, or when the run loses its rights, is booked
too, although its answer is no longer used.

Known under-counting (both rare, both only counting too little, never twice):

- If a worker dies during a provider call or loses its lease, that call is paid for but
  not booked; the next attempt books only its own calls.
- If a step cannot be stored (such as a database error while writing `run_event`), the
  run ends at once with `error`; the call's usage is booked afterwards in a transaction
  of its own. If that fails too, this one call is missing. Characters the database
  cannot store (NUL, lone surrogates) are removed by the server beforehand from the
  model's text and arguments, so that this does not happen.

## Budgets (`/api/ai/budgets`, `ai.manage`)

A budget limits usage per **UTC day** (like the board's daily view): for the whole
organisation, for a person or for an agent, at most one per scope. The limit is in
tokens (in + out; cached tokens are part of the input) or in euros or in both; at least
one must be set.

- `GET /api/ai/budgets` (paginated): all budgets with `scope` (`organisation`, `user`,
  `agent`), `subject_id` and `name` of the person or agent and the day's usage in
  `today` (`tokens`, `cost` of the calls with a price, `unpriced_calls`;
  `tokens_reached`: the token limit is reached, every call stops; `cost_reached`: the
  euro limit is reached, calls with a price stop; `exhausted`: one of the two).
- `GET /api/ai/budgets/agents` (paginated, by name): all agents of the organisation
  (personal ones too) with only `id` and `name`, so that `ai.manage` can set an agent
  budget without needing agent administration (`agent.manage`).
- `PUT /api/ai/budgets/organisation`, `PUT /api/ai/budgets/users/{user_id}`,
  `PUT /api/ai/budgets/agents/{agent_id}` with `{"tokens_per_day", "cost_per_day",
  "version"}`: `version` `null` creates, otherwise the version read (409
  `ai.budget_version_conflict` with `details.current_version`, also when two create at
  once). Without a limit 422 `ai.budget_limit_missing`; tokens 1 to 10¹², euros greater
  than 0 with at most two decimal places. An unknown person or an unknown agent: 404
  `users.not_found` or `agent.not_found`.
- `DELETE /api/ai/budgets/{id}?version=n` (404 `ai.budget_not_found`, 409 as above).
- Setting and removing are in the audit (`ai_budget.set`, `ai_budget.removed`, with the
  limits). Whoever does not have `ai.manage` gets 404 `ai.not_found` on every path.
  When a person or an agent is deleted, their budget goes with them.

**Effect.** Before **every** model call of a run, the step host checks the budgets of
the organisation, the triggering person and the agent against the day's sums from
`usage_record` (all calls of this scope, whatever the run; indexes by organisation,
person or agent and time; one query sums every applicable level in one pass with
`FILTER`, before the lock on the run's row, so that a long sum holds up neither a
cancel nor the renewal of the lease). Every limit reached counts, so the narrowest
wins. The check takes the day (UTC) from the clock (`core/clock.py`), as do the check
of a due term and the booking of usage: all three reckon with the same day, also under
the clock of the browser tests. If one is reached (usage ≥ limit), the run ends with
the stop reason `budget`; the journal holds the scope as a detail (`user`, `agent` or
`organisation`, with several the most specific), the conversation or thread the usual
"run ended" note with `budget`; the system entry names the scope as `budget_scope`
(`user`, `agent`, `organisation`; `null` on every other entry). A change of the budget
applies from the next call, also in the middle of a run.

- **Euros only with a price:** a euro limit sums only calls with a price set and
  applies only to calls whose model has a price at the connection. Without a price only
  the token limit counts (so a budget in euros alone does not stop an agent without a
  price).
- **One call over:** a call already sent is not cancelled. A run can therefore exceed a
  limit by one call, several runs at once by one each; after that none makes another
  call.
- **Automations** (M7, [`AI-AGENTS.md`](AI-AGENTS.md#automations-agents-work-without-a-prompt-since-m7)):
  a due term asks the same function
  (`app/modules/ai/budgets.budget_exhausted`, for the owner and the agent of the
  automation) and is skipped with `skipped_budget` instead of starting a run that would
  stop at once. Automations have no budget of their own.
- **Cost of the check** (fact sheet (German), local measurement with 100,000 usage rows
  of the day): without a budget one query, about 1 ms per call; otherwise two (the
  budgets, then one pass over the day): with budgets for person and agent about 5 ms
  (before, with one query per level, 7 ms); with an organisation budget about 20 ms
  (before 26 ms), because its sum reads every row of the day (review M7, finding 9;
  measured after fix 1, 14.11.2026, with 200 people and 20 agents). The day's bounds
  are values in the query, so that the plan knows the span. There is no daily sum as a
  table of its own; it only pays off with clearly more calls a day and an organisation
  budget.
- **Metric:** `herd_budget_stops_total{scope}` counts the runs a budget ended
  ([`AI-AGENTS.md`](AI-AGENTS.md#metrics-and-alerts)).
- **Not in M7:** budgets per space or per month.

## AI policy per space and AI lock

Both are administration, not use: whoever manages or moderates the space sets the
policy and the lock even without `ai.use` of their own (the interface then offers them
too). That a space is locked for AI is shown to all its readers. The short guide for
people: [Keeping knowledge from AI](CHAT.md#keeping-knowledge-from-ai).

- `POST /api/spaces` takes the same two fields, so a space can be locked from the start.
- `PATCH /api/spaces/{id}` (`space.manage`, with `version`): `ai_policy` is `any`
  (default), `restricted` (only connections with a `data_location` in
  `allowed_locations`, at least one location) or `none` (AI does not see the space, no
  embeddings). `allowed_locations` only together with `ai_policy`, and only with
  `restricted`.
- `PUT /api/pages/{id}/ai-lock` and `PUT /api/attachments/{id}/ai-lock`
  (`page.moderate`, body `{"no_ai": true, "version": n}`): locks a page or file for AI.
  A file on a locked page counts as locked as well. For a page, `"with_children": true`
  sets or lifts the lock on every page below it too. A page made below a locked page, or
  moved there, is locked from the start.
- For a run that reads content from several spaces, the strictest of their policies
  applies (`app/modules/ai/policy.py`); what AI may read is filtered by `ai_space_ids`
  and `ai_readable` (`app/modules/ai/policy_filters.py`) in SQL, in the same query as
  the rights.
- Since M8 the same policy applies to two further targets with their own
  `data_location` ([`MCP.md`](MCP.md)): an **external client over `/mcp`** (like a
  connection with the organisation's data location for `/mcp`, default `external`;
  spaces that exclude it, and everything with an AI lock, do not exist for the token)
  and an **external MCP server** a run wants to call (the strictest policy of
  everything read decides as before a model call; otherwise nothing is sent).

## Agents

The [AI chat](CHAT.md) and agents use these connections: an agent has a chat connection and a model, acts on
behalf of a person with `ai.use`, and its usage is booked to her. Before every model
call the strictest AI policy of the spaces the run has read applies (`policy_blocked`);
pages with `no_ai` it never reads or writes. Everything else (creating agents, levels
and tools, the audience rule, runs, releases, skills, memory, personal agents, worker
operation, metrics and alerts) is in [`AI-AGENTS.md`](AI-AGENTS.md).

## The semantic index

Besides full text, search can find what is meant: pages, tickets and converted
attachments are cut into chunks and embedded with a local model. Nothing leaves the
server for it, and no connection or provider is involved. Without the model everything
works as before, with full text alone.

- **Model:** one fixed model, `Snowflake/snowflake-arctic-embed-m-v2.0` at revision
  `95c2741480856aa9666782eb4afe11959938017f` (Apache-2.0; 768 dimensions, CLS pooling,
  queries prefixed `query: `), chosen after the measurement of plan M5 rest Task 10. Its
  weights are the publisher's 8-bit file (`onnx/model_int8.onnx` of that revision, 313 MiB with
  the tokenizer) and run on the processor through ONNX Runtime. Version 1.2.0 used the
  full weights (1.2 GiB). With the comparison's 166 questions the 8-bit weights found
  the answer among the first ten in 89.8 % of the cases, the full ones in 91.6 % (MRR
  0.687 and 0.702).
- **Runtime in the image:** onnxruntime, tokenizers and numpy are the backend's
  optional extra `embedding`, which the published image carries. The model itself is
  never in the image.

![Administration → AI settings → Semantic index: the model with its size and the button "Install model"](images/tour/en/55-search-model.webp)

- **Installing the model in the app:** where one container does everything (role `all`:
  `docker-compose.yml` in the root and `deploy/compose/compose.yml`), Administration → AI settings
  → Semantic index has the button "Install model" (`ai.manage`). Before anything is
  fetched the page says what comes, from where, and how much disk and memory it needs and
  this server has free; the button stays off while either is short. The app then fetches the
  files of that revision from huggingface.co (through `HERD_AI_EGRESS_PROXY` where one is
  set), checks each against the commit's hashes and the ones it carries itself, and shows
  how far it is; it can be cancelled. No setting and no restart: the worker finds the
  model within seconds and builds the index. It lies in `HERD_DATA_DIR/embedding-model`,
  so it stays when the container is updated. "Remove model" deletes it; search is full text alone
  then, and the index waits. Nothing is fetched unless somebody presses the button. An
  interrupted fetch leaves nothing behind that counts as a model. Audited as
  `embedding_model.install_started`, `.install_cancelled`, `.load_retried` and `.removed`.
- **Too little memory:** the installed model is loaded only while 1,024 MiB are free
  (the server's memory and the container's limit both count, with cgroup v1 and v2).
  Otherwise the page says so, the search goes by words, and the app looks again every 5
  minutes; the server is not driven into its limit.
- **If the app goes down while it loads the model** all the same, it does not load the
  installed model by itself at the next start, so that it does not go down again and
  again: a mark, the file `loading` beside the model, stays behind (an ordinary stop
  leaves none). The page says so and offers "Load the model again" and "Remove model";
  until then the search goes by words. By hand, should the page be out of reach: delete
  the directory `embedding-model` in the data directory (`/data` in the container), for
  the stack in the root `docker compose run --rm --no-deps --entrypoint rm app -r
  /data/embedding-model`, and start the app. Your content is not touched.
- **Fetching the model by command**, for several processes (`compose.nodes.yml`, the
  chart) or a server without a way to huggingface.co: `python -m app.stack
  fetch-embedding-model --into /models` fetches and checks the same files, writes each
  under a temporary name, renames it only after the check, and writes the manifest
  `herd-model.json` last; a directory already holding these files is left as it is. A
  failure is one line and exit code 1; with `--optional`, as the chart's init container
  runs it, it is that line and exit code 0: the worker starts, and the index waits for
  the model. Compose: `docker compose --profile embedding run --rm
  fetch-embedding-model` (volume `models`), then `HERD_MODEL_DIR=/models`. Chart:
  `embedding.existingClaim` and, to fetch, `embedding.fetch`
  ([CONFIGURATION.md](CONFIGURATION.md#ai-and-agents)). With `HERD_MODEL_DIR` set the app
  offers no button and only reads that directory.
- **After an update from 1.2.0** with `HERD_MODEL_DIR`: run the fetch once more (the
  chart's init container does it by itself with `embedding.fetch`). The full weights are
  deleted, the worker builds a new index with the 8-bit ones by itself, and until it is
  complete the search goes by words. Vectors of two forms of the model never stand in
  one index.
- **Database:** the index lives in PostgreSQL with the extension `vector` (pgvector),
  in a schema of its own, `herd_vector`. `python -m app.stack db-owner`, which every
  shipped stack runs as the superuser, creates it; with a database of your own, run
  once as a superuser in the app's database:
  `CREATE SCHEMA IF NOT EXISTS herd_vector; CREATE EXTENSION IF NOT EXISTS vector SCHEMA
  herd_vector; GRANT USAGE ON SCHEMA herd_vector TO PUBLIC;`. Without it the migration
  stops with `migrate.vector_missing` and names these statements.
- **What is indexed:** pages (drafts too; who may see a hit is decided when searching),
  tickets and converted attachments, a page and a ticket with the title as a heading, a
  file without its name, cut into chunks of 2,000 characters overlapping by 200. Never
  what AI may not read: a trashed page, a page or file locked for AI (a file on a locked
  page too), a space whose policy is `none`, or `restricted` without the data location
  `local`. Locking a page or a file, or trashing a page, removes its chunks in the same
  transaction; a changed policy takes effect through the index's jobs.
- **How it keeps up:** a change of a source's title or text queues a job (database
  triggers, in the same transaction as the change). It waits until the text has rested
  for a minute, at most 10 minutes after the first change, so writing a page does not
  embed it over and over; a lock, a move or a changed policy is due at once. A status,
  an assignment or publishing a page embeds nothing: each page and ticket counts the
  versions of its text alone (`text_version`). The worker takes due jobs one after the
  other, those of the generation in use first, embeds their chunks one
  by one, looks after every `HERD_INDEX_BATCH` whether it still should, and writes them only if the text is still the one it read. A text that changes
  meanwhile is embedded no further and rests another minute; a source somebody is just
  saving comes again after 5 seconds. A job whose embedding or writing fails is tried
  again after 1 and 2 minutes, then every hour; after 24 tries it is dropped (outcome
  `failed`, log `index.source_dropped` with the source's kind and id) until its text
  changes. A generation being built gives a source up at the third failure instead, see
  below. A change of a source given up is tried at once. A try counts when the worker takes
  the job, so a source that takes the whole worker down (killed for memory) is given up
  too; it is taken again 10 minutes after each time. A worker stopped in good order counts
  nothing.
- **Changing a policy** queues every page, ticket and file of the space within the
  request: about 1.4 s for 50,000 pages. Chunks that stand and stay allowed are not
  embedded again.
- **Generations and „Neu indexieren“:** Administration → AI settings → Semantic index
  (`GET /api/ai/embedding-index`, `ai.manage`) shows whether this server holds the
  model, the generation in use and one being built with its progress. The first
  generation starts by itself once a worker holds the model. „Neu indexieren“ (`POST`,
  audited `embedding_index.started`) builds a new generation beside the one in use;
  search keeps the old one until the new one is complete, then both switch in one
  transaction, and the worker deletes the old one's chunks afterwards in batches. Complete
  means that every source queued at the start is worked; a text changed meanwhile and
  still at rest does not hold up the switch and follows in the new generation. One source
  that cannot be indexed, or one in a hundred of those AI may read, does not hold it up either: the new
  generation takes it up again once in use, and the page counts it. If more failed, or
  nothing got in at all (no memory for the model, a full disk), the generation is shown as
  **failed** with their number, search keeps what it had (the old generation, or full text
  alone), and „Neu indexieren“ starts over once the cause, named in the worker's log, is
  gone. While one builds, another start answers 409 `embedding_index.building` (one begun with
  another model is replaced instead); while somebody's save stays open for more than half
  a second, 409 `embedding_index.busy` (try again); without the model 409
  `embedding_index.model_missing`.
- **An index no longer used:** without the model the index stays as it is, and there is
  no switch that deletes it. Its chunks keep their space in the database (a vector alone
  is about 3 KiB, and the archives grow with it), and every change of a text still
  queues a job, at most one per source. With the model back, the worker works them off.
- **Memory and processor:** the worker loads the model once it is there. Measured on a
  runner with 4 vCPU (24 and 25 December 2026): a process with the model alone holds 780 MiB,
  860 MiB at the peak with two long questions at once and 997 MiB while indexing (1.2.0:
  1,662, 1,743 and 2,941 MiB).
  It embeds one text at a time, about 4.6 chunks a second (1.2.0: 1.6): 10,000 chunks take
  about 36 minutes, reckoned from that.
  Indexing uses at most half of the cores. In role `all` one copy serves indexing and
  searching; where API and worker are processes of their own, each API process loads one
  too, for the questions people search with. Limits: **2 GiB** for a worker,
  **2 GiB** for an API pod, 2 GiB for a container of role `all`; the chart refuses
  `embedding.existingClaim` where the API or the worker has less than 1.5 GiB. The process's own share is
  reckoned: a whole one with the model has not been measured. A model that does not load
  is tried again every 5 minutes.
- **Metrics and alert:** `herd_index_jobs_total{outcome}` (`indexed`, `unchanged` (the
  chunks already stood), `removed`, `changed`, `lost`, `retried`, `failed` (given up)), the
  gauges `herd_index_backlog` (sources a failed generation gave up included) and
  `herd_index_lag_seconds`. The lag counts the generation in
  use alone, never one being built, and is 0 where no model is
  set up;
  `HerdIndexLagging` fires when it has been above 30 minutes for 15 minutes. No usage is
  booked: the local model has no connection and costs nothing per call.
- **There is no reranker.**

### Searching by words and by meaning

Once a generation is ready, search (Ctrl+K, `GET /api/search`, the agents' tool `search`,
also over `/mcp`) finds pages, tickets and converted files by their words **and** by what
is meant; messages by their words alone. Nothing has to be switched on.

- **How:** the query becomes a vector in the same process, never at a provider. The best
  200 of each kind by full text and the 200 nearest chunks of each kind are put into one
  order by their ranks (reciprocal rank fusion, `Σ 1/(60 + rank)`), a source with its best
  chunk. At most three chunks of one page, ticket or file take a place among the 200, so a
  few long documents do not crowd the others out. A hit found by its words quotes them as before; one found by its meaning alone
  quotes the chunk that was near. A chunk whose cosine with the query is below 0.24 (for
  agents 0.3) is no hit. That keeps most unrelated texts out, not all: a hit by meaning is
  near the query, not certainly an answer to it, and in a large stock a search that finds
  nothing becomes rare. Measured on 166 questions with the real model: 0.24 loses 4.8 % of
  the answers and lets 19.1 % of another question's texts through, 0.3 loses 11.4 % and
  lets 4.9 % through; an agent reads what it is given, so it gets the stricter one. A list
  ends after these candidates, at 800 hits at the latest.
- **Rights are the full text's own**, in the statement that ranks the chunks: spaces,
  drafts, trash, tags, an agent's read scope, the AI policy and AI locks. What is
  locked for AI is not in the index, so people find it by its words alone. A chunk of a text
  that has changed since does not count until it is embedded anew.
- **By words alone** are searched: a ticket key, a query with a "quoted phrase" or an
  excluded `-word`, everything without a ready generation, and any search whose vector is
  not there within 0.2 seconds. The API begins to load the model when it starts, in the
  background, where a generation is ready (measured: 2.4 seconds); until then searches go
  by words. At most two queries per process are embedded at a time, eight more wait in
  their order, and one person holds at most three of these places, over `/mcp` too (an
  agent's token counts for the agent) and, in the worker, with all runs that person asked
  for.
- **Further pages** of a list go on the way it was begun: the best of what was not shown yet, so
  nothing comes twice and nothing is skipped when a text changes meanwhile. A page waits up
  to 5 seconds for its vector, also for a model still loading. If the list cannot go on (the
  model is gone or too slow, a new generation took over), the page answers 409
  `search.list_expired`; what is shown stays, and the search window offers to search again.
- **Agents** search in the worker, which holds the model for the index anyway; the query
  is embedded before the tool's transaction opens.
- **PostgreSQL:** up to 10,000 chunks a person can see, the nearest are computed exactly,
  rights first; beyond that the HNSW index leads, checked against the rights, and the exact
  way stands in for it when fewer than 200 are left (at most three of one source), as long as the person sees at most
  50,000 chunks; beyond that the search takes what the index gave, which may be fewer
  hits by meaning (`hnsw_short`). **pgvector 0.8 or later is recommended** for large
  stocks: its index scan goes on until enough hits may be seen. 0.6 and 0.7 work, but look
  at 1,000 neighbours only, so someone who sees more than 10,000 chunks and yet a small
  part of everything always takes both ways, and the exact one computes up to 50,000
  distances (about five times the work measured below).
- **While indexing** in the same process (role `all`, and agents' searches in the worker)
  a query shares the model and its cores with the batches. Measured beside one batch of 8
  chunks: p50 53 ms, p95 74 ms, at most 88 ms, so searches by meaning go on. If the vector
  takes longer than 0.2 seconds on a slower machine, those searches go by words until the
  index is built. (These times were measured with the full weights.) A second copy of the
  model would cost another 770 MiB. A separate
  worker keeps the searches of the API apart from it.
- **Measured** (`scripts/measure_search.py`, made-up vectors, no model): with 20,000
  chunks, 4 vCPU, pgvector 0.6.0, the combined search took p95 89 ms for a person who
  sees 9,967 of them (full text alone 22 ms), 98 ms at 17,001, 58 ms at 1,679, and found
  all of the 20 nearest. Pages only: with as many tickets and files each kind adds its
  share (estimated at 40 to 50 ms at 10,000 chunks, not measured). The time to embed the
  query is not in it: with the real model p50 28 ms, p95 37 ms on an idle runner (166
  questions). Two queries of 1,000 characters at once took p50 521 ms and p95 607 ms: such
  long texts are searched by their words.
- **Metrics:** `herd_search_total{outcome}` (`hybrid`; full text because of the input:
  `words`; or because there is `no_model`, `no_index`, or it was `loading`, too late:
  `timeout`, `busy`, `failed`), `herd_search_nearest_total{path}` (`exact`, `hnsw`,
  `hnsw_exact`, `hnsw_short`) and the histogram `herd_search_embedding_seconds`. No alert: a search
  without its vector still answers, by words. If `timeout` or `busy` is a large share, give
  the API more processor. The query itself is in no log, metric or error.

## Testing without a provider

`backend/tests/support/openai_stub.py` is a local provider for tests and e2e:
`cd backend && uv run python -m tests.support.openai_stub --port 8099`, controlled through
`/_stub/script`, `/_stub/log`, `/_stub/reset`.

- It offers the models `gpt-6-luna`, `gpt-6-luna-mini` and `text-embedding-3-small`
  and without a script answers with "stub reply". In the AI administration, create a
  connection of the kind `local` with `base_url` `http://127.0.0.1:8099/v1` (without a
  key), test it and choose it as the default assignment; then create an agent and send
  it a direct message (a worker must run, e.g. `HERD_ROLE=all`).
- `POST /_stub/script` with `{"replies": [{"content": "…"}, {"tool_calls": [{"name":
  "search", "arguments": {"query": "…"}}]}]}` sets the next answers (one per model
  call, across all runs), `{"delay": 1}` delays every answer, `{"failures": [429]}`
  makes the next call fail. `GET /_stub/log` shows what a provider would have received
  (with headers: for testing only).
- The stub is test code, not part of the image.
