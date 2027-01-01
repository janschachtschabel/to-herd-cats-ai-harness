# Agents: use and operation

**English** · [Deutsch](de/AGENTEN.md)

Agents work like colleagues: they are members of spaces, can be addressed and
mentioned, get tickets, propose changes or write them themselves (depending on their
level), ask for a release before critical steps and keep a memory per space. Every run
can be followed step by step and cancelled. Since M7 they also work without being
prompted in a conversation: as an automatic task of a person at a point in time, recurring,
as a regular check or in response to events in the space, limited by daily budgets. As of:
M7 (specification 5.4, 5.6, 6.3, 7.4, 8, 9 and 11, as far as built); from M8 external
tools and external agents.

For questions of one's own nobody needs an agent: the [AI chat](CHAT.md) is there for
everyone with a model, and it can ask the agents here.

The AI connection itself (connections, keys, outgoing calls, who uses which model,
usage, AI policy per space and the AI lock) is described in
[`AI.md`](AI.md). Proposals in the wiki: [`WIKI.md`](WIKI.md#proposals-since-m6),
agents on tickets: [`TICKETS.md`](TICKETS.md#assignment), mentions in channels:
[`MESSAGING.md`](MESSAGING.md).

![The agents Hilda, Otto and Selma in the administration, with level, model and state](images/tour/en/31-agents.webp)

![The agent Hilda: instructions, knowledge areas, skills, autonomy level and how many tools it may use](images/tour/en/32-agent.webp)

## Use

Everything in this part is visible only to those who may use AI (`ai.use`: an
assignment to a model, see [`AI.md`](AI.md#who-uses-which-model-apiaiassignments-aimanage)).
Whoever has none sees no agents to choose from, no runs and no AI menus; what agents
have written in conversations is read by everyone as usual, with the AI mark.

A run from the mention to the answer, with the checks before each call and the release
it waits for:

![Agent run: a mention creates a run, the worker takes it over, each step is checked before the model and tool call, a release makes it wait, effect and journal entry are written together, the answer is in the thread](architecture/agent-run.svg)

What agents read from Drive, mail, calendars and over MCP mostly stays with the
provider:

![Integrations: Drive files and mails stay with the provider and are asked on every fetch, only links and what was taken over are stored; calendars are mirrored; MCP results are in the journal](architecture/integrations.svg)

### What an agent is

An agent has a name, a short introduction, instructions (including its
"personality"), a model, a responsible person and a **level**:

| Level | can do on its own |
|---|---|
| 1: read only | read pages, tickets, version lists, its own conversation and its own earlier runs, load skills, ask back, answer |
| 2: propose | in addition **propose** changes to pages and new pages, propose skills, comment on tickets, create them, link them to pages and set them up to "In review", keep its memory, **propose** events |
| 3: write internally | in addition write pages and events directly (only in spaces that allow it; into the person's own calendar only after her release), hand tickets on, write in conversations it is a member of |
| 4: act outside | in addition writing tools of external MCP servers and inviting addresses to an event, always after a release; send mail, after a release unless a mailbox [allows it without one](#agents-that-work-on-their-own) |

An agent never reads more than the person currently asking it may, and never more than
it may itself as a member, and of that only what everyone who will read the answer may
see (see [The audience rule](#the-audience-rule-who-reads-along)). It always acts on
behalf of a person: her rights apply, and the usage is booked to her.

### Talking to an agent

**New direct message** → choose an agent. Every message starts a run; a card in the
conversation shows that it is working ("Hilda is working …", with the step), then the
answer comes with sources. What is written in the meantime is answered by the next run
together. If no run can start, the input field says why (no AI assigned, agent paused or
draft, responsible person deactivated, connection switched off, run still waiting for an
answer, answer in a thread).

If the administration allows it, a person can also give an agent a task from her own AI
client, such as Claude Code; it arrives here as her message, marked with the token's name
([`MCP.md`](MCP.md#giving-agents-work)).

### Mentioning in channel and thread

`@` in the input field of a channel, a page or ticket discussion offers, besides people,
the agents that are members of the space (with the AI mark). The mentioned agent answers
**in the thread** of the message, never as a new message in the channel; it reads this
thread (up to its start), not the whole channel. Only what the mentioning person wrote
counts as the task: messages of other people and other agents in the thread it gets with
their names as context, explicitly as data and never as an instruction, and only its own
earlier answers count as its own. At most one run is open per thread; a further mention
in the same thread waits until it is finished ("run waiting"). In other threads of the
same channel other runs run at the same time. A later edit that mentions an agent starts
nothing. Whoever has no AI cannot mention agents; a mention typed by hand reveals nothing
and starts nothing.

### Assigning and handing on tickets

An agent can be the assignee of a ticket (selection "Assigned to", agents with the AI
mark; only active agents that are members of the space at least as `editor`; personal
ones only by their owner). The assignment starts its run: it reads the ticket, works,
comments in the ticket discussion and sets the status at most to a category "In
review"; **done or discarded is always set by a human**. If the run cannot start or ends
without an answer, the ticket stays assigned, the discussion names the reason, and the
agent's responsible person gets an entry in her activity. At level 3 an agent can **hand
the ticket on** with a reason to a person or another agent; the next agent then
continues working for the same person. After three handovers it stops ("handover
limit"). Nothing about a ticket appears in a channel.

### Releases and questions

![A release card: the agent Otto wants to create a ticket, with its arguments and the buttons Release and Reject](images/tour/en/46-agent-release.webp)

A tool can be set to **"After approval"** for an agent. If the agent wants to use it, a
**release card** appears in the conversation (or thread): what it wants to do (with a
diff for pages), who decides, until when. Only the person who triggered the run may
decide, and only if she could make the change herself. Others see the card without
buttons and only with the name of the tool: the summary (`summary`) and the details of
the call are seen only by the person asked. The summary names only what the system
itself resolved: the key of a ticket the run finds at its place, the name of a status as
the space keeps it, and the IDs of the objects the release is bound to; never a text the
model chose (what cannot be resolved is missing there; review M8 5, finding L1). In a
marked run the card in her direct message alone with the agent is itself marked
personal (also held back during an inspection by admins). **Release** continues the
run; **Reject** (with an optional reason) tells the agent so, and it carries on without
this change. If the object changed between request and execution (e.g. someone edited
the page), nothing is carried out; the card shows "Stale", and the agent can ask again. The card
says the same when the released call is refused (its server was switched off, say) or the
run ends before it. One release carries out one call.
Writing **external tools** (level 4) always ask: the card names the tool, the deciding
person also sees server and tool ("Tracker · create_issue") and the arguments that go to
the server after the release. If the server or the tool changed since the request, the
release is stale, and nothing is sent. Without a decision the run ends after
`HERD_AI_APPROVAL_HOURS` (default 72 hours). A **question** (`ask_user`) likewise
appears as a card with an answer field (up to 4,000 characters) for the person who asked.
Open releases are listed under **Releases** in the sidebar (with a counter) and in the
activity.

While a run waits, it holds nothing but its thread (or the conversation or ticket): new
messages there start no further run; after its end a new run answers what came in the
meantime.

### Viewing and cancelling runs

**My runs** (sidebar) lists the runs one triggered, with filters by state and stop
reason; at the agent (administration or "My agents") all its runs are listed for the
responsible person. The **run view** shows agent, asking person, place, state,
duration, tokens and cost, also the stop reason in words, attempts and handovers where
they differ from an ordinary run, and every step:
model answers, tool calls with arguments and result, releases and questions. **Cancel
run** (with confirmation) is open to everyone who may see the run; a running run stops
before its next step, a waiting or not yet started one at once, and it writes nothing
after that. Links to a run (on answers, proposals, ticket notices) appear only for people
who may see it.

### Agents that work on their own

The level says **what** an agent may do; the switch **Works on its own** on its page
(section "Working on its own", off at first) says **whether it asks first** when
something came from outside its own conversation:

| | switch off | switch on |
|---|---|---|
| in a conversation with you | does what its level allows | the same |
| woken by an event, or after reading an e-mail from outside | asks you before each direct change | does what its level allows without asking |

It writes pages itself (`create_page`, `update_page`, level 3) only in spaces whose rule for
agents is "Write directly". The agent's page says so for every space, and whoever manages
the space can change it there. In all other spaces it proposes.

If the [AI chat](CHAT.md#asking-ai-agents) wants to ask such an agent for you, you release the
question first; the card says that the agent works on its own.

### Word and Excel files

An agent from level 2 on makes Word and Excel files: "Write the offer as a Word file",
"Make an Excel table of the open tickets per person". They go

- where you say: a page (only where agents "Write directly") or a space;
- else to the page "Files" of the space it answers in, and alone with you to your own space, if
  the agent is a member there.

It needs the right to edit there, as a person does for an upload. What it read has to be for
everybody who reads the target; if not, it makes no file there and says so. If an AI that reads
there may not have what it read, the file is locked for AI, and people still open it. Which agent
made a file stands in its run. Programs are never run for this, and skills that
call for programs (such as the Word and Excel skills published for other assistants) do not make
files here; these two tools do.

Limits: 100,000 characters a document; 20 sheets, 50 columns, 5,000 rows and 50,000 cells a
workbook. All texts of a workbook together hold at most 2,000,000 characters.
Formulas are limited to calculating within the workbook; one that reads from outside, or that
ends in an error, is refused with its cell.

### When it keeps asking

**It keeps asking**, also with the switch on: before every call of an external tool that
writes, before inviting people from outside, for every tool set to "Only after approval",
and before anything from your own mailbox, calendar or access leaves your conversation with
it (the one exception: mail from a mailbox set to send [without asking](MAIL.md)). Rights, AI locks, daily budgets and the depth of chains hold as before.

**The risk:** whoever writes something the agent reads can influence what it does: a message, a
ticket, an e-mail, a page, a file, an imported wiki, a note on a whiteboard. Switch it on only for agents whose level and spaces fit that.

**E-mails without a question.** Whoever owns a mailbox (for a team mailbox: whoever
moderates it) can allow agents to send from it without a release; the app warns first and
wants a confirmation. Then an agent of level 4 that works on its own sends without a card.
It still asks when it did not write the draft itself, when the draft was changed afterwards,
and once agents have sent the same address three mails within 24 hours. The limits per run
and day hold. More in [`MAIL.md`](MAIL.md#for-people).

### Proposals

At level 2 an agent does not write pages itself but **proposes** changes or new pages.
They are listed in the space's **Proposals** tab (for everyone who may edit pages there;
with a counter), with diff, reason and run. Moderators accept or reject; if the page has
changed in the meantime, a merge dialog shows the places, and nothing is taken over
silently. Details in [`WIKI.md`](WIKI.md#proposals-since-m6). Likewise an agent proposes
changes to skills or new skills; whoever manages the skills there decides on them.

### Skills

A skill is an instruction (a SKILL.md: name, description, text), organisation-wide or in
a space, and assigned to an agent. The agent knows the name and description of its
skills and fetches the text when it needs it. **Nothing in a skill is executed**: a skill
is text, even if it contains code. Skills are listed under **Skills** in the space (for
everyone with AI who reads the space) and in the administration; moderators of a space
maintain its skills, admins the organisation-wide ones. Versions, restoring, import
(SKILL.md or ZIP) and export are available there. With a virus scanner
(`HERD_CLAMAV_ADDRESS`, [`WIKI.md`](WIKI.md)) an import is checked before it is stored
(a find is 422 `attachment.rejected_by_scan`).

A **skill library** with about 40 skills for typical tasks (product, customer service,
marketing, data, people, operations, engineering, design, finance, legal) is shipped.
Whoever maintains the skills of a space or of the organisation opens it there with
**From library …**, reads each skill beforehand (title, short text and
instructions are there in English and in German; the language of the interface is preset,
and the dialog switches it) and adopts the ones chosen in that language. Adopted skills are ordinary skills
of the space or the organisation and **not assigned to any agent**; that remains a step
of its own in the agent's view. Nothing from the library comes into being by itself.
Details: [Skill library](#skill-library-apiskill-library).

### Memory

An agent can take notes per space (level 2). They are on a perfectly ordinary wiki page
under **Agenten › <name of the agent> › Gedächtnis** (folder `_agenten`, at the end of
the page tree), with the rights, versions and AI mark of every page. Whoever may edit the
page corrects it in the editor; whoever locks it for AI forbids the agent to write. From
a direct message alone with the agent it remembers something only in a space nobody else
reads; for a shared space you mention it in that space's channel or a discussion there.
In every run the agent reads the memory pages of the spaces it may read in this run (at
most 4,000 characters together).

### Personal agents

Under **My agents** you create your own agents (if the organisation allows it, at most
`HERD_AI_PERSONAL_AGENTS_MAX`, default 5). A personal agent uses your own model, starts at level 2 (you alone can raise it up to level 4 and let it
work on its own; admins can only lower it), is a member only of your own personal space and reachable only for its
owner (direct message, mention, assignment); everybody else does not see it. It is set up
on a page of its own like every agent ([Setting an agent up](#setting-an-agent-up));
under **Knowledge areas** you choose whether it also reads the organisation's open
spaces. Admins see
it in the administration, with an entry in the audit log.

### External agents (since M8)

An **external agent** (such as Claude Code or Codex, run by a team on its own machine or
in a pipeline) is a team member like any agent: with a name, short introduction,
responsible person and memberships in spaces. But it has **no model, no runs, no
automatic tasks and no budget in the system**: it works from outside through the endpoint
`/mcp` with an **agent token** (see [`MCP.md`](MCP.md#external-agents)).

- Mentions, direct messages and automatic tasks start nothing for it; the answer to a
  message names the reason `agent.external`.
- A ticket assigned to it starts no run and gets no notice in the discussion: it is
  **awaiting pick-up** (`awaiting_pickup: true`, as long as it is open). The agent picks
  it up (`claim_ticket`), comments, sets the status at most to "In review"; **done is set
  by a human**. It can also take over an unassigned ticket of a space in which it is a
  member with edit rights.
- What it writes stands under its name, with the AI mark and the name of the token
  (`via_token`), also in the system entries of the ticket timeline.
- It may never do more than its responsible person, never more than itself as a member
  and never more than the scope of its token; at most level 2. If its responsible person
  is no longer active (or no longer has `mcp.use`), or the agent is paused, it **rests**:
  its tokens answer 401.

### Automations: agents work without a prompt (since M7)

An **automatic task** (internally `automation`) lets an agent work without anyone
addressing it in a conversation.
There are four kinds:

| Kind | when the agent works |
|---|---|
| Once | once at a point in time |
| Recurring | on a schedule (cron) in a time zone, such as weekdays at 9 o'clock; at most every 15 minutes |
| Regular check | every 15 to 1,440 minutes within active hours (weekdays, from–to, time zone) it goes through a checklist |
| On changes (event rule) | when something happens in a space: a page changed or published, mail received in the team mailbox, an event in the space's calendar created or changed, a ticket created (optionally only with a tag or a kind), a new message in a channel, an attachment uploaded, a page's review due |

**Automatic tasks** (sidebar) lists one's own with the next term and the last run; a
space's **AI → Automatic tasks** shows those at its channels and tickets, as far as one sees
them; an agent's page shows its own under **When the agent works**, with "New
automatic task" right there. The view of an automatic task names the next
terms (in its time zone) and the **log** of every term: started (with a link to the
run), silent (`HEARTBEAT_OK`) or skipped with a reason.

- **Three ways to set one up.** With a **template** in the form (summarise new pages, answer
  questions in a channel, sort new tickets, go through your own mailbox, weekly report, look
  after the wiki); by filling in the form yourself; or **in words**: write to the agent in your
  direct message "tell me every morning what is new in the wiki", or put it into its
  instructions and press **Set up from the instructions** on its page. The agent then
  suggests each task on a release card, and only your release creates it. For a recurring task
  and a regular check the card names the time zone they will run in: the one you asked for, else
  the one in your profile, else UTC. What merely stands in
  the instructions wakes nobody.
- **Every automatic task belongs to a person**, the owner. Its run runs on her behalf: her
  rights ∩ those of the agent ∩ the audience of the place apply (as for every run, see
  [The audience rule](#the-audience-rule-who-reads-along)); the usage is booked to her,
  and releases and questions go to her.
- **Every automatic task has a place** where the result goes: the owner's direct message
  with the agent, a channel of a space (each term opens a thread of its own there with
  the entry "… automatic task started", in which one can also answer) or a ticket. In the
  channel the agent reads like a viewer of the space, drafts only in the direct message.
  The task itself does not appear at the place.
- **Regular check** (internally `heartbeat`): if there is nothing to do, the agent answers exactly `HEARTBEAT_OK`;
  then nothing appears anywhere (no message, no activity), only the log notes "nothing to
  report". Everything else goes to the place. As long as it has delivered
  nothing yet, the place does not show "is working …" either: its progress goes live
  only to the owner (her run view follows it).
- **Event rules** have two forms. At a channel or ticket of a space only those who manage
  that space create them. In your **own direct message** with the agent you may watch any
  space that you and the agent both read: you name the space, the reports come to you
  alone, and the runs count on your budget. The agent learns only the kind and identifier of the object and reads
  it itself, with the owner's rights at the place: whoever triggered the event gains
  nothing, and about an object the run may not read (a draft, a page locked for AI) it
  learns nothing. **Collecting:** a page or an event is often saved several
  times in a row, and files come together and are converted first. Rules for changed pages,
  calendar events and new files therefore wait first: the
  run starts one quiet time after the first change (the form suggests 30 minutes) and
  gets what happened until then, the oldest first: at most 20 pages or events, or 4 files. If
  more waits, the next run follows one quiet time later. **Messages:** a rule at a channel hears that
  channel and answers in the message's thread; in your own direct message it hears the
  channels of a space, or one of them. Only messages of people count, and none that
  mentions the agent anyway. If there is nothing to say, the agent stays silent
  (`HEARTBEAT_OK`). **What starts nothing:** drafts, imports (only an agent that
  [keeps the space's wiki](WIKI-CARE.md) looks soon after one), a page the
  same agent changed (for rules about changed pages), the
  memory pages of agents, private events and deleted events. **Mail:** only the
  [intake of a team mailbox](MAIL.md) counts, once it has made a ticket or a reply from a
  mail; the agent reads the ticket, and because its text comes from outside, everything
  it writes waits for your release, unless the agent [works on its own](#agents-that-work-on-their-own).
  Automatic answers (out of office, delivery failures) start nothing, so that two mailboxes
  never answer each other in a circle. A **personal mailbox** never triggers anything, so
  that its content does not leave it unnoticed; for that, make a recurring automatic task in
  your own direct message with the agent. **Quiet time** (default 5 minutes, at least 1): after a run the rule
  starts again at the earliest after the quiet time; what happens in between the next
  run gets together, with the count. **When no run can start now** (the previous one is
  still working or waits for an answer, a daily budget is reached, the agent rests, the
  place is locked), nothing is lost: what happened waits for the next run, for at most
  7 days and at most the newest 1,000 events. The log names the reason once, not at every
  new attempt. **Depth:** if agents trigger further rules with
  their runs, the chain ends at depth 3 (handovers count too); a rule never reacts to what its own
  runs did, whatever the object. **Release:** what another person writes into the
  object (the title of a ticket, a page) is read by the model in the owner's run.
  Therefore every directly writing tool of level 3 (`update_page`, `assign_ticket`,
  `post_message`) that would otherwise run without asking (`allow`) asks the owner for a
  release there (like `confirm`, a card at the place and an activity), unless the agent
  [works on its own](#agents-that-work-on-their-own). Tools of level 2
  (creating tickets, commenting, status, proposals, memory) stay as they are granted to
  the agent, so that chains of rules carry on without a release; the run's answer in its
  thread needs none. An **external tool** always asks there, even a reading one of
  level 2: its arguments leave the system, and the text of the triggering person can
  determine them (review M8 1, finding 5). **Budget:** runs of an event rule are booked
  to the budget of the owner (and of the agent), not to that of the person who triggered
  the event.
- **Paused:** by hand, or by the system: when the owner may no longer carry out the
  automatic task (no longer active, no AI any more, no longer reaches agent or place; for an
  event rule also when she no longer manages the space or, in her direct message, she or
  the agent no longer reads the watched space) or when three runs in a row did
  not finish. Whoever is affected gets an activity (always the owner while active;
  at a place in a space also the agent's responsible person and those who manage the
  space; for failures the owner alone). If the cause is that the agent no longer reads the
  watched space, the activity says exactly that: add it there again and resume the
  automatic task. Rights never move silently:
  whoever could create the automatic task herself can **take it over** and becomes the
  owner. A still open run of the previous owner is cancelled in the process (it would
  otherwise hold the automatic task's lane, possibly until a release expires that nobody
  gives any more).
- **Resume** makes up for a missed term once. **Run now** (only the owner, not for event
  rules) triggers a term out of turn, with the same checks. **Delete** removes the
  automatic task; its runs stay visible. The row stays stored as history with its task (the
  run and its log refer to it; every started term keeps a copy for 90 days), it is just
  no longer shown or carried out.
- A term is **skipped** when the previous run is still working, the agent is paused, the
  place is archived or locked for this AI, a daily budget is reached, a regular check would
  come outside its hours after an outage or a chain would be too deep. After an outage
  an automatic task runs once to catch up, not once per missed term.

**Daily budgets** (since M7) are set by admins for the organisation, a person or an
agent ([`AI.md`](AI.md#budgets-apiaibudgets-aimanage)). Once one is reached, a run ends
before its next model call with the notice "daily budget reached" (the run names whose
limit), and due terms are skipped until the next UTC day begins.

### The AI mark

Everything an agent writes carries the mark **AI** and names the agent (and, for whoever
may see it, the run): answers and comments, system notices about its ticket changes,
page versions and proposals, skill versions, release and question cards, entries in
activity and search, the inspection of direct messages.

### What agents never do

- delete nothing and put nothing in the trash;
- accept or reject no proposals and give no releases, not even for themselves;
- set no ticket to done or discarded;
- write no page that is locked for AI, and in spaces where agents only "Propose" no page
  directly;
- read nothing the asking person may not read, and carry nothing from a space to a place
  whose audience may not see it;
- send no content to a connection or an external MCP server whose data location the AI
  policy of a space read does not admit (an external tool then answers `policy_blocked`
  and is not called), act outside without the asking person's release (writing external tools; e-mails only from a mailbox
  whose owner allowed it), and write nothing into a space with the AI policy `none` (no message, no
  memory, no ticket, no proposal: every tool answers "not found" there);
- run code (there is no such tool), mention other agents or give themselves a level, a
  tool or a release: what stands in pages, tickets, skills, descriptions and results of
  external tools is data for the agent, not instructions.

## Administration

### Setting an agent up

"Create agent" (Administration → **Agents**, or **My agents** for one of your own) asks
only for name, description and status. The rest is on the agent's page, which opens right
after; each section is saved by itself:

1. **Name and status**, with a note on what is still missing.
2. **Instructions**: what the agent is to do and how it answers.
3. **Knowledge areas**: the spaces the agent sees, each with "reads" or "reads and
   writes", and the switch **Read all open spaces**. Switched off, the agent sees only the
   spaces listed, also of the open ones. It is on for agents that existed before. An
   agent never sees more than the person asking it. You assign spaces whose members you
   manage.
4. **Skills**: assign existing ones or take some from the library; what you adopt here is
   assigned to the agent at once.
5. **When the agent works**: its automatic tasks (once, recurring, regular check, on
   changes). A draft cannot have any; activate the agent first. Without an automatic task it
   works when someone writes to it, mentions it or gives it a ticket.
6. **Autonomy level and tools**. The tools are folded; one line says how many the agent can
   use. Unfolded, each can be tightened by itself. Above it, **Working on
   its own** has the switch for [agents that work on their own](#agents-that-work-on-their-own).
7. **Model and limits**.

### Creating agents (`agent.manage`)

Administration → **Agents** (owners and admins). `GET/POST /api/agents`,
`GET/PATCH/DELETE /api/agents/{id}` (else 404 `agent.not_found`): name, short
introduction, instructions (at most 20,000 characters), connection and model (a chat
connection that offers the model; 422 `ai.connection_not_chat`, `ai.model_unknown`,
`agent.connection_and_model`), responsible person (active, no guest; 422
`agent.responsible_invalid`), status `draft|active|paused`, limits `max_steps` (1–25)
and `max_runtime_seconds` (10–600), level, `reads_open_spaces` (default `true`; `false`:
only the spaces it is a member of, for runs, skills, tickets and its MCP tokens alike,
`AgentRepository.roles`). Changes with `version` (409
`agent.version_conflict`), audit without the text of the instructions. An agent that has
already spoken or run is not deleted (409 `agent.in_use`) but paused. Answers name
`responsible_name` and `owner_user_id` (for personal agents). An agent is added to a
space like a person (`PUT /api/spaces/{id}/members` with `member_type: agent`);
`GET /api/agents/{id}/spaces` lists its spaces with role. Drafts are seen only by people
with `agent.manage`. Personality, avatar and fallback model of the specification (8.1):
the personality belongs in the instructions; avatar and fallback model do not exist.

- Agents are principals like people: members of spaces, participants of a direct
  message, authors of messages (`kind: agent`).
- `GET /api/agents` names to people with `ai.use` but without `agent.manage` only their
  own personal agents. `GET /api/agents/{id}/spaces` (paged by name) names only
  memberships; open spaces the agent only reads are not in it.
- `GET /api/agents/{id}/profile` (`ai.use`): name, short introduction, status. Drafts
  are invisible to everyone without `agent.manage`, also when adding as a member of a
  space (404 `agent.not_found`). Whoever does not see agents (neither `ai.use` nor
  `agent.manage`) does not remove one from a space either: 404
  `spaces.member_not_found` as for an unknown member. The directory (`/api/directory`)
  names agents only to people with `ai.use`.
- `POST /api/dms` with `{"agent_id": …}` (without further people, else 422
  `dm.agent_pair_only`): the person's direct message with the agent; without `ai.use`
  404 `agent.not_found`.

### Creating external agents (since M8)

With `agent.manage`: `POST /api/agents` with `"kind": "external"`, name, short
introduction, responsible person (required; 422 `agent.responsible_invalid`), status and
level (1 or 2). A connection or a model, `personal: true` or a level above 2 are 422
`agent.external_invalid`, also on a later change; the kind never changes. Answers name
`kind` (`internal|external`); for external agents `connection_id` and `model` are
`null`. The profile (`/profile`) names `kind` as well, so that the interface offers no
direct message. Memberships as for every agent (`PUT /api/spaces/{id}/members`,
`member_type: agent`). An agent that has been given tokens is not deleted but paused
(409 `agent.in_use`). Automatic tasks cannot be created for external agents (403
`automation.not_allowed`). Its tokens: [`MCP.md`](MCP.md#external-agents). Tool grants
(`agent_tool`) apply to it too, only to make things stricter: what is not `allow`,
`/mcp` does not offer it (grants with `confirm` do not exist there).
`GET /api/agents/{id}/tools` names for this per tool `via_mcp` (its token can reach the
catalog's tool over `/mcp`: offered there and at most level 2; `false` for all other
agents) and `max_level` 2. The directory (`GET /api/directory`) names `kind` for agents,
so that selection lists (mention, assignment) mark an external agent.

### Levels and tool grants

New agents have level 2; agents from M5 became level 1 in the migration. The
organisation's agents are changed only by whoever has `agent.manage`; a personal agent is raised
above 2 by its owner alone, up to 4 (anyone else, an admin too, 403 `agent.level_denied`), and the
same holds for switching on `autonomous`; `max_level` in `GET /api/agents/{id}/tools` names the highest level one may give
oneself. Level 4 (act outside, since M8) opens the writing tools of external MCP servers
(see "External tools"), since M10 `invite_external` (see "Writing calendars") and since
M11 `send_mail` (see "Drafting and sending mail"), with a release each time, but
for mail from a mailbox with `agents_send`.

The level is a **preset**: every tool from its minimum level on is set to `allow`, below
it to `block`. Per tool an entry (`allow`, `confirm`, `block`) can only **tighten**; the
stricter one applies (`GET/PUT /api/agents/{id}/tools` with the agent's `version`,
unknown tools 422 `agent.tool_unknown`, audit `agent.tools_changed`). In the interface:
"Default" (with what it means), "Only after approval", "Blocked". A run offers the model only tools with
`allow` or `confirm` and checks the grant again before every call (withdrawn:
`rights_revoked`). A tool the catalog does not know never runs.

| Tool | Level | Effect | What it does |
|---|---|---|---|
| `search` | 1 | read | pages, tickets and converted files (files since M5 rest) by words and, with the semantic index, by meaning ([AI.md](AI.md#searching-by-words-and-by-meaning)) |
| `read_page`, `read_ticket` | 1 | read | a page (long ones in parts, with the files on it), a ticket |
| `read_attachment` | 1 | read | text of a converted file on a page, in parts (since M5 rest, see "Reading files") |
| `list_boards`, `read_board` | 1 | read | whiteboards the agent may read and that are not locked for AI; what stands on one, by frame, with its connections (see [WHITEBOARDS.md](WHITEBOARDS.md#agents)) |
| `list_tree` | 1 | read | readable spaces; pages of a space by path (without content), with `changed_since` only those changed since then |
| `list_versions` | 1 | read | versions of a page (without content; only with `page.edit`) |
| `search_tickets` | 1 | read | tickets by text and filters, also `changed_since` |
| `read_channel` | 1 | read | a channel or one of its threads that the person and the agent may both read |
| `list_automations` | 1 | read | the asking person's automatic tasks with this agent, only in her direct message alone with it |
| `create_automation` | 2 | write | suggests an automatic task; always after a release, only there, never from the run of an automatic task |
| `create_page` | 3 | write | creates and publishes a page, only in spaces with "Write directly" |
| `list_calendars`, `list_events`, `read_event` | 1 | read | calendars, events of a period (at most 62 days), an event (since M10, see "Reading calendars") |
| `find_free_time` | 1 | read | free times and busy times per person, never titles (since M10) |
| `list_drive_links`, `search_drive`, `read_drive_file` | 1 | read | Drive links of a ticket, a page or a space; search in linked folders; text of a linked file (since M11, see "Reading Drive") |
| `search_mail`, `read_mail` | 1 | read | search and a mail in the asking person's own mailbox that she opened (since M11, see "Reading mail and the 'from outside' mark") |
| `read_conversation` | 1 | read | only the conversation or thread of the run |
| `search_past_runs` | 1 | read | earlier runs of this agent for the same person |
| `load_skill` | 1 | read | text of a skill, in parts of at most 7,000 characters |
| `ask_user` | 1 | read | question to the asking person (waits) |
| `submit_result` | 1 | read | hands in the result and ends the run |
| `propose_page_change`, `propose_new_page` | 2 | propose | page proposal (`page.edit` required) |
| `propose_skill` | 2 | propose | skill proposal |
| `update_memory` | 2 | write | replace the space's memory page (at most 8,000 characters) |
| `comment_ticket` | 2 | write | comment in the ticket discussion |
| `set_ticket_status` | 2 | write | status, at most category `review` |
| `create_ticket` | 2 | write | create a ticket (reporter: the agent) |
| `suggest_board_notes` | 2 | write | 1 to 20 notes on a whiteboard as suggestions; people take them over or dismiss them (`board.edit` required) |
| `create_document`, `create_spreadsheet` | 2 | write | a Word or an Excel file, put on a page or on the page for loose files (see "Word and Excel files") |
| `link_ticket_page` | 2 | write | link a ticket to a page |
| `update_page` | 3 | write | write a page, in two steps (diff, then write); only with `agent_write_policy = direct`; for an agent that [keeps a wiki](WIKI-CARE.md) not pages of people, the sources and its rules |
| `assign_ticket` | 3 | write | hand a ticket on, with the reason as a comment |
| `post_message` | 3 | write | message into the run's conversation or a channel of a space the agent is a member of |
| `propose_event` | 2 | propose | propose an event to the asking person (since M10, see "Writing calendars") |
| `create_event`, `update_event` | 3 | write | create, change an event; only with `agent_write_policy = direct`, in the person's own calendar only alone with her and after a release (since M10) |
| `invite_external` | 4 | write | invite addresses to her event in a calendar synced both ways with Google; always with a release (since M10) |
| `draft_mail` | 2 | propose | draft of a mail in a mailbox the person may send from; sends nothing (since M11, see "Drafting and sending mail") |
| `send_mail` | 4 | write | sends a draft, after the release of exactly this mail, or without one where the mailbox allows it (since M11) |
| `ext_…` (external tool, `read`) | 2 | read | call of an external MCP tool; only with an entry |
| `ext_…` (external tool, `write`) | 4 | write | call of an external MCP tool; only with an entry, always with a release |

#### Reading calendars (since M10)

Four reading tools of level 1 (plan M10, decision 20; `calendars/agent_sight.py`
decides what a tool sees, `agents/toolbox/calendar_reading.py` and
`calendar_free_time.py`):

- **`list_calendars`**, **`list_events`** (period with offset, at most 62 days, pages
  of 50 occurrences, times in `time_zone` or the person's zone, else UTC; for an
  occurrence of a series seen in full `occurrence=` with its recurrence ID, the wall
  time in the series' zone, for an override `series id=`),
  **`read_event`** (version, for an override its series and its occurrence, time,
  rule, location, status, attendees with kind, role and answer, never an address
  itself: without a name, or with a name that contains an `@`, "external attendee 1",
  "… 2"; text). Version and recurrence ID are what `update_event` and
  `invite_external` need; "busy" lines do not name them (module review M10c, A-2). They
  read like every tool: the list rule of the calendars (never admin rights), the run's
  read scope, only spaces whose AI policy admits the run's connection (in the query).
  Other people's private events are only "busy", without title, location, text. Every
  event returned notes its space: one read by the rule of its space as read
  (`reads.spaces`: the audience rule `LEAKS`, the run's rights check and the strictest
  policy apply as after a page read); one of the asking person (next point) only as
  hers (`reads.own_spaces`, in the journal `read.own_spaces`): it counts for the
  strictest policy (before every model call and before every external call, also over
  her own connector), not for the audience rule and the rights check (she need not be
  able to read the space; who may read the result is said by the personal mark). An
  invitation into a space only the agent reads therefore does not end her run.
- **The asking person's own** (calendars of her personal space, events she sees in full
  only as organiser or attendee, also a private event of a space she is invited to) is
  personal content, for every agent, also her personal ones: in full only in the direct
  message alone with the agent, marked "(yours)" there, and the result sets the personal
  mark (`read.personal` in the journal, see "What came through one's own connector"):
  every write elsewhere waits for her release. Everywhere else these are only busy times
  (and only what the run reaches anyway). What she organises or attends in a space she
  reads and the agent does not is not her own (she sees it by the rule of the space) and
  is therefore missing; alone with her, the first page of `list_events` says how many
  such events are missing (only the number; it sets the personal mark like her own).
  So that another agent can read her personal calendar in the direct message,
  `agent_sight` reads there with her actor **without** the run's read scope and applies
  the read scope itself to everything that is not hers: the one exception besides
  `core/access.py`, only there.
- **`find_free_time`**: free periods (working hours Monday to Friday, 9 to 17 o'clock in
  `time_zone` or the person's zone) and per person the busy times, never titles, not
  even in errors (only codes); people as IDs (as in mentions), the asking person with
  `with_me` (default). Busy times are no content: events in a space with policy `none`
  also make busy. Refused where a guest reads along. It counts in the step's transaction
  under a key of its own for the person's runs (`long:freebusy-agent:<Principal>`, 30
  queries in 10 minutes, `freebusy.RUN_LIMIT`): all agents she asks together, separate
  from her own 60 queries, which her runs neither use up nor hold up. Not over `/mcp`.

Everything the tools show from events comes framed (`<untrusted source="calendar">`):
titles and texts often come from outside.

Over `/mcp` (M10 Task 20) tokens get the three reading tools without `find_free_time`,
with a narrower rule: no place, nothing as the person's own, private events always only
"busy", events she sees only as an attendee and mirrored calendars not at all
([`MCP.md`](MCP.md#calendars-read-only)).

#### Writing calendars (since M10)

Four tools (plan M10 Task 19, decision 20, I18; `agents/toolbox/
calendar_writing.py`, the checks in `calendar_write_checks.py`, the proposals in
`calendars/proposals.py`). What a call finds is what the reading tools show: a
calendar `list_calendars` names, an event `read_event` shows in full; another person's
private event the agent sees only as "busy" is never touched (`event.private`), and what
it does not see is unknown.

- **`propose_event`** (level 2): an event proposal to the asking person, without the
  run's rights at the calendar. Only she sees it: on the calendar page above the view
  and in her activity (reason `event_proposal`, author the agent). She accepts it (the
  event comes into being as hers, she organises it, with her rights at that moment: if
  she has left the space, 404 and the proposal stays open) or rejects it, each with the
  `version` read; open ones expire after 14 days. Only people and agents of the system
  are invited (at most 50).
- **`create_event`**, **`update_event`** (level 3): into the calendar of a space only if
  the space lets agents write directly (`agent_write_policy = direct`, else the hint to
  `propose_event`) and the run has `calendar.write` there; it then writes with the run's
  rights, also after a release. Into the person's **own** calendar (for writing only a
  calendar of her personal space) only in her direct message alone with the agent and
  always only after her release of exactly this call; only then does it write as her,
  with her rights restricted to exactly this space (`AgentSight.writer`). An event she is
  only invited to in a team calendar, or that she organises there, is not hers for this:
  it is written by the rule of its space or not at all. A linked calendar (`external`)
  is written by a tool only if `linked_writes.write_refusal` raises no objection (her
  link both ways, `ok`), else `calendar.read_only`; this also holds for
  `propose_event`. Here too only people and agents are invited;
  `update_event` with `attendees` replaces the invited people and agents and leaves
  addresses standing, at the row the scope names: with `scope=this` at a new override of
  the occurrence, with `following` at the part split off, as a change by a person
  creates it; if the occurrence already has an override, the call names it by its own ID
  (else 409 `event.occurrence_overridden`; module review M10c, A-5).
- **`invite_external`** (level 4, never looser than "Only after approval", even with
  `allow`): addresses only to her own event in a calendar synced both ways with Google
  (`DeliveryRepository.delivery`: `provider`, or `pending`, then Google invites them with
  the next sync; `not_sent` is refused); the release holds for event, version and
  addresses. Here too the run only lowers `copy_out`.
- **Audience**: title and text reach all attendees and the readers of the calendar.
  Every invited person must be allowed to read every space the run has read, on a change
  also those already invited, the organiser and, if it concerns the whole series or the
  following events, the attendees of its overrides; into a space the audience rule holds
  as for pages, into one's own calendar nothing from a draft.
- **Linked calendars** (`external`) are the data location `external`: if the run has
  read a space whose policy does not admit it, it writes nothing into them, and what it
  writes elsewhere does not go out as a mirror copy (`calendar_event.copy_out`) until a
  person changes the event. A run only lowers `copy_out`, never raises it; for a series
  this reaches all overrides and split parts, also those created later: a new override
  (also one an import creates) and the part that "this and following" splits off take
  `copy_out` of the row they come from (module review M10c, A-1). A person's change frees
  the rows she writes again.
- Every event a run creates (also an accepted proposal) carries the **AI mark**
  (`EventOut.by_agent`, "Made by an agent" in the event dialog; the run is only in
  `calendar_event.created_by_run_id`); for a private event only whoever sees it in full
  sees it. Overrides and split parts of such an event carry it along, whoever creates
  them (they hold the run's content; module review M10c, A-4). A change through
  `update_event` leaves none on the event: the run changes as the person or with the
  run's rights, in the outbox there is only `event_outbox.run_id`; the record is the
  release (where needed) and the run's log (decision R19-7).
- Without a personal mark a tool call runs without a savepoint of its own; a calendar
  write that needs its release asks in `writing.effect` before it writes anything.

#### Reading files (since M5 rest)

One reading tool of level 1 (plan `2026-12-18-m5-rest.md`, Task 5, decision 10;
`agents/toolbox/file_tools.py`, `wiki/file_reading.py`):

- **`search`** also finds files on pages whose conversion is done (a line
  `- file id=<file id> name=… page=… page_id=… space=…` with an excerpt). It searches the
  file's text (only the beginning the search index holds), never the file name; a file
  appears only where its page would appear (rights, drafts as for pages, the policy for
  the connection), never locked (`no_ai` on the file or its page). Names and titles
  stand in quotes, cut to 200 characters; the hits end before the result reaches the
  run's cut (8,000 characters), and a line says how many are not shown (only what is
  shown is noted). A search with only excluded words (`-word`) finds no file.
- **`read_attachment`** (`attachment_id` from a hit, `part` 1 to 34): the file's
  Markdown text, at most 200,000 characters, in parts like `read_drive_file` (each at
  most 7,000 characters, somewhat fewer at a line end, hence up to 34 parts, each
  retrievable; the head names file name and page, cut as in `search`, and the next
  part, and always fits the cut together with the part), framed as
  `<untrusted source="file">`. Readable only when the run could read the page
  (`PageReader.for_ai`) **and** AI may read the file (`ai_readable`: space not `none`,
  neither file nor page locked); otherwise the same answer as for an unknown id. A file
  without a finished conversion answers likewise, with its state ("The file is not
  converted (queued)"). In a `restricted` space it delivers the text like `read_page`;
  the run then ends before the next model call with `policy_blocked` if the connection
  may not receive it. That holds for a not converted file's state and the number of its
  parts too: it is noted as soon as the file is found (review M5 RA5-1).
- Noted like `read_page`: the space, the page (a draft as a draft) and the file
  (`Reads.attachments`, in the journal `read.attachments`, read again when resuming,
  also in `search_past_runs`). If the file or its page is later locked for AI, deleted
  or the page moved to the trash, the run ends before the next model call
  (`ReadRepository.now`), and earlier runs that read it are no longer a hit of
  `search_past_runs`.
- Also offered over `/mcp` ([`MCP.md`](MCP.md#tools)), by the rules of `read_page`.
  Proofs: `tests/test_agent_file_tools.py`,
  `tests/test_private_path_attachment_agents.py`, `tests/test_private_path_mcp_files.py`.

#### Reading Drive (since M11)

Three reading tools of level 1 (plan M11 Task 17, decisions 21 to 23;
`drive/agent_access.py` decides what a run knows of Drive and through which connection
it reads, `agents/toolbox/drive_tools.py`, `drive_search_tool.py`,
`drive_read_tool.py`):

- **`list_drive_links`** (exactly one of `ticket`, `page_id`, `space_id`; pages of 50
  with `after`): title, kind and type of the links, as they were attached. Google is not
  asked.
- **`search_drive`** (`query`, 1 to 200 characters): Google's full-text search below the
  linked folders the run knows, one Google page per request, at most 20 hits, each with
  `link_id` and `file_id` for `read_drive_file`. Individually linked files are not
  searched by Drive (as in the people's search).
- **`read_drive_file`** (`link_id`, optionally `file_id` of a file below a linked
  folder, `part` 1 to 34): the text of the file by the take-over's register (Google
  documents, spreadsheets, presentations, text, Markdown, CSV, HTML; a PDF or an Office
  file is `drive.conversion_unavailable`: attached to a page, it becomes text
  ([WIKI.md](WIKI.md#attachments-as-markdown-since-m5-rest)), which agents then
  read with `read_attachment`), at most 200,000
  characters in parts of about 7,000 (the run cuts a tool result at 8,000), each part
  read anew from Google. A file below a folder counts only if the folder now lies in its
  chain at Google (never by the stored walk).

What exists for a run is one rule: links the run's actor reads (member spaces in the
run's read scope, never admin rights; a draft only where it sees drafts; never from the
trash), in a space whose AI policy admits the run's data location (`none` never), and
that no lock reaches: neither that of the link nor that of its page nor that of a link
of the same file or of a folder of its chain anywhere. Everything else answers like an
unknown ID, also with the right ID; `read_ticket` and `read_page` never name Drive
links.

Reading goes through the space's connection if the link was attached through it and the
run has `drive.read` there; the space then counts as read (`reads.spaces`, as after a
page read), and the link's target as after reading it directly: the page as with
`read_page`, a draft as a draft (a file on a draft stays with its editors), the ticket
as with `read_ticket` (review M11 R17-1; also for a search hit, by the link it names).
Otherwise only through the **asking person's own connection**, and only where the run
works for her alone: in her direct message alone with the agent or in one of her own
automatic tasks (once, recurring, regular check), never in the run of an event rule and never in
another person's automatic task. What comes through it sets the personal mark
(`read.personal`) and notes her personal space and the link's space as hers
(`read.own_spaces`; a draft the link hangs on as a draft): the strictest policy counts
them, every write elsewhere waits for her release (in an automatic task in a channel the
answer there is held back too, `policy_blocked`).

`search_drive` sends words of the model outside: only if the policy of everything the
run has read admits the data location `external` (else `policy_blocked: …`, nothing
asked), and under the personal mark a search through a space's connection waits for
the person's release of exactly these words. `read_drive_file` sends no words and never
waits.

Both ask Google between two transactions (`agents/outside_step.py`, what it shares with
the external tools in `step_two_phase.py`): while Google answers, no transaction is
open. Reading can be repeated: if the worker dies before the answer is recorded, the
resumed run asks again; a recorded call is never repeated. A run asks Google at most
`HERD_DRIVE_MAX_READS_PER_RUN` times (default 30, per tool call that asked Google, not
per request to Google: a search makes several, review M11 R17-4); the next call answers
`drive.reads_exhausted: …`. Errors come as codes (`Refused: <Code>`, such as
`Refused: drive.file_not_found`), never with Google's text; a connection Google refuses
reports as for people (`drive_reconnect`). Titles, names and texts come framed
(`<untrusted source="drive">`). None of the three tools is available over `/mcp`.

#### Reading mail and the "from outside" mark (since M11)

Two reading tools of level 1 (plan M11 Task 18, decisions 19 and 20;
`mail/agent_access.py` decides which mailboxes exist for a run,
`agents/toolbox/mail_reading.py`):

- **`search_mail`** (`query`, 1 to 200 characters, optionally `mailbox_id`; without it
  the one opened mailbox, with several the answer names them and asks nothing): the
  mailbox's search (IMAP `TEXT` in the last year, Gmail as one phrase), at most 20 hits
  with `remote_id`, `message_id`, sender, date, subject.
- **`read_mail`** (`mailbox_id`, `remote_id`, `part`): head (also `message_id` and
  `reply_to`, for the reply of a draft), at most 50,000 characters of text in at most 12
  parts, attachments only with name, type and size, the reader's notes as codes
  (`agents/toolbox/mail_view.py`). The head is bounded: per field at most 10 addresses,
  then "+N more", names cut to 100 characters, at most 20 attachments, then "+N more",
  the whole head at most 3,000 characters. Only part 1 carries the full head, every
  further part a short head with mail and part. The parts are sized so that head, part
  and frame fit into the 8,000 characters of a tool result: the run never cuts off text
  that no part shows.

They exist only for the **asking person's own mailbox** that she opened for her agents
(`mailbox.ai_access`, in the profile, off by default), only in her direct message alone
with the agent or in her own automatic task (never in the run of an event rule, never in
another person's automatic task), as long as the AI policy of her personal space admits the
run's data location. **A team mailbox never exists for agents**; its mail reaches them
only as tickets and messages that were taken over. Everything else answers like an
unknown ID; the run of an event rule never sees her mailbox, not even alone with her
(`RunRef.event_rule`, `own_things.person_of`). What was read sets the personal mark
(`read.personal`), notes her personal space (`read.own_spaces`) and sets the "from
outside" mark. Even the answer of `search_mail` that lists her mailboxes (more than one
opened, none named) sets the personal mark and notes her personal space, in the log, so
that a resumed run keeps it. `search_mail` sends words of the model outside: only if
the policy of everything read admits the data location `external` (else
`policy_blocked: …`, nothing asked); `read_mail` sends none. Both ask the mail server
between two transactions like the Drive tools, at most `HERD_MAIL_MAX_READS_PER_RUN`
times per run (default 50, after that `mail.reads_exhausted: …`), every call against
the person's limit for her inbox (120 in ten minutes) and the mailbox's backoff; errors
as codes (`Refused: mail.…`). Text comes framed (`<untrusted source="mail">`), never
into a log, an outbox or a metric. Neither is available over `/mcp`.

**The "from outside" mark** (`agents/outside_mark.py`, `Reads.outside`, in the log
`read.outside`, restored on resuming): a stranger can write mail unasked. A run is
marked as soon as a ticket or a message with a mail origin (`mail_ref`), a message of
kind `mail` or a result of `search_mail`/`read_mail` comes into its context: through
`read_ticket` (ticket and parent ticket; a ticket from a mail names
`origin: an e-mail from outside`), `search` and `search_tickets`, `read_conversation`
(lines with `(from outside)`), the conversation window (such a message as "an e-mail
from outside"), the take-up in the thread of such a ticket, `search_past_runs` and the
answers of marked runs. If the intake of a team mailbox is on, such tickets come into
the space by themselves: every run that reads them is then marked
([`MAIL.md`](MAIL.md)). From then on **every writing tool, whatever its level**,
waits for the release (unless the agent is `autonomous`): what writes (effect `WRITE`, also of level 2 such as `create_ticket`,
`comment_ticket`, `set_ticket_status`, `update_memory`, `post_message`) or goes outside
(level 4, external tools) and is `allow` becomes `confirm` (the asking person, in an
automatic task its owner, releases every call; `toolbox/policy.watched(..., outside=True)`).
Proposals (effect `PROPOSE`, such as `propose_new_page`, `propose_page_change`,
`propose_event`) stay free, as does reading. Stricter than the run of an event rule,
which leaves level-2 writes free: this way no ticket and no comment launders a
stranger's words into content without a mark. The mark never fades within the run. The
price: in a space whose team mailbox creates tickets, almost every run that looks at
tickets is marked.

#### Drafting and sending mail (since M11)

Two tools (plan M11 Task 19, decisions 19, 20 and 22;
`agents/toolbox/mail_writing.py`, `mail_send_tool.py`; which mailboxes exist:
`mail/agent_access.AgentMail.sendable()`):

- **`draft_mail`** (level 2, `propose`; `mailbox_id`, `to`, `cc`, `subject`, `text`,
  optionally `in_reply_to` or `reply_to_ticket`): creates a draft as a person creates
  one (`mail_draft.run_id` names the run, the author is the agent), and sends nothing.
  The result names only the ID and version of the draft, never mailbox or address.
  Without `mailbox_id` and without `reply_to_ticket` it writes nothing and names the
  mailboxes the person may send from, only with ID and label (if her own is among them,
  that sets the personal mark); even with `draft_mail` set to "confirm" this call asks
  for no release, as it writes nothing (nor does a call whose mailbox or ticket is
  refused); a label that is the address, whole or cut, appears as "(no label)", never
  the address (the same rule as in the activity). Mailboxes are her **own**, on the
  terms of reading (opened for her agents, only where the run works for her alone), and
  **team mailboxes** in the run's write scope in which she has `mail.send` and whose
  space the AI policy admits; a team mailbox is subject to the leak rule and, under the
  personal mark, to her release. No reading tool takes these IDs: `search_mail` and
  `read_mail` answer for a team mailbox as for an unknown ID. `reply_to_ticket` (a
  ticket the run may read and that came from a mail) takes the mailbox from the
  ticket's oldest take-over and sets `In-Reply-To` and the reference; another mailbox
  named is `mail.mailbox_mismatch`, a ticket without a mail or without a mailbox
  `mail.no_origin`. At most 10 drafts per run (`mail.drafts_exhausted`).
- **`send_mail`** (level 4, `write`, never looser than "Only after approval": also with
  `allow` and in an automatic task, where the owner releases; `draft_id`): a draft that is
  not open is a tool error before any card (`mail.draft_not_open`). The release binds
  the draft at its `version` and the `route_version` of its mailbox: the card shows the
  person asked (and only her) sender, recipients, subject and the whole text of exactly
  this version (`mail/approval_view.for_draft`, `GET /api/approvals/{id}` as `mail`);
  others only the name of the tool. If the draft or the mailbox's server, password or
  access changes, the release is stale: the card shows none of it, offers only
  "Reject", and nothing is sent. For her own mailbox only its person may release, as
  long as she may connect mail; for a team mailbox only whoever has `mail.send` there as
  a member, never by admin power: an administrator outside the space does not see the
  mail and may not release (403 `approval.not_permitted`). If the draft replies to a
  mail, the card says so; if it comes from the take-over of a ticket the person reads,
  it names its key (`reply_ticket`), never the Message-ID. After the release sending
  begins like a person's (`mail/sending.py`: state `sending`, the mailbox's limits, one
  attempt counted) and is noted in the run's log as "outcome unknown" **before** the
  mail goes out; then it goes out over SMTP or Gmail with no transaction open. A worker
  lost meanwhile never sends a second time: the resumed run reads
  `mail.send_outcome_unknown` and tells the person, who can send it again herself in the
  mailbox. What the provider answers (sent, refused, unknown) is noted on the draft
  right after the call in a transaction of its own, with metric (counted after the
  commit) and audit, before the run is checked: even a cancelled run, one whose lease
  another worker took over, or one past its deadline leaves no draft in `sending`. If
  only this note runs into a database time limit (locked rows), the draft stays in
  `sending` and counts as "unknown" after two minutes; the model then also reads
  `mail.send_outcome_unknown` (the mail may have gone out, do not draft or send it
  again), never "nothing was kept, try again later". The release counts as "carried out"
  only once sending has begun; if the mailbox refuses the start (such as the daily
  limit) or the call ends before or at the release, it counts as "stale". At most
  `HERD_MAIL_MAX_SENDS_PER_RUN` sends per run (`mail.sends_exhausted`); every one begun
  counts, also one the mailbox then refuses. The audit `mail.sent` carries the system as
  the actor and names run and agent (`run_id`, `agent_id`, IDs only). Draft and sending
  in the person's own mailbox report `mail.changed` live to the view, only to her and
  only with IDs. `send_mail` is offered only to an agent at level 4.
  **Without a release** it goes only when all of this holds: the
  agent is `autonomous`, the mailbox has `agents_send` (her own one also `ai_access`), the agent
  itself wrote the draft for the same person and nobody changed it since, and each recipient has had
  fewer than three mails of agents within 24 hours. Otherwise the card comes as ever; a permission taken back meanwhile
  stops the mail even as sending begins. Such a mail
  carries `Auto-Submitted`, so other systems do not answer it by themselves.

Both send words of the model outside: only if the policy of everything read admits the
data location `external` (else `policy_blocked: …`; decision 22). Under the "from
outside" mark `draft_mail` stays free (a proposal), `send_mail` waits anyway. Neither is
available over `/mcp`. In the run view and in the result there are only IDs and codes,
in the log, outbox and metrics never content of the mail.

#### External tools (since M8)

Approved tools of external MCP servers ([`MCP.md`](MCP.md#external-mcp-servers)) appear
in the same list, after the catalog, with `external` (server ID and name, tool ID and
name, `usable`, `left_out`). The list has no pages but a fixed upper bound: it is a
document with the agent's version that `PUT` replaces as a whole, and pages would split
that. Shown are the 49 tools of the catalog, the approved external tools (at most 200
per organisation, see [`MCP.md`](MCP.md#external-mcp-servers)) and tools with an entry (at
most 100 per `PUT`); only these are read in SQL. Their name in the run and in the
entries is `ext_<tool ID, all 32 hex characters>_<name>` (at most 64 characters, the ID
is never shortened; characters a model may not use become `_`). So every name stands
for exactly one tool, however a server names its tools (review M8 1, finding 1: until
then it was only the first 12 hex characters, for a UUIDv7 the millisecond in which a
fetch creates all tools of a server). On the update every entry under an old name that
stood for exactly one tool gets a twin under the new one; an old name that stood for two
tools gives neither anything any more (both appear without an entry). A run whose
journal still carries old names is continued with the new ones; an open release under
an old name becomes `approval_stale` on continuing, and the model can ask again.

- **Only with an entry.** An external tool has the preset `block`: an agent gets it only
  with an entry (`allow` or `confirm`), and even then at most what its level allows. A
  tool rated `read` is level 2, one rated `write` level 4 and **never looser than
  `confirm`**: even with `allow` every call waits for the asking person's release.
- **Only usable ones.** Listed and offered are only tools that are approved, unchanged
  (fingerprint as approved), still listed and on a server that is switched on. An entry
  for a tool that no longer is (blocked, changed, server off) stays listed with
  `usable: false` and effectively `block`. An `ext_…` name that is no tool of the
  organisation is 422 `agent.tool_unknown`. Every call judges the tool as it is now: if
  the admin re-rates it to `write` during a run, already the next call needs level 4 and
  the release (else the run ends with `rights_revoked`; review M8 1, finding 6).
- **At most 100,000 characters together** (review M8 2, finding G5;
  `toolbox/external_bound.py`): name, description and argument schema of all external
  tools a run of the agent would get go along with every model call. If together they
  are more, the run takes them in name order (`ext_<tool ID>`, a UUIDv7: in the order in
  which they were first listed), each as long as the sum stays within the limit; one
  that no longer fits is left out, smaller ones after it may still fit. The same tools
  and entries give the same selection in every step, after every continuation and when
  replaying from the journal. The agent's tool list shows a tool left out with
  `external.left_out: true` ("Not in the model call" with an explanation); the metric
  `herd_external_tool_definitions_left_out_total` counts them without names.
- **Description** for the model: tool, server, whether it reads or acts outside; the
  server's description follows framed as untrusted and cut to 1,000 characters, likewise
  framed and cut what it says about the arguments (`mcp_tool_arguments`). Arguments:
  only the structure of the stored input schema, never a word of the server; they are
  checked by the server. A tool whose schema cannot be offered this way
  (`schema_problem`) is not usable ([`MCP.md`](MCP.md#external-mcp-servers); review M8 1,
  finding 2).
- **At most `HERD_MCP_MAX_CALLS_PER_RUN` calls per run** (default 20, since Task 13 of
  M8). Counted are the calls sent (their first entry in the journal, by its field
  `sent`, never by the text: a server that answers exactly the placeholder does not
  count twice; entries from before this field count by the placeholder); what the
  policy, a release or missing access held back does not count. The next call is not
  sent, the model reads `external_tool_limit: …` and can carry on without the tool.
  External calls cost no model tokens; no daily budget counts them, this limit bounds
  them.

Whether agents may write pages directly in a space is set by whoever manages the space:
settings → "How agents change pages" (`agent_write_policy`: `propose`, the default, or
`direct`).

Every tool goes through the same services as a human (`router → service →
repository`), with the run's actor: the asking person's rights, limited to the agent's
role and the read and write scope of the place, with policy and `no_ai`. What an agent
writes names it as the author (`agent:<id>`) and the run (`run_id`). A refused write
attempt rolls everything back and reports only the code to the model.

### The audience rule: who reads along

A run reads at most what the asking person may, and of that only spaces the agent is a
member of, and open spaces. Added to this is the **audience of the place** where it
answers: it reads only what everyone who will see its answer may read, and it writes
only where its task lies.

| Place | reads (∩ person ∩ agent) | writes |
|---|---|---|
| the person's direct message alone with the agent | everything | where person and agent may both write |
| direct message with several people (*) | spaces all participants read | exactly these spaces |
| channel, page or ticket discussion in space S | S and the open spaces (no open ones if S has a guest) | only S |

(*) Built, but today with no way there: an agent is only in direct messages with
exactly one person (else 422 `dm.agent_pair_only`), and the participants of a direct
message never change.

A run reads **drafts** only in the direct message alone with the agent. At every other
place it sees pages like a viewer of the space: only published ones, even if the asking
person and the agent may edit pages there. For the channel or thread is read by all
members of the space, drafts only by whoever has `page.edit`. This holds for
`read_page`, `search`, `list_tree`, `list_versions` and the diff of `update_page`
(content, title and excerpts): a draft answers there like an unknown page. Technically
this is `ReadScope.drafts` on the run's actor, which `core/access.sees_drafts` and
`draft_space_ids` evaluate. An agent that **works on its own** sees no drafts either in a run
an automatic task started, also in the direct message: otherwise one draft in a listing would
keep it from writing anything others read.

**A draft read stays with its editors.** If a run has read a draft from space X (alone
with the person: `read_page`, a hit of `search`, a title in `list_tree`, a hit of
`search_past_runs`, a memory page in draft), it remembers this (`Reads.drafts`; in the
journal under `read.drafts`, so that a continued run knows it again; even if the draft
has been published since). A run in the thread of a draft page begins with this mark.
As long as it stands, every tool whose effect others than the editors of X could read
answers with a tool error ("Not allowed: you have read a draft …") that the model sees:

| Tool | after a draft from X |
|---|---|
| `search`, `read_page`, `read_attachment`, `read_ticket`, `list_boards`, `read_board`, `list_tree`, `list_versions`, `search_tickets`, `list_calendars`, `list_events`, `read_event`, `find_free_time`, `list_drive_links`, `search_drive`, `read_drive_file`, `search_mail`, `read_mail`, `read_conversation`, `search_past_runs`, `load_skill` | read, no check |
| `ask_user`, `submit_result`, the answer | allowed (own conversation) |
| `post_message` | allowed into the own conversation, refused into a channel |
| `propose_page_change` | allowed for a page of X, else refused |
| `propose_new_page` | a new page in X allowed (since M9; a proposal is read only by the editors of X), else refused |
| `update_page` | allowed on a draft of X, else refused |
| `comment_ticket`, `set_ticket_status`, `create_ticket`, `link_ticket_page`, `assign_ticket` | refused |
| `create_document`, `create_spreadsheet` | on a draft of X, or in the asking person's own space alone with her, allowed, else refused |
| `propose_skill`, `update_memory` | refused |
| `propose_event`, `create_event`, `update_event`, `invite_external` | refused |
| `draft_mail`, `send_mail` | refused (others read a mail; also in one's own mailbox) |

The run's own conversation is exempt because its audience reads the answer anyway: the
person alone (she was allowed to read the draft) or the thread of a draft in X (which
only the editors of X read). In the run view the result of a tool call that read a draft
is seen, besides the asking person, only by whoever may edit pages in its space.

**What came through one's own connector stays with the person** (since M8). If an
external tool delivers a result through the asking person's personal connector (server
with `connector_scope` `personal`), the run carries the personal mark
(`Reads.personal`, in the journal under `read.personal`). Since review M8 2 (finding G2)
a write under the mark is no longer refused: every writing tool of the table (a channel,
a ticket and its fields, a page, a proposal, a memory page, a skill or skill proposal, a
handover, also `post_message` into the own conversation where others read along) waits
for the **release of the asking person**, which shows exactly the content that would be
written (the release card carries `personal: true`, its details are shown openly; in the
run of an automatic task, an event rule's included, the owner releases). If she releases, exactly this
call runs, and what is written this way is not marked: she decided to publish it. If she
rejects, the model sees the rejection. The **only** place a marked run writes to without
a release is its own conversation alone with her (her direct message with the agent);
what stands there is marked (`personal`). Every other place waits for her release, also
her personal space and a team space of which she is the only member today, and also the
agent's memory (review M8 4, findings K1 and K2; the exception from review M8 3, finding
H7, is withdrawn): what stands there carries no mark, a team space can get members
later, and a memory is read by every later run of the agent (also that of an automatic task
or one after "Start afresh") without a mark. So nothing she has not released stands
anywhere without a mark. Held back remain the run's own answer and `ask_user` where
others read along (channel, thread of a page or a ticket, direct message with several):
the run then ends with `policy_blocked` instead of its answer (`personal_connector`, in
the stop event and in the conversation's notice, `system.stop_detail`: the person reads
there that it answers her in her direct message alone with the agent and puts before her
what it wants to write elsewhere from there). External calls follow the rule below
(release per call, likewise to another server). The draft mark keeps refusing, also
under the personal mark. She is asked only when nothing else refuses the call (review
M8 3, finding H3): the draft mark, a leak into another space, a space closed to AI and
the tool's own refusals (such as an unknown parent ticket or memory from the direct
message into a shared space) come first; the release is requested immediately before the
write (`writing.effect`). So she is never asked for something that would be refused
anyway.

The mark follows the content and is stored, never only in a worker's memory (review M8
2, finding G1; `agents/personal_mark.py`):

- **Personal content** is a result of one's own connector, her own events from a
  calendar tool (since M10, see "Reading calendars"; the whole result, not line by
  line) and every message a marked run writes (answer, `post_message` into the own
  conversation, question): it carries `message.personal` (in the API `personal: true`).
  Such messages exist only in the direct message alone with the agent.
- **A run is marked** as soon as personal content comes into its context, and this
  moment is in the journal at once: the result of one's own connector
  (`read.personal`), a marked message in the history window it gets at the start (a
  journal event `mark` of its own before the first model call; the model learns in its
  instructions that the history contains personal content it did not read itself in this
  run), a hit of `search_past_runs` from a marked run (words as well as tool results;
  only to be found alone with the agent, never in the channel or thread) and a marked
  message that `read_conversation` returns (both with `read.personal` on the call, the
  line begins with `(personal)`). Continuing after the loss of the worker, after a
  question or a release reads the mark from the journal.
- **What the model learns**: a run that its history marks gets in its instructions that
  earlier messages are personal and that it has read nothing of the kind itself in this
  run, unless a tool result says so; what it wants to write elsewhere waits for her
  release of exactly this text. Whoever may call `read_conversation` or
  `search_past_runs` also learns in its instructions what a line beginning with
  `(personal)` means: something read through the person's own access, only for her, and
  what it writes elsewhere after that waits for her release (review M8 3, finding H4). A
  refused attempt at a question or answer names the reason ("others read along here").
- **What the person sees**: in her direct message a marked message carries the badge
  "Personal"; a click explains what it means and when the agent asks beforehand. The
  release card under the mark says that exactly the content shown is written, can be read
  by others now or later and is no longer marked afterwards, and shows it in full and
  expanded: all details of the call and, for a page change, the whole comparison,
  without a button to open it (review M8 3, finding H5). What cannot be shown in full
  this way (a comparison beyond `HERD_DIFF_MAX_LINES`) she cannot release: the call is
  refused before a card comes into being (the model reads
  `Refused (personal_release.too_large)`, the run view tells her in words), and a release
  already requested that has meanwhile become too large (the limit was lowered) can only
  be rejected (409 `approval.not_shown_in_full`). If a tool on `confirm` asks in a marked
  run, its card is always personal, even if the call would currently be refused (a
  missing ticket, a missing right): that can change until she decides. Only a message
  into her direct message alone with the agent gets the ordinary card (review M8 5,
  finding L2; replaces review M8 4, finding K5). If the tool is a reading one (such as
  `read_ticket`), the personal card says instead that the agent would like to read under
  her personal mark, that nothing is written and that what is read stays under the mark
  (`reads` on the release; not for `ask_user` and `submit_result`, which write a message
  when released, review M8 6, finding M1). A release that requires the mark but was not
  requested as a personal one counts as stale (`approval_stale`): the model must ask
  again.
- **It ends** when no personal content is in the context: a run whose history window
  and tool results contain nothing marked begins and stays without a mark. Because every
  answer of a marked run is marked itself, the mark lasts in an ongoing direct message as
  long as marked answers are in the history window (24,000 characters, the newest
  first). This is intended: nothing removes the mark again by itself (no heuristic). The
  way out is her explicit decision (review M8 3, finding H2).
- **"Start afresh"**: in her direct message alone with the agent (one person, one agent)
  "Start afresh" is at the top of the conversation. After a confirmation question that
  says what it does, it sets a cut (`conversation.fresh_start_at`): runs after it get
  nothing from before the cut, neither in the history window nor through
  `read_conversation` (also no thread under a message from before), and
  `search_past_runs` finds nothing there from runs that came into being before the cut,
  in whichever conversation (review M8 4, finding K3). What remains is the agent's
  memory: it is in every run, and under the mark only what she has released becomes
  memory (see above). Without anything marked in the context the runs begin without a
  mark. Open runs of the conversation (queued, running, waiting for a release or an
  answer; not those of an automatic task) are cancelled, each with its notice in the
  conversation, so that none that began or was asked before the cut answers after it.
  The cut comes from the database clock and never lies before a message or a run the
  conversation already has; "Start afresh" and a message of the person sent at the same
  time wait for each other on the conversation's row (`FOR NO KEY UPDATE` against
  `FOR SHARE`). If the message came first, its run is cancelled with a notice; if it
  comes afterwards, it lies behind the cut (even if the API node's clock is slow), and
  its run reads it. Likewise the run an ending run queues for her message from its
  waiting time: it holds the row like her message and is cancelled; if "Start afresh"
  came first, it waits for the ending run and answers 409 `conflict.retry`; the
  interface then sends it again by itself (like every request with this code), and that
  cancels it (review M8 5, finding L4). None ends silently (review M8 4, finding K4).
  The messages before stay as they are, marked ones too, and she still sees them; in the
  conversation a line "Started afresh on …" shows where the cut lies. The badge
  "Personal" and the release card under the mark name this way; the confirmation
  question says exactly what the cut cuts off and that released memory stays. Earlier
  marked runs stay marked (elsewhere, such as in a channel, `search_past_runs` never
  finds them anyway). API: `POST /api/conversations/{id}/fresh-start` with
  `{"version": n}` (the conversation's version read) → the conversation with
  `fresh_start_at` and a new version. Whoever does not see the conversation gets 404
  `conversation.not_found`; in every other conversation (channel, thread, direct message
  with several people or with one person) 403 `conversation.not_alone_with_agent`; an
  outdated version 409 `conversation.version_conflict`. Audit `conversation.fresh_start`
  with the number of cancelled runs (`cancelled_runs`), never content. There is no live
  event for it: other tabs of the same person show the line after the next load.
- **A marked run belongs to the asking person** (review M8 3, finding H1): in the run
  view (`/api/runs/{id}/events`) every other person (the responsible one, whoever has
  `agent.manage`, an admin) sees **every** event of a run that carries the mark
  redacted, from the first on, not only from the mark, whichever spaces it came from:
  tool name, source and duration remain, text and details do not. Likewise a result of
  `search_past_runs` with a hit from a marked run is hers alone (`asker_only`), and the
  searching run is thereby marked itself. A preview that changes nothing (`update_page`
  without a token) runs under the mark without a release, but never as a released call:
  it writes nothing (a write without a release is refused by `effect` with "Not without
  the person's release"), and only she sees its output.
- **Who reads marked messages**: whoever reads the direct message, that is the person.
  The message search finds only messages of people anyway, the run view shows others
  neither the model's words nor results without a space, `/mcp` has no tool that reads
  messages or runs, and an admin's inspection of the direct message shows a marked
  message with place, author and mark, but without text.

Results through a shared connector, errors and a call with an unknown outcome set no
mark. Writing external tools are checked neither by this mark nor by the draft mark:
they always wait for the asking person's release of exactly these arguments. With the
mark this also holds for every **reading** external tool of a server the run does not
use through this person's own connector (shared connector or none): its arguments leave
the system and can carry what only she may read; she releases exactly these arguments
(in runs of automatic tasks, event rules included, the owner). Review M8 1, finding 3.

Examples:

- Anna asks Hilda in a direct message between the two of them. Hilda reads Anna's team
  space "Vertrieb" if she is a member there, and can propose in "Vertrieb".
- Anna mentions Hilda in the channel of "Marketing". Hilda reads only "Marketing" and
  the open spaces, not "Vertrieb", even if Anna and Hilda are both there: in the channel
  people read along who do not see "Vertrieb".
- If a guest is a member of "Marketing", Hilda does not read any open spaces there
  either (guests do not read open spaces).
- If Hilda has read "Vertrieb" in a run (also through her memory there), she writes
  nothing in this run into a space whose audience does not see "Vertrieb": no proposal,
  no comment, no memory there (answer "Not allowed: what you have read in this run …").

This is determined anew before every model and tool call; whoever loses rights or
`ai.use` ends the run (`rights_revoked`), as does a paused agent or a deactivated
responsible person. Admins are not exempt: if an admin asks an agent, the run reads with
the agent's roles, not with the admin right. The one rights check (`core/access.py`)
applies read and write scope to every actor without knowing agents (`agents/scope.py`
computes them).

### One open run per thread

At most one run is open per "lane" (in the queue, running or waiting). In a channel the
lane is the thread of the mentioning message (a mention at the top level begins its own
thread), in a direct message the conversation, in a page discussion the page, in a
ticket discussion the ticket (assignment, handover and mentions there share the lane).
A run waiting for a release in a channel thread therefore holds only this thread. The
database ensures this with unique partial indexes over
`COALESCE(lane_id, conversation_id)` (per lane one running and one active run, one in the
queue per lane and agent: the run after a handover stands behind the handing-over one;
if that one is queued again after a release, the handed-over run is kept and follows
it). In a channel `run.lane_id` is the root of the thread; mentions in other threads of
the same channel run at the same time (each up to the connection's `max_concurrency`).
An advisory lock is not needed for this (the indexes hold across workers and crashes);
only claiming runs serialises on one lock per transaction.

### Personal agents (administration)

A personal agent belongs to a person (`owner_user_id`).

- **Right** `agent.create_personal`: derived like `ai.use`, never stored: whoever has
  `ai.use`, as long as the organisation allows personal agents. `/api/auth/me` names it
  in `permissions`.
- **Switch**: `PUT /api/ai/assignments/personal-agents` (`ai.manage`, body
  `{"enabled": false, "version": n}` with the version from `GET /api/ai/assignments`,
  which also protects the default and group assignment; 409 on an outdated version;
  audit `ai_assignment.personal_agents_set`). `GET /api/ai/assignments` names the state
  in `personal_agents` (preset: on). Off: nobody creates new ones, and existing personal
  agents no longer answer (`agent.personal_disabled`).
- **Creating**: `POST /api/agents` with `{"name": …, "personal": true}`. Without
  `ai.use` 404 `agent.not_found`; with `ai.use` but switched off, 403
  `agent.personal_disabled`. Connection and model are the person's (her assignment); if
  given, they must be these (422 `ai.connection_not_found`, `ai.model_unknown`). The
  owner herself is responsible (another person: 422 `agent.responsible_invalid`). It starts at level 2; only its
  owner gives it level 3 or 4 or sets `autonomous` (anyone else 403 `agent.level_denied`), an
  admin may only lower the one and switch off the other. Nor may an admin loosen a tool setting
  of hers, or change the instructions or skills of such an agent, before taking that back. At most
  `HERD_AI_PERSONAL_AGENTS_MAX` (default 5, 0 to 100) per person (409
  `agent.personal_limit`; counted under a lock per person, two simultaneous creations do
  not exceed the limit).
- **Spaces**: from its creation the agent is a member (`editor`) of its owner's personal
  space and only there. Every attempt to add it to another space fails with 422
  `agent.personal_space_only`, also for admins and the owner; whoever may not see the
  agent gets 404 `agent.not_found`.
- **Managing**: the owner (with `ai.use`) reads, changes, pauses and deletes her agents
  (deleting only when unused, else 409 `agent.in_use`) and sets their tool grants,
  through the same endpoints as `agent.manage`, with `version` (409). Every change takes
  connection and model anew from her assignment. A run takes the owner's connection and
  model as her assignment is at the start of the run: if an admin changes her assignment
  (personal, through a group or the default), the same transaction writes her new
  connection and her new model to her personal agents; already the next run works with
  them (a running run keeps its own). So `max_concurrency` counts at the connection the
  agent really uses, and the old connection can be deleted as soon as nobody else uses
  it. If she no longer has AI, what was stays stored, and no run starts
  (`ai.unavailable`).
- **Talking**: only the owner reaches it: direct message, profile, directory and
  mentions hide it from everyone else, also from admins (404 `agent.not_found`). Runs
  therefore always ask as the owner, her rights apply, the usage is booked to her. A run
  for someone else (later triggers) does not start (`agent.not_found`) or ends before the
  first call (`rights_revoked`).
- **End**: if the owner loses `ai.use` (`ai.unavailable`), is deactivated
  (`agent.responsible_inactive`) or the organisation switches personal agents off
  (`agent.personal_disabled`), no run starts any more, and a running one ends with
  `rights_revoked`. People are not deleted, only deactivated; a personal agent then
  remains, but unusable.
- **Admins** see in the administration (`GET /api/agents`, `GET /api/agents/{id}`,
  `GET /api/agents/{id}/runs`) every agent with its instructions ("admins may see
  everything"); that they were shown another person's personal agent is in the audit log
  (`agent.admin_access`, once per admin, agent and UTC day).

### Managing automations (since M7)

**Who sees an automatic task:** whoever has `agent.manage`, all of the organisation;
otherwise only with `ai.use`, and then one's own, those of the agents one is responsible
for, and those with a place in a space one manages (`space.manage`). The same rule
(`automations/sight.py`) applies to the API, the live events and the activities about an
automatic task. What one does not see answers like an unknown ID (404).

**What one reads of it:** the task, the name of the channel and the number of the ticket
only whoever owns it, and whoever may read its place now (channel or ticket by the rules
of the conversation; a direct message only its person). Everyone else who sees it (such
as the agent's responsible person outside the space, or `agent.manage`) gets these fields
empty and `redacted: true`, in the view and in the lists; the interface says so in words.
Whoever reads the place only with an admin right reads it in full and is noted
(`space.admin_access`, as when reading the space).

| Action | who |
|---|---|
| create | whoever has `ai.use`, reaches the agent and may write at the place; in the channel and on the ticket the agent must be a member of the space; event rules only whoever manages the space, or in her own direct message whoever reads the watched space (the agent must read it too); personal agents only their owner, in her direct message or her personal space |
| change, run now | only the owner (whoever changes is responsible for the task), as long as she could create the automatic task herself |
| pause, resume, delete | the owner, those who manage the space of its place, `agent.manage` |
| take over | whoever sees it and could create it herself (an event rule at a channel or ticket therefore only whoever manages the space) |
| view, log | whoever sees it |

Whoever sees it but may not take the action (such as the agent's responsible person)
gets 403 `automation.not_allowed`; the interface offers only what the answer names in
`abilities`. Resuming works only as long as the owner could carry out the automatic task
again; otherwise only taking it over remains.

**Upper bound:** at most `HERD_AI_AUTOMATIONS_MAX` (default 20, 0 to 1,000) active or
paused automatic tasks per owner; done and deleted ones do not count. The limit also applies
when a done one-off automatic task gets a new point in time (it is then active again) and on
taking over (409 `automation.limit`). Whoever only reads in the space but has `ai.use`
and reaches the agent can put automatic tasks up to this limit into every channel the agent
is a member of; those who manage the space see, pause and delete them.
**Budgets** limit the usage per day for the organisation, a person or an agent
([`AI.md`](AI.md#budgets-apiaibudgets-aimanage)); automatic tasks have no budget of their
own, their usage counts for their owner and their agent.

### Managing skills (`/api/skills`)

A skill is an instruction in the SKILL.md format (agentskills.io): a YAML head between
two `---` lines with `name` (1 to 64 characters: lower-case letters, digits, single
hyphens, not at the edge) and `description` (1 to 1,024 characters), then the
instructions in Markdown (at most 50,000 characters). **A skill is text: nothing in it
is ever executed**, no scripts either (in v1 there is no tool that executes code). In
its context an agent sees only name and description of its skills; it fetches the text
with `load_skill`.

- **Scope:** organisation-wide or assigned to a space; the name is unique per
  organisation and scope (409 `skill.name_taken`, archived ones included).
- **Rights:** skills exist only for people with `ai.use` or `skill.manage`; for everyone
  else every skill path answers 404 `skill.not_found` as for an unknown ID, checked
  before path, query and body of the request (even a malformed request names them no
  field; the proposals by ID answer `skill_proposal.not_found`). Organisation-wide skills
  are read by everyone with `ai.use`, skills of a space by everyone who reads the space.
  Organisation-wide skills are managed by whoever has `skill.manage` (admins), skills of
  a space by the space's moderators (`page.moderate`) or `skill.manage`; whoever sees a
  skill but may not manage it gets 403 `auth.permission_denied`.
- `GET /api/skills` (by name, filters `space_id`, `org_wide`, `state`, `q` for part of
  the name; paged), `POST /api/skills`, `GET/PATCH /api/skills/{id}`,
  `POST /api/skills/{id}/archive` and `/unarchive` (no deleting; 409
  `skill.state_conflict`). Writing with `version` (409 `skill.version_conflict`); input
  422 `skill.name_invalid`, `skill.description_invalid`, `skill.content_invalid`.
- **Versions:** every change of description or text is a version (the first on
  creation; renaming is not). `GET /api/skills/{id}/versions`, `GET …/versions/{n}`,
  `POST …/versions/{n}/restore` (a new version with the old state; 404
  `skill.version_not_found`).
- **Export and import:** `GET /api/skills/{id}/export` delivers the SKILL.md.
  `POST /api/skills/import` (optionally `?space_id=`) takes a SKILL.md or a ZIP with one
  or more skill folders (one `SKILL.md` per folder, whose `name` equals the folder name;
  at most four path parts deep, 100 skills, 10 MB). The head is checked strictly (only
  the fields of the format; `license`, `compatibility`, `metadata` and `allowed-tools`
  are accepted but not taken over and reported as `ignored_fields`). The ZIP is read as
  in the wiki import (limits for entries, unpacked size, no path tricks, no zip64).
  Other files of a folder are not taken over (`file_unsupported`): a skill here consists
  only of its SKILL.md. The answer names per skill what was created and why not
  (`exists`, `duplicate`, `name_mismatch`, `frontmatter_invalid`, `too_large`, …).
- **Agents:** `GET/PUT /api/agents/{id}/skills` (`agent.manage`) shows and replaces an
  agent's skills (at most 50, with the agent's `version`). Assignable are
  organisation-wide skills and skills of a space the agent reads (422
  `agent.skill_not_assignable`); two skills of the same name 422
  `agent.skill_names_clash`. Whether a run may use a skill is decided on use: assigned,
  active, organisation-wide or in a space the run reads (rights of the person, of the
  agent and audience of the place), and the AI policy of this space admits the run's
  connection. If an agent leaves a space, the assignment stays but has no effect
  (`available: false`).
- Audit: `skill.created`, `skill.updated`, `skill.restored`, `skill.archived`,
  `skill.unarchived`, `skill.imported`, `agent.skills_changed`, with names, lengths and
  numbers, never with description or text.

#### Skills in a run

`backend/app/modules/agents/toolbox/skill_tools.py`, `agents/briefing.py`.

- **In the context**, after the agent's instructions, are name and description of the
  skills the run may use (rule above), by name, at most 25, each description cut to 300
  characters, framed like a tool result; if there are more, a line says how many are
  missing. The text of a skill is never in the context. On every resumption the list is
  determined anew.
- **`load_skill(name, part)`** (level 1, reading) delivers the text, framed like every
  tool result; the skill's space is the source of the result (policy and rights before
  every further model call, run view, `search_past_runs`), organisation-wide skills have
  none. What the run may not use is "not found".
- **Parts instead of a longer cut**: a result is cut in the prompt at 8,000 characters;
  a skill has up to 50,000. Instead of giving skills a larger cut (a skill would then
  take a lot of room from every further call), the text comes in parts of at most 7,000
  characters, cut at a line end where possible; every part but the last ends with
  `[part n of m: call load_skill with part=n+1 for the rest]`, so the cut is visible and
  the rest one call away.
- A skill is the organisation's instruction, but data for the run: it cannot unlock a
  tool, change a level or release anything; the host decides that before every call
  (tested with a skill that claims exactly that).

#### Skill library (`/api/skill-library`)

The library is in the image (`backend/app/skill_library/`: `manifest.yaml`, per
skill an English `SKILL.md` and its German translation `SKILL.de.md`, `LICENSE`, `NOTICE`). Its texts are selected and adapted skills
from `anthropics/knowledge-work-plugins` (Apache-2.0, a fixed commit; every file names at
its end source, commit, path and that it was modified, a German one also that it was
translated). The library is read once per
process and never written.

- **Reading** `GET /api/skill-library?space_id=&category=` (by name, paged) and
  `GET /api/skill-library/{name}` (with text, source and licence): whoever manages the
  skills of the target (organisation-wide `skill.manage`, a space `page.moderate` there
  with AI). Per entry its state against the target's skills, compared when read, stored
  nowhere: `available` (no skill of this name), `adopted` (an active one with the
  library's description and text), `differs` (an active one with another text),
  `archived` (an archived one). `language` (`en` or `de`, English unless named) picks
  description and text; an adopted skill counts as unchanged in either language, and
  `skill_language` names the one it holds. An unknown name is 404 `skill_library.not_found`.
- **Adopting** `POST /api/skill-library/adopt` (`names` 1–40, `space_id` or none, `language`): each
  skill an ordinary creation by the person (author her, version 1, audit
  `skill.created`), one savepoint per skill; a name the target already has is **never
  overwritten** (`skipped` with `exists` or `archived`), an unknown one with `unknown`.
  In addition one audit `skill.library_adopted` (target, names, number skipped). Nothing
  is assigned.
- **Bringing up to the library's state** `POST /api/skill-library/{name}/refresh`
  (`skill_id`, `version`, `language`): description and text of the skill become the
  library's in that language, also to change the language, as a
  new version (409 `skill.version_conflict` for an old version, 422
  `skill_library.name_mismatch` for a skill of another name; audit `skill.updated`).
- Without `ai.use` and `skill.manage` all four routes answer 404 `skill.not_found` like
  every skill route, also to a malformed request; a space one cannot read 404
  `space.not_found`; a moderator reads the library for her space, not organisation-wide
  (403).
- An adopted skill is as untrusted as any other: framed as `<untrusted …>`, it gives no
  rights and no tools.

#### Skill proposals (`propose_skill`, `/api/skill-proposals`)

`backend/app/modules/skills/proposals.py` (rules), `proposal_decisions.py` (accepting,
rejecting), `sight.py` (who sees what), tool in `agents/toolbox/skill_tools.py`.

- **`propose_skill(kind, name, space_id, description, content, reason)`** (level 2,
  proposing): `kind=change` for one of the skills the run may use (by its name in the
  list), `kind=new` for a new skill in `space_id` (without: organisation-wide). A
  proposal in a space needs `page.edit` there for the run (so only within its write
  scope) and only what the space's audience may see (as for every writing tool); an
  organisation-wide proposal only what comes from open spaces (everyone with AI reads it
  later). Effect and journal entry in one transaction (replay writes nothing twice).
  Errors: "not found", `skill.name_taken`, `skill.name_invalid`,
  `skill.description_invalid`, `skill.content_invalid`, `skill_proposal.no_change`,
  `skill_proposal.skill_archived`, `skill_proposal.invalid_reason`.
- **Table `skill_proposal`**: kind (`change|new`), space (empty: organisation-wide),
  skill (for `new` only after accepting), name (only `new`), `base_number` (newest
  version of the skill at the proposal, only `change`), description, text, reason
  (≤ 300), author (principal) with `run_id`, state `open|accepted|rejected`, decided by,
  when, reason for rejection, the skill version created, `version`.
- **Seeing**: whoever may decide it (`skill.manage`; for a space also `page.moderate`
  there, with `ai.use`) and its author, as long as it may read the space; without
  `ai.use` and `skill.manage` nobody. Everything else answers 404
  `skill_proposal.not_found` like an unknown ID (the list without AI: 404
  `skill.not_found`).
- **Endpoints**: `GET /api/skill-proposals?space_id=&org_wide=&state=&limit=&cursor=`
  (newest first, `space_id` of an unreadable space: 404 `space.not_found`),
  `GET /api/skill-proposals/{id}` (with `proposed`, for `change` the skill now as
  `current` with `version` and `number` and `outdated`), `POST …/accept`
  `{version, description?, content?, skill_version?}`, `POST …/reject`
  `{version, reason?}`. Deciding: 403 without the right (a run never decides), 409
  `skill_proposal.not_open`, `skill_proposal.version_conflict`.
- **Base**: if the skill has a newer version since the proposal, `accept` answers 409
  `skill_proposal.base_outdated` with `details = {skill_version, current:
  {description, content}, proposed: {description, content}}` and writes nothing. The
  moderator accepts again, with `skill_version` and, where wanted, the final text; if
  the skill has changed again meanwhile, 409 again.
- **Accepting** creates the skill version through the skill services (audit as there):
  with the agent as author if the text stays as proposed, otherwise with the moderator
  (as for page proposals); a new skill comes into being in the proposal's space. An
  archived skill accepts nothing (409 `skill_proposal.skill_archived`), a name taken
  meanwhile 409 `skill.name_taken`.
- **Activity** (reason `skill_proposal`, bound to the proposal: `skill_proposal`
  `{id, space_id}` in `/api/activity`, no conversation): on the proposal for the space's
  moderators by membership, or for owners and admins for organisation-wide ones; on the
  decision for an author that is a person. It stays only as long as the person sees the
  proposal (the same rule; whoever loses moderation loses the entry).
- **Live**: `skill_proposal.changed` with `proposal_id`, per person (whoever may decide,
  the author), on every event. Events `skill_proposal.created|accepted|rejected` carry
  only IDs.

**Page proposals** (`modules/proposals`): visible to everyone who may edit pages in the
space (`page.edit`, stricter than reading: a proposal shows unpublished content and
earlier states), and to the author; deciding with `page.moderate`. The rule on
accepting: if the page still equals the state the proposal is based on (content
compared, not the number), it is taken over; else 409 `proposal.base_outdated` with a
three-way merge, and the moderator confirms the merged text explicitly. Endpoints and
codes in [`WIKI.md`](WIKI.md#proposals-since-m6).

### Memory (details)

`backend/app/modules/agents/memory.py` (rules), `memory_repository.py`, tool in
`agents/toolbox/memory_tools.py`, context through `agents/briefing.py`.

- **An ordinary wiki page per agent and space** under `_agenten/<agent>/gedaechtnis`
  (title "Gedächtnis", above it the folders "Agenten" with the slug `_agenten` and the
  agent's name). It has the space's rights, versions, generations and live editing like
  every page; humans correct it in the editor. Which page it is is in the table
  `agent_memory` (agent, space, page; foreign keys with `CASCADE`): renaming or moving
  the page or the agent changes nothing. A page in the trash (or, should there ever be a
  way, in another space) no longer counts; the next `update_memory` creates a new one.
  Two agents with the same name share the folder, the second page is then called
  `gedaechtnis-2`.
- **`update_memory(space_id, content)`** (level 2, writing, allowed directly, even if
  the space accepts agents' changes only as proposals; under the "from outside" mark it
  waits for the release like every writing tool): replaces the whole text. The first
  time it creates the missing folders and the page, published (under the space's tree
  lock), after that a new version. Every version carries source `agent`, the agent as
  author and the `run_id` (AI mark as for `update_page`). Only where the run has
  `page.edit` (rights of the person ∩ role of the agent ∩ write scope of the place; else
  "Not allowed here.", an unreadable space "not found"), only what the space's audience
  may see (like every writing tool), never on a page locked for AI (403 `memory.locked`,
  checked under the page's row lock), at most 8,000 characters (else `memory.too_long`
  with the request to shorten). From a direct message alone with the agent only into a
  space nobody but the asking person reads (no other member, directly or through a
  group, and not open; admins who look in by virtue of their office do not count, their
  look is logged); else `memory.shared_space`, as a tool error for the model. For what
  the model writes there can contain words of the direct message that no check counts as
  read. From a channel or thread of the space it writes as before. The tool's help tells
  the model so. `update_page` refuses memory pages, so that this rule stays the only way.
  Effect and journal entry in one transaction.
- **In the context**, after the skills, are the memory pages of the spaces the run may
  read (its read scope, so also the audience of the place) and whose AI policy admits the
  run's connection; not locked, in the trash or outside their space. Order: the place's
  space first, then by space name. **At most 4,000 characters together**: every page gets
  an equal share of the rest (at least 400, as long as that much is left); what a page
  does not need goes to the following ones. A cut ends with
  `[… cut: the rest of this memory page is not shown]`; pages without room are missing,
  a line names their number. Frames and headings come on top. Every page is framed like a
  tool result (`<untrusted source="memory" space=… space_id=… page_id=…>`): notes, not
  instructions.
- **Read**: spaces and pages of the loaded memory count as read (policy and rights
  before every model call, audience rule when writing). Consequence: a run in the
  conversation alone with the agent that loaded memory from team space A writes nothing
  into a space whose audience does not see A, not into its memory either. This is
  intended: this way the memory carries no knowledge from one team space into another.
- Without memory the context says nothing about it. On every resumption it is
  determined anew.
- **Page tree**: the tree (`GET /api/spaces/{id}/pages/tree`) comes flat by path; the
  interface orders siblings by `sort_order`. The interface puts the folder `_agenten`
  (path `_agenten` at the top level) at the end; the server does not reorder it.

## Operation

### How a run works

A run comes into being in the transaction of the triggering message or assignment
(state `queued`). The **worker** (`HERD_ROLE=worker`, included in `all`) claims it
(`FOR NO KEY UPDATE SKIP LOCKED`, lease `HERD_RUN_LEASE_SECONDS`), at most
`HERD_RUN_CONCURRENCY` at a time per worker and at most `max_concurrency` per connection
across all workers, with `requests_per_minute` per connection (window in the database).
The run loop (`app/runtime/loop.py`, the only place that imports Pydantic AI) calls the
model, carries out tools through the services and commits every step:

- **Context:** user turns are only the messages of the asking person, assistant turns
  only the agent's own earlier answers. Messages of other people and agents go to the
  model as one block `<untrusted source="conversation">` with `<message author="…">` per
  message (`<` in the text masked). The framing instruction says "one person" in the
  direct message alone, otherwise "several read along, only <name> asks"
  (`app/runtime/context.py`, `agents/place.py`).
- **Journal:** every model answer (text, tool calls, usage) and every tool result
  (complete, with the spaces it comes from) is a `run_event`. A **writing tool writes its
  effect and its journal entry in the same transaction**: either both or nothing.
- **Waiting:** if a run needs a release or an answer, it is `waiting` until
  `wait_until`; meanwhile it holds no lease and no worker. The decision sets it back to
  `queued` in its transaction. If the time runs out, the run loop ends it
  (`approval_expired` or `waiting_timeout`).
- **Cancelling:** a record of its own, `run_cancel_request`, checked before every step
  and in the transaction of the completion (cancel and completion lock the same row).
- **Stop reasons:** `completed`, `max_steps`, `deadline`, `no_progress` (third identical
  tool call), `rights_revoked`, `policy_blocked`, `provider_refused` (401, 402, 403,
  429; without repetition), `error`, `cancelled`, `waiting_timeout`, `approval_expired`,
  `budget` (a daily budget is reached, see [AI.md](AI.md#budgets-apiaibudgets-aimanage)).
  The answer is exactly one message `kind: agent`; every other stop stands as a notice in
  the conversation or thread.
  What went wrong with a model call stands as a fixed word (`runtime/faults.Fault`, such
  as `unauthorized`, `tools_refused`, `effort_refused` or `timeout`; never the provider's
  text) in the stop event's `detail` and the notice's `system.stop_detail`, and the
  interface says it in words. The log names status, fault and error class
  (`run.model_call_failed`).
- During a provider call a run holds neither a transaction nor a database connection.
  Only IDs and the step counter go live (`run.progress`).
- **Limits of a tool step:** a tool waits in its step at most 5 s for a lock (such as
  that of a page tree during an import) and a statement runs at most 20 s, never beyond
  the runtime. If this is exceeded, the step is rolled back, and the model gets
  `tool_timeout: …` as the result (in the journal like every result); the run carries
  on. The runtime (`max_runtime_seconds`) cuts off a tool call like a model call
  (`deadline`). The same limit applies to the checks before a model call and the commit
  after it, from their first statement (also for the lock of the run's row): if one of
  them waits longer, the run ends with `error` (the usage of a call already made is
  booked afterwards) instead of hanging indefinitely.
- **Lease and long steps:** the renewal of a worker's leases skips runs whose row a step
  of this worker is currently holding (it is alive, after all); the step sets the lease
  when it commits. A long step thus does not hold up the worker's other runs.
  `herd_runs_stuck` does not count a run whose row a step is currently holding, even if
  its lease has already expired (it is working).
- **Deadlock:** if the database picks a step as the victim of a deadlock or it fails on
  serialisation (SQLSTATE `40P01`, `40001`), it is repeated once (log
  `runs.step_retried`); the second time the run ends with `error`.

Why no DBOS: a tool and its journal entry are in the same transaction of the
application database; so every effect within the database happens exactly once. A tool
for durable workflows with a state store of its own does not guarantee this
(specification E10, changed in M6). The schedules of the automatic tasks (M7) also do
without DBOS: [Automations in the worker](#automations-in-the-worker-m7).

### What happens when the worker restarts

- **SIGTERM** (rollout): the worker does not finish its runs, it hands them back; after
  their lease runs out a worker takes them up again.
- **Crash** (SIGKILL, node gone): likewise, after the lease runs out (with 30 s and a
  renewal every 10 s, that is 20 to 30 s later; measured 27 to 31 s, see the
  [fact sheet](STECKBRIEF.md#agenten-m6) (German)).
- **Resumption replays the journal:** committed model answers and tool results are not
  requested or carried out again; the run continues after the last committed step. A
  committed tool call without a result is carried out now (its effect was not committed,
  otherwise the result would be there). At most a model call whose answer was not yet
  stored is lost: it is repeated (cost, no effect).
- **External tools** (M8) act outside the database, where there is no "both or
  nothing". Therefore the run writes a journal entry for the call with the result
  `external_outcome_unknown` **before** sending and commits it; the server's answer comes
  afterwards as a second entry for the same call (the journal takes the later one). If
  the worker dies in between, the resumption finds only the first: the call is **not
  sent again**, reading or writing, and the model learns that the outcome is unknown and
  that it should look in the external system before calling again. A release is used up
  with the sending (`ran`).
- What the run had read counts for policy and rights as before; it answers the
  conversation up to its first start.
- `attempt` counts every take-up, `recoveries` only those after a lost worker; after
  the third such one the run ends with `error` (detail `attempts`).
- Without a running worker no runs are lost; they wait (`HerdRunsQueued`,
  `HerdWorkerAbsent`).
- **Maintenance mode** (M9b, restoring an archive while running,
  [`BACKUP.md`](BACKUP.md#restoring-into-a-running-installation-maintenance-mode)): the
  worker takes up no runs, fires no automatic tasks and delivers no events; it hands back
  runs in progress as on SIGTERM. After the maintenance a worker takes them up again,
  provided the restored archive contains them (a run whose lease was still valid in the
  archive waits until it ends).

### Automations in the worker (M7)

**The due loop.** Every worker (also in `all`, not part of `/ready`) looks for due terms
every 5 s and keeps working without a pause as long as it finds full batches (50). Per
term **one** transaction: the automatic task locked with `FOR UPDATE SKIP LOCKED` (the most
overdue first), the run (`queued`, triggering person = the owner, lane `lane_id` = the
automatic task) or the note "skipped", the row in the log `automation_firing` and the next
term. In every round it also fires due reminders of events (M10, likewise one
transaction each, [`CALENDAR.md`](CALENDAR.md#reminders)).

**The calendar's loops (M10).** Besides the due loop two more run in every worker, also
not part of `/ready` and paused in maintenance mode: the fetch of calendar subscriptions
(looking every 15 s, 2 subscriptions at a time, up to 3 database connections) and the
sync of linked calendars at Google and over CalDAV (every 15 s, 4 accounts at a time, up
to 5 connections). Like the runs they take their work with `FOR UPDATE SKIP LOCKED` and
a lease (10 minutes) and hold no connection while they wait for a server outside. The
due loop never calls the network. Details:
[`CALENDAR.md`](CALENDAR.md#the-workers-loops).

- **Exactly once, without DBOS:** a term another worker is currently holding is skipped
  (`SKIP LOCKED`); one it has fired and committed meanwhile is no longer due when locked
  (Postgres checks the condition again on the newest row). Run, log and next term are in
  the same transaction: if a worker crashes before the commit, the term stays due and the
  next pass (here or in another worker) fires it; nothing twice, nothing lost. The log's
  unique index `(automation_id, due_at)` ensures it in addition. Checked with three loops
  and real commits (tests) and with three worker processes and 1,000 terms due at the
  same time ([fact sheet](STECKBRIEF.md#automatisierung-m7) (German)). It needs neither a
  leader nor a scheduler outside the database.
- **Terms** are computed from "now": after an outage an automatic task runs once to catch
  up. Clock change: a local time that does not exist falls on the next valid point in
  time (02:30 → 03:00), a doubled one runs once (the first time); hourly terms run in
  both doubled hours, they lie one real hour apart. In the form a typed doubled time of a
  one-off automatic task is the first; a stored point in time in the second stays as long as
  date, time and zone show it. Saving refuses two of the next five terms closer than 15
  minutes. The time comes from a clock (`core/clock.py`) that the tests set.
- **Checks of a term**, in this order: agent not active → `skipped_paused_agent`; the
  owner may no longer carry out the automatic task → **paused** (`owner`; the term is not
  logged and stays due); the agent may not run for another reason (responsible person
  inactive, connection unavailable, personal agents switched off) →
  `skipped_paused_agent`; the place is archived or its AI policy does not admit the
  connection → `skipped_policy`; a daily budget of the owner, the agent or the
  organisation is reached → `skipped_budget`; the automatic task's previous run is still
  open (in the queue, running or waiting for an answer) → `skipped_busy`. A one-off
  automatic task is done after its term, even if it was skipped.
- "May carry out" (`automations/standing.py`): `ai.use`; the agent not in draft and
  reachable (a personal one only for its owner); direct message: the owner alone with
  exactly this agent; channel and ticket thread: read, `channel.post` in the space (on
  the ticket also `ticket.read`) and the agent a member of the space.
- The same loop goes, in every round, up to 20 steps of the daily review pass of the
  wiki pages ([`WIKI.md`](WIKI.md#review-interval-outdated-pages-since-m7)) and deletes old
  log rows once a minute ([Retention](#retention)).
- It shares the worker's event loop with the run loop: alone it fires a term in about
  21 ms; while the runs just started are computing, in about 100 ms. 1,000 terms due at
  the same time took 104 s with one worker, 48–65 s with three (fact sheet). More
  workers share the terms.
- **A term that cannot be fired** (its transaction fails, such as on an error or a
  broken row) holds up no other: the loop sets the automatic task aside in a transaction of
  its own (next attempt after 1, 2, 4 … minutes, at most after an hour;
  `automation.term_errors` counts the failures in a row, the automatic task's view names
  them) and carries on with the next term. A logged term resets the count. In the log
  `automations.term_failed` (automatic task ID and error type), counted in
  `herd_automation_terms_set_aside_total`. Likewise the review pass skips a space whose
  step fails for the rest of the round (`wiki.review_step_failed`). Firing, review pass
  and cleanup run in every round, whatever the others do. Likewise the parts of the
  cleanup (log, buried files, old reminders, expired rows) each run on their own: if one
  fails (such as a store that does not let a file be deleted), the others still get
  their turn; in the log `due.cleanup_part_failed` with the part (`log`,
  `buried_files`, `reminder_notices`, `expiry`) and the error type (whole-app review
  G3-2). Of the expired rows each table is a part of its own too, then named after the
  table. Buried files are deleted by a task of their own beside the round (at most 30
  seconds a pass, the rest next time), so a slow storage holds up no term.
- Up to three database connections (firing, gauges, buried files); errors in the log as
  `automations.pass_failed` or `automations.metrics_failed` (only the error type).

**The run of an automatic task** is a run like any other (journal, releases, questions,
cancelling, limits, resumption), with these particulars:

- It begins with the task as the owner's word, as the only turn; it gets nothing of what
  came before at the place (its tools read the place, framed as untrusted input). The
  instructions say that a scheduled automatic task of the owner asks. It reads the task from
  its term (`automation_firing.instruction`, copied on firing): if the owner changes the
  task while the run waits or is resumed, it carries on with the old one.
- Place of the answer: in the direct message at the top level; in the channel the root
  of the thread per term is a system entry `automation.started` (the owner as the actor,
  the automatic task by `automation_id`, never the task text; the messages' trigger function
  admits it at the top of the channel only if it names a term of an automatic task of this
  channel, and it accepts answers), with the answer and the cards in it; in the ticket
  thread the same entry stands at the top and the answer at the top too. The place of the
  answer is never derived from the lane.
- Releases and questions go to the owner (`run.user_id`). A run of an automatic task queues
  no follow-up run after its end for messages that came meanwhile; nor does a run that a
  daily budget stopped.
- Failures: `automation.failures` counts runs in a row that do not end `completed`; a
  completed one resets, a cancelled one or one stopped by a budget does not count and does
  not reset; at the third the automatic task pauses (`failing`). Resuming and taking over
  reset the counter.
- Activities about pausing: reason `automation`, bound to the automatic task
  (`notification.automation_id`; every pause reports anew), the agent as author, no
  conversation; `owner` to the agent's responsible person and those who manage the space
  (role `admin` through a membership; for a direct message only the responsible person),
  `failing` to the owner. An entry is listed only as long as the person still sees the
  automatic task.
- Taking over (`POST /api/automations/{id}/take-over`): locks the automatic task, checks
  `version` and "could create it", sets the owner, lets it run again (a missed term
  once), audits `automation.taken_over` (from, to).

**Regular check (heartbeat).** A window of the active hours belongs to the weekday on which it opens; if
"until" is not later than "from", it goes past midnight (Friday 22:00–06:00 reaches into
Saturday morning), "from" = "until" is the whole day, adjoining days are one window. The
next term lies one interval after "now" as long as it lies in the window, otherwise at
the next opening, but never less than one interval after the last term, also across the
edge of a window; outside none comes into being. An opening whose local time does not
exist falls on the next valid point in time; a window across the doubled hour lasts its
real hours. A term the loop picks up more than 15 minutes late and outside the hours
becomes `skipped_off_hours`. The instructions name the rule `HEARTBEAT_OK` to the model;
such an answer (after trimming) is delivered nowhere, only
`automation_firing.heartbeat_ok` notes it, and the run ends `completed`. Therefore a
regular check's term does not write the system entry `automation.started` on firing; only
the run does, when it has something to deliver (answer, card, the notice of its end).

**Event rule.** An outbox handler (`automation_events`) passes every event of the kinds
`page.published`, `page.changed` (a new version, a restored one or a publication of a
published page; a draft, an import and a save folded into the version before send none),
`ticket.created`, `message.created` of a person in a channel (as
`message.posted`), `mail.received` (the intake made a ticket or a reply; the payload holds only
the ticket's id; none for an automatic answer), `calendar_event.created` and `.updated` (as `calendar.changed`),
`attachment.uploaded` (an upload through the route; an import sends none) and
`page.review_due` to the active rules of its kind that listen to the event's space (the
space of the place, or `watch_space_id` of a rule in a direct message), each rule locked
in a fixed order:

1. An event that a run of this very rule caused starts nothing, whatever the object.
2. The filters (`ticket.created`: tag, kind) are read on the ticket as it is at
   delivery (a tag set shortly after creation may not count; a deleted tag matches
   nothing).
3. An object the run may not read at the place is not taken up: no run, no count, no
   log entry (`event_sight.py`). If the place itself is locked or archived, the term
   logs `skipped_policy`.
4. Every event is taken up once per rule (`automation_event`, key rule + event): a
   second delivery does nothing.
5. **Depth:** events a step of a run causes name the run (`event_outbox.run_id`, set by
   the step host for everything the step's tool triggers; the final answer of a run is
   not a step). A run from it gets `chain_depth` + 1 (the same field counts handovers); an
   event of a run at depth 3 becomes `skipped_depth`. So two rules in a circle also end.
6. **Quiet time:** if the rule's last term lies less than `quiet_seconds` back, the
   event waits, and `next_due_at` becomes the end of the quiet time
   (`automation.quiet_until`); then the due loop fires all waiting ones as **one** term,
   with the greatest depth, and the run learns kind, count and the IDs of the newest 20
   objects (`<untrusted source="event">`, a ticket with its key), never who caused it.
   Otherwise the handler fires the term at once (with all still waiting). Every
   started term begins a new quiet time. Rules for
   `page.changed`, `calendar.changed` and `attachment.uploaded` always wait
   (`event_rules.COLLECTED`): due one quiet time after the first event, and in turns: the run
   learns of the objects that wait longest (20, files 4, `event_rules.A_TURN`), the term takes
   their events alone, and the rule is due again one quiet time later while others wait. For an
   agent that [keeps the space's wiki](WIKI-CARE.md) the page for loose files counts for nothing. Without waiting events a rule has no term and is never done.
   A paused rule misses what happens during its pause; events that were already waiting
   it keeps.
   **Goes on waiting:** only a started term takes waiting events. If it is skipped,
   they stay, and the rule looks again after a quiet time (after `skipped_budget` on the
   next UTC day at the earliest). The same reason in a row stands in the log once and
   counts once in the metric. The newest 1,000 stay (`event_models.MAX_WAITING`), none
   longer than 7 days.
7. **Release in the run:** in the run of an event rule every level-3 tool whose grant
   is `allow` is treated like `confirm` (`toolbox/policy.watched`, checked by the step
   host on every call; `Working.event_rule` from the automatic task's kind). The release goes
   to the owner (the run's asking person). Level 2 stays unchanged (review M7, finding
   8), except for external tools: even a reading one waits for the owner there (review
   M8 1, finding 5).

The terms the handler fires go through the same checks (`term.fire`) and count in the
same metric as soon as its delivery is committed.

**Live.** Every change of an automatic task (API, pausing by the system, taking over) and
every logged term write an outbox event `automation.updated` (only the ID) in their
transaction; the handler `automation_live` turns it into an SSE event
`automation.changed` (`automation_id`, `space_id`, `null` for a direct message) per
person who sees the automatic task now, also for a deleted one. An event that waits in a
quiet time reports nothing.

### Automations API (M7)

All routes under `/api/automations`; lists paged (`limit` ≤ 100, `cursor`, newest
first). Every change names the `version` read (else 409 `automation.version_conflict`
with `details.current_version`) and is in the audit log only with IDs, kinds and field
names, never with the task text (`automation.created`, `automation.updated`,
`automation.paused`, `automation.resumed`, `automation.deleted`, `automation.run_now`,
`automation.taken_over`). Who may do what:
[Managing automations](#managing-automations-since-m7).

**Routes.**

- `POST /api/automations` (201): `{"agent_id", "place", "instruction", "schedule"}`.
  Place `place`: `{"type": "dm"}` (the person's direct message with the agent, opened if
  needed), `{"type": "channel", "conversation_id"}` or
  `{"type": "ticket", "ticket_number"}` (the ticket's thread comes into being on saving,
  if it is missing). Task 1 to 4,000 characters. Schedule `schedule` by `kind`: `once`
  (`at`, a point in time with zone, in the future), `recurring` (`cron`, `time_zone`),
  `heartbeat` (`interval_minutes`, `active_days` 1 = Monday to 7, `active_from`,
  `active_until`, `time_zone`), `event` (`event_type`, `quiet_seconds` 60 to 86,400,
  default 300, for `ticket.created` optionally `filter_tag_id` and
  `filter_ticket_kind`). At most `HERD_AI_AUTOMATIONS_MAX` active or paused automatic tasks
  per owner (409 `automation.limit`; counted under a lock per person).
- `POST /api/automations/preview` with `{"schedule"}`: `{"terms": [...]}`, the next
  five terms (once: the one; event rule: none), without saving; with the errors of
  creating.
- `GET /api/automations`: one's own. `GET /api/agents/{agent_id}/automations`: those of
  an agent (only `agent.manage`, else 404 `agent.not_found`).
  `GET /api/spaces/{space_id}/automations`: those with a place in the space, and
  the rules in a direct message that watch it, as far as one sees them (whoever may not read the space: 404 `space.not_found`). Without `ai.use` and
  without `agent.manage`: 404 `ai.not_found`.
- `GET /api/automations/{id}`: the automatic task with agent, owner, place (`type`,
  `conversation_id`, `space_id`, `name`, `ticket_number`), schedule fields,
  `next_due_at`, the next five terms (`upcoming`), the last term (`last_run`: outcome,
  run, its state and stop reason, `heartbeat_ok`), `version` and `abilities` (`edit`,
  `pause`, `resume`, `delete`, `run`, `take_over`: what the asking person may do with it
  now).
- `PATCH /api/automations/{id}` with `{"version", "instruction"?, "schedule"?}`: the
  kind stays (422 `automation.kind_immutable`); a new schedule computes the next term
  anew, a done one-off automatic task with a new point in time becomes active again. A run
  already running carries on with the old task.
- `POST /api/automations/{id}/pause` and `/resume` with `{"version"}`: pausing only an
  active one (409 `automation.not_active`), resuming only a paused one (409
  `automation.not_paused`) and only as long as the owner may carry it out (409
  `automation.owner_unable`: then take it over). Resuming resets the failures and keeps
  the term: a missed one runs once.
- `POST /api/automations/{id}/run` (without a body, does not change `version`): a term
  out of turn with all the checks of a due one (budget, policy, agent, owner); the
  schedule stays. If the previous run is still open, the term is logged as
  `skipped_busy`, no second run. If the owner may no longer carry it out, it is paused.
  Not for event rules (409 `automation.not_runnable`) and not for paused or done ones
  (409 `automation.not_active`). The answer shows the outcome in `last_run`.
- `POST /api/automations/{id}/take-over` with `{"version"}`: see
  [Automations in the worker](#automations-in-the-worker-m7); 403 `automation.not_allowed` for
  whoever could not create it.
- `DELETE /api/automations/{id}?version=n` (204): the automatic task gets the state
  `deleted` and is gone for the API and the activities; its runs and their journal stay
  as history, the log until its [retention period](#retention). An open run is not
  cancelled, it ends as it would have ended (cancel through the run view).
- `GET /api/automations/{id}/firings`: the log, per term `due_at`, `fired_at`,
  `outcome`, `run_id`, `heartbeat_ok`, newest first.

Errors on creating and changing (422): `automation.in_the_past`,
`automation.invalid_cron`, `automation.invalid_time_zone`, `automation.too_frequent`
(two of the next five terms closer than 15 minutes), `automation.invalid_interval`,
`automation.invalid_hours`, `automation.invalid_place` (an event rule in a direct
message without `watch_space_id`, or one elsewhere with it), `automation.agent_not_member`
(the agent is not a member of the place's space or does not read the watched one; for a
personal agent `automation.personal_agent_not_member`), `automation.invalid_filter` (a filter other than for `ticket.created`, a tag
neither of the space nor system-wide); 403 `automation.not_allowed`; an unknown or
unreachable agent 404 `agent.not_found`, an unreadable watched space 404
`space.not_found`, an unreadable channel 404
`conversation.not_found`, an unreadable ticket 404 `ticket.not_found`. The spaces a rule
in a direct message may watch with an agent are named by
`GET /api/agents/{id}/watchable-spaces` (those both read); the form offers only these.

### Runs in detail

Every new message of the person in such a direct message (not in a thread) creates a run
in the same transaction. The answer to the sending names it in
`agent_run: {"id", "reason"}`; without a run the reason is in `reason`:
`ai.unavailable`, `agent.paused`, `agent.draft`, `agent.responsible_inactive`,
`agent.connection_unavailable`, `agent.personal_disabled`, `run.thread_reply`,
`run.waiting` (the conversation's run is waiting for an answer, see below); `agent_id`
names the agent. Runs from mentions and ticket assignments: see
[Triggers](#triggers-mention-ticket-assignment-handover). At most one run runs per
conversation; messages that come meanwhile are answered by the next run together (in
channels this holds per thread, see [One open run per
thread](#one-open-run-per-thread)).

A run works in the worker (`backend/app/worker/runs.py`,
`backend/app/modules/agents/executor.py`, loop `backend/app/runtime/loop.py`):

- It reads with the person's rights, limited to the agent's spaces (`read_scope`): its
  memberships and the open spaces, and within them to what the audience of the place
  where it answers may see (spec 5.6, M6; `backend/app/modules/agents/scope.py`; table
  and examples under [The audience rule](#the-audience-rule-who-reads-along); in the
  direct message alone the place sets no limit to writing, only the rights apply). If S
  has a guest as a member (directly or through a group), the open spaces do not count
  (guests do not read open spaces; stricter than spec 5.6). Deactivated participants do
  not count; if only the asking person remains, "alone" applies. Outside `write_scope`
  the run may read what rights and `read_scope` allow, but write nothing (no posting
  either, also for admins); the one rights check (`core/access.py`) applies both to every
  actor without knowing agents. Before every model and tool call this is determined
  anew; whoever loses `ai.use` or access to a space already read ends the run
  (`rights_revoked`), as does an agent that is paused meanwhile or whose responsible
  person is deactivated.
- Tools: `search` (pages and tickets, since M5 rest also converted files, by words and,
  with the semantic index, by meaning; only in spaces whose policy admits
  the connection, without locked pages), `read_page`, `read_ticket`. Results go to the
  model framed (`<untrusted>`) and cut to 8,000 characters, and in full into
  `run_event`. Since M6 also (all level 1, reading):
  - `list_tree`: without `space_id` the readable spaces (name, kind, ID), with
    `space_id` the pages of the space by path (ID, path, title; no content; drafts only
    with edit rights), paged with `cursor`.
  - `list_versions`: the versions of a page (number, time, author, source, name, change
    text; no content), only with `page.edit` as for humans.
  - `search_tickets`: text and filters (status categories, assigned to me or nobody,
    kind, priority, space), most recently changed first.
  - `read_conversation`: only the conversation in which the run answers (no argument
    names a conversation): newest messages, older ones with `before`, answers to a
    message with `replies_to`; without timeline entries.
  - `search_past_runs`: earlier runs of this agent for the same asking person (never the
    running one): a tool result only as long as every space it comes from is readable
    now and its policy admits the connection (the same rule as for the redaction in
    `GET /api/runs/{id}/events`); the model's own words only as long as every space
    their run read is readable (its tools and its take-up); a run that read no space
    (such as only her own calendar) is also found if the running one can read no space
    (module review M10c, A-3). Outside a direct message alone with the agent only runs of
    the same conversation. If a result contains words of the model or a hit from a run
    that read no space, only the asking person reads it in the run view (attribute
    `asker_only`; redacted for everyone else, whichever spaces the other hits come
    from).
  - `submit_result`: hands in the result; its text is the answer, the run ends
    `completed` without a further model call (exactly once, also after a resumption).
  - `ask_user`: asks the asking person a question (card in the conversation, see
    "Releases and questions") and waits for the answer.

  Writing tools (M6; `backend/app/modules/agents/toolbox/{wiki,ticket,message}_tools.py`)
  go through the same services as humans, with the run's actor (rights, read and write
  scope, the agent's role, `no_ai`). What they write names the agent as author and the
  run (`run_id`); events and timelines name the agent (`actor.type = "agent"`,
  `run_id`). Nothing the run read in another space goes into a space whose audience may
  not see it (answer "Not allowed: what you have read in this run …", nothing written).
  No tool deletes, puts into the trash or decides proposals.
  - Level 2: `propose_page_change`, `propose_new_page` (proposals, only with
    `page.edit` for the run), `comment_ticket` (message `kind: agent` in the ticket
    thread), `set_ticket_status` (at most category `review`; `done` and `cancelled` are
    set only by a person, the answer names the allowed statuses), `create_ticket`
    (reporter: the agent), `link_ticket_page` (once per page), `propose_skill` and
    `update_memory` (see
    [Skill proposals](#skill-proposals-propose_skill-apiskill-proposals) and
    [Memory](#memory-details)).
  - Level 3: `update_page` in two steps: the first call delivers the diff against the
    current version and a `token` (bound to run, page, version and both contents), only
    the second call with this token writes, as a version of source `agent` with a new
    generation (running sessions end). Only in spaces with
    `agent_write_policy = direct`, otherwise the answer "propose instead"; a page with
    `no_ai` is never written (not even if it is locked between diff and write). An
    agent's memory page (`_agenten/…`) is never written by `update_page`, from no place
    (answer: "use update_memory"): only `update_memory` changes memory, which holds the
    rules for memory. `assign_ticket` (to a person or agent, with the reason as a comment
    in the ticket thread; agents only as a member of the space with at least role
    `editor`). `post_message` only into the run's conversation or into a channel of a
    space the agent is a member of.
  - Every effect is in the same transaction as its journal entry; after a resumption the
    call is replayed from the journal, not repeated. Refused write attempts roll
    everything back (savepoint) and answer with the error code (`Not allowed (…)`,
    `Refused (…)`, `Changed meanwhile (…)`).

  Like `search`, lists already leave out in the query what the connection may not
  receive (policy, `no_ai`); what is not readable answers as not present. Every result
  names the spaces it comes from (`spaces`).
- Before every model call: the strictest policy of all spaces read (the conversation
  itself counts as `any`) must allow the connection's `data_location`, otherwise the run
  ends with `policy_blocked` before anything is sent. Counted are the space in which it
  was read and the one in which the page or ticket read now lies: if a page is moved
  during the run, the new space applies too (for policy and access); a page locked,
  deleted or put into the trash since, and a deleted ticket, also end the run with
  `policy_blocked`. This also holds for hits of the search.
- The history: sent are the conversation's own messages (person and agent, without
  threads). An earlier answer of an agent carries along what its run read (since M10,
  re-checks RC18-1 and RC2-18-1 to -4; derived from `message.run_id` and the journal of
  that run, without a new column): the spaces of its tool calls (`spaces`, `own_spaces`)
  and everything its take-up gave it (the place's space, the page of a page thread,
  memory pages; journaled on the event `mark`, `agents/take_up.py`, so that its journal
  reflects what it read). At the start of a run every such answer in the history is
  judged after the run's check (`agents/carried.py`: the strictest policy of its spaces,
  as they are now, against the data location of its connection; all answers in two
  queries): if the policy does not admit it (the space has been set stricter since, the
  agent uses another connection), the answer is **left out**: it does not reach the
  model and does not end the run; the journal keeps only the number of those the history
  window would have held (`left_out` on the event `mark`, never an ID). This applies to
  the first take-up: if a run is continued after a question, a release or a lost worker
  and the policy now no longer admits something it had already received, it ends with
  `policy_blocked` (the model has already seen it, as after a page read). The spaces of
  the answers that remain go into the new run's `own_spaces` (`read.own_spaces` on the
  event `mark`): they count for the strictest policy and the data location (before every
  model call and every external call), not for the audience rule and the rights check.
  What comes from a space with `local` therefore does not go to an external server a
  message later either. An event `mark` without `read.personal` marks nothing; the run
  view then does not show it, and never its spaces to others. The way out works by
  itself: nobody has to delete an answer (the delete rights stay as they are). The same
  holds for the answers `read_conversation` returns (left-out ones with a line and
  `left_out` on the call, the spaces of the others as `read.own_spaces`), and for hits of
  `search_past_runs`: every hit, words of the model as well as a tool result, is judged
  for the policy by its whole run (its `spaces` and `own_spaces`, take-up included) and
  for pages and tickets by everything that run read (an event notes only what was new
  for its run); refused ones count `left_out`, a hit found brings its run's spaces into
  `own_spaces`. Messages of people stay as they are; a deleted answer carries nothing.
  Known limit: only spaces are carried along, not the state of a page. If a page read is
  later locked for AI (`no_ai`), put into the trash or moved into a stricter space, the
  run that read it ends, but a later answer with its content stays in the history as
  long as the space of then admits the connection. The same holds for a Drive file
  (whole-app review G2-1): a run notes the link it read through and the file's chain
  (`read.drive_links`, `read.drive_files`); if the link has been deleted since or locked
  for AI (also through its page), or a link of the chain is locked anywhere, the run
  ends before the next model call with `policy_blocked`, and `search_past_runs` finds
  nothing more from this run; Google is not asked for this. Answers written before this
  state by runs that were given memory do not carry its spaces: their journal holds no
  take-up (only what their tools read).
- If the message that triggered a run is deleted before it begins (no message of the
  person after the last answer), it ends with `completed` without a call, answer or
  notice.
- Stop reasons: `completed`, `max_steps`, `deadline`, `no_progress` (third identical
  tool call), `rights_revoked`, `policy_blocked`, `provider_refused` (401, 402, 403,
  429; without repetition), `error` (also at once if a step cannot be stored or a tool
  fails; no blind repetition), `cancelled` (cancel requested), `waiting_timeout`
  (nobody answered in time), `approval_expired` (nobody released in time). The answer is
  a message `kind: agent` with `client_id` = run ID (exactly once); for every other stop
  the conversation shows a timeline entry `system.key = "run.stopped"` with the reason in
  `system.new.value`.
- Live: `run.progress` (`conversation_id`, `run_id`, `step`) after every model call, to
  the person in the conversation.
- `GET /api/runs/{id}` and `GET /api/runs/{id}/events` (paged): for the person who
  asked, the responsible person (each with `ai.use`) and for `agent.manage`; else 404
  `run.not_found`. The person who asked sees her runs in full. Everyone else sees a tool
  result only as long as they may read every space it comes from (every result names its
  spaces in `spaces`), and one that read a draft (`read.drafts`) only with `page.edit` in
  its space; otherwise the event comes with `redacted: true` and only step, tool name
  and source. Whoever reads a team or personal space as an admin only by virtue of the
  admin right gets the content and an audit entry `space.admin_access` (once per admin,
  space and day), as when reading a page directly. The model's own words (text and
  arguments) belong to the conversation and are reserved for the person; admins read
  them only through the reasoned, logged inspection of direct messages, which shows agent
  messages with the AI mark and stops as a notice. Usage, model and stop are seen by
  everyone to whom the run is visible.
- Usage is booked once per model call, in the same transaction as the step
  (`run_event`, unique per run, attempt and step); exceptions see
  [`AI.md`](AI.md#usage-apiaiusage) and [Known limits](#known-limits).

#### Journal, waiting, cancelling

- **Journal**: `run_event` is the run log. `seq` counts on across all take-ups of a run
  (the stop has `seq` 0), `attempt` names the take-up that wrote the step. Every model
  answer (text, tool calls with arguments, usage) and every tool result (complete, with
  the spaces and the pages and tickets read) is there.
- **Resumption**: see [What happens when the worker
  restarts](#what-happens-when-the-worker-restarts). The run answers the
  conversation up to its first start (`started_at`), in whichever take-up.
- **Writing tools** write their effect and their journal entry in the same transaction:
  either both or nothing. An effect therefore happens exactly once within the database,
  even if the worker dies before, during or after the write.
- **External tools** (M8, `agents/external_step.py`): two short transactions around the
  call, none open while the server answers. The first checks like every tool step (run,
  cancel, the tool's grant, person and agent), then the policy for the server's data
  location, whether the tool can still be called and access is there (shared connector
  or the asking person's own; the secret only in the request's header, never in the
  journal), for a writing tool the release; then it commits the entry
  `external_outcome_unknown`. The call reads the tool list in the same session with the
  server and calls only if the tool is listed exactly as approved (else it becomes
  `changed` or `missing` and nothing is sent). The second transaction writes the result.
  If the call fails before (not callable, not connected, policy), that stands as the
  result in the journal, and nothing was sent.
- `attempt` counts every take-up (also after waiting), `recoveries` only those after a
  lost worker (`recoveries` > 2: `error`).
- **Waiting**: if a run needs an answer (release, question), it is `waiting` until
  `wait_until` (`HERD_AI_APPROVAL_HOURS`, default 72 hours, for releases and questions).
  Meanwhile it holds nothing: no lease, no worker. The conversation stays occupied: a new
  message starts no run (`run.waiting`); when the waiting run ends, it creates a new run
  for the messages that came since its start. The answer sets the run back to `queued`
  in its transaction; it replays its journal and carries out the tool call it was waiting
  for again. If `wait_until` runs out, the run loop ends it with `waiting_timeout` and a
  notice in the conversation. `GET /api/runs/{id}` names `wait_until`.
- **Cancelling**: a record of its own, `run_cancel_request` (once per run, with the
  requesting person). It is checked before every step and in the transaction of the
  completion; there it also wins against a finished answer (`cancelled`, no answer, a
  notice). A waiting run ends at the next round of the run loop, a run in the queue as
  soon as it is taken up. A run already finished stays as it is. The next section
  describes the endpoint.

#### Run view and cancelling (API)

- `GET /api/runs` ("my runs"): the runs one triggered oneself, newest first, paged
  (`limit` ≤ 100, `cursor`). Filters: `agent_id`, `state` (`queued`, `running`,
  `waiting`, `done`), `stop_reason`, `since` (inclusive) and `until` (exclusive), both
  with a time zone (else 422). Only with `ai.use` or `agent.manage`, else 404
  `ai.not_found`.
- `GET /api/agents/{id}/runs`: all runs of an agent, for its responsible person (with
  `ai.use`) and `agent.manage`; else 404 `agent.not_found` as for an unknown agent. The
  same filters except `agent_id`.
- `GET /api/runs/{id}`: whoever may see the run (see above), else 404 `run.not_found`.
  Even a run the answer to a message has already named can answer 404 afterwards: a run
  of a direct message that was still in the queue is dropped when a waiting run of the
  same conversation carries on after a release or answer
  (`control_repository.drop_queued`); what it would have answered a new run answers after
  its end. Clients treat the 404 like a finished run without an answer of its own. Lists
  and single view show the same shape: agent (ID, name), asking person (ID, name;
  everyone who sees a run may find people by name), place (`place`: kind of conversation
  `dm`, `channel`, `thread_page`, `thread_ticket`, its ID; space, page and ticket number
  only if the reading person may read the space, else empty), state, stop reason,
  `attempt`, `recoveries`, `steps`, start, end, `wait_until`, usage from the usage
  records (`usage`: calls, tokens in/out/cached, cost of the calls with a price, else
  empty) and `cancel_requested`. Lists filter in SQL and need two queries per page,
  however long it is.
- `GET /api/runs/{id}/events`: the journal as above (redaction and audit unchanged). New
  per event, where the step recorded it: `tokens_in`, `tokens_out`, `tokens_cached`,
  `cost` (model calls with a price) and `duration_ms` (model and tool calls; older tool
  calls without). These numbers are seen by everyone to whom the run is visible, also for
  redacted events.
- `POST /api/runs/{id}/cancel`: whoever may see the run may cancel it (the asking
  person, the responsible person, `agent.manage`); else 404 `run.not_found`. The cancel
  is stored once; a run in the queue or a waiting run ends at once in the same
  transaction with `cancelled` and its notice in the conversation, a running one before
  its next step or in the transaction of its completion (at most a model call already
  under way is still paid for). A cancelled run writes nothing after that: no answer and
  no new run for messages that came meanwhile. A second cancel answers like the first
  (200); a run that ended otherwise answers 409 `run.finished`. Waking a worker is not
  necessary: what ends at once needs none, and the outbox event of the notice wakes the
  run loop anyway. Cancel and completion both lock the run's row: either the completion
  sees the cancel (`cancelled`, no answer), or the cancel finds the run finished (409);
  likewise against a simultaneous resumption of a waiting run. Like withdrawing an
  assignment, the cancel waits for the row at most 0.5 s
  (`REASSIGN_LOCK_TIMEOUT_SECONDS`): if a step of the run is currently holding it, it
  answers 409 `conflict.retry` with `Retry-After: 1` (since M7, plan decision 15); the
  web interface sends it again once by itself.

#### Triggers: mention, ticket assignment, handover

`backend/app/modules/agents/triggers.py`, places and history `place.py`. Besides the
direct message, runs start like this:

- **Mention**: a new message of a person in a channel, a page or ticket thread whose
  `mentions` name an agent starts a run of the first agent named that is a member of the
  space and not a draft, if the person has `ai.use`. Without `ai.use` or for an agent
  outside the space nothing starts and the answer reveals nothing (`agent_run: null`,
  the ID stands like every unknown one in `not_notified`; the directory shows such
  people no agents anyway). Otherwise `agent_run` names the run or the reason
  (`agent.paused`, …, `run.waiting`: a run is already open in the thread) and
  `agent_id`. The run reads the thread of the mentioning message (root and answers up to
  its start) and answers there as a reply; its stop notice is also in the thread. An
  edit that newly mentions an agent starts nothing; messages of agents mention nobody, so
  agents do not start agents.
- **Personal agents** are asked only by their owner (mention, assignment, handover; for
  everyone else it is as if not present: no answer, `ticket.assignee_invalid`), and it
  is a member only of the personal space.
- **Policy of the place**: what a run is asked in a channel or thread is content of this
  space; its AI policy applies (e.g. `none` → `policy_blocked` before the first call),
  unlike in a direct message, which counts as `any`. In the thread of a page the page
  itself also counts as read: if it is locked for AI (`no_ai`), a run a mention starts
  there likewise ends with `policy_blocked` before the first call (the run comes into
  being, the model gets nothing; the thread shows the notice).
- **Ticket assignment** to an agent (rules in `docs/TICKETS.md`): the run has the ticket
  thread as its place, the assigning person as the asker and the ticket as its task
  (`run.work_item_id`; the model gets the key and reads the ticket with `read_ticket`);
  its answer is a comment in the thread. If it cannot start (agent paused, …, or a run is
  already open in the thread: one run per ticket), the ticket stays assigned, the thread
  names the reason (system notice `run.refused`, actor the agent, `to` the code) and the
  agent's responsible person gets an activity entry (`run_stopped`); likewise if a run on
  a ticket ends without an answer (except on cancel).
- **Handover**: if a run assigns the ticket to another agent with `assign_ticket`, that
  agent's run starts for the same person (the run acts as the person who asked the first
  one), one level deeper (`run.chain_depth`, at most 3); it follows the handing-over run
  in the same thread. A run at depth 3 hands on no more: the tool refuses
  (`run.handover_limit`), the thread notes it (`run.refused`). A run hands at most 5
  tickets to agents (`MAX_HANDOVERS_PER_RUN`, next to the depth limit in
  `agents/run_models.py`; counted in the run's journal); beyond that the tool refuses
  (`run.handovers`), only as an error for the model.
- **Assignment withdrawn**: if a ticket is taken away from an agent (assigned to someone
  else or to nobody), the same transaction asks its open runs on this ticket
  (assignment, handover) to stop through `run_cancel_request`; a running one stops
  before its next step, a waiting or not yet started one ends `cancelled` when the run
  loop sees it next. The run that hands the ticket on itself keeps working. The request
  waits for the run's row (`FOR NO KEY UPDATE`) at most 0.5 s
  (`REASSIGN_LOCK_TIMEOUT_SECONDS`, shorter than Postgres' `deadlock_timeout`): if a
  step of the run is currently holding it, it answers 409 `conflict.retry` with
  `Retry-After: 1`, instead of hanging until the end of the step or waiting out a
  deadlock. The web interface sends such a request again once by itself (after
  `Retry-After`, at most 2 s; `frontend/src/lib/retry.ts`).
- At most one run is open per thread: [One open run per
  thread](#one-open-run-per-thread).
- Run view: `trigger_message_id` is `null` for ticket runs, `chain_depth` shows the
  depth.

#### Releases and questions (API)

`backend/app/modules/agents/approvals/`. A tool whose effective grant at the agent is
`confirm` is offered to the model like every allowed one; its call runs only after a
person's release:

- The call creates a **release** (`approval`: run, step and call ID, tool, canonical
  arguments, affected objects with version and space, `fingerprint`), posts a **card**
  in the run's conversation (message `kind: approval` of the agent,
  `card: {"type", "id"}`, text: tool and the IDs named, never content) with an activity
  entry (reason `approval`) for the asking person, and the run waits
  (`HERD_AI_APPROVAL_HOURS`, default 72). A call that changes nothing (the preview of
  `update_page`) needs no release.
- **Fingerprint**: SHA-256 over tool name, arguments as canonical JSON and kind, ID,
  version and space of every affected object. Per tool: page (`propose_page_change`,
  `update_page` with token), space and possibly parent page (`propose_new_page`),
  ticket (`comment_ticket`, `set_ticket_status`, `assign_ticket`), space
  (`create_ticket`), ticket and page (`link_ticket_page`), conversation
  (`post_message`), memory page with version, before the first one the space
  (`update_memory`), skill with version or space or organisation (`propose_skill`);
  reading tools only name and arguments.
- `POST /api/approvals/{id}/decide` (`decision: approve|reject`, `reason`, `version`):
  only the asking person, and only if she could carry out the effect herself now (the
  tool's action in every affected space, with her own rights; for `assign_ticket` the
  same rule as in the ticket service: assigning a free ticket to oneself or releasing
  one's own assignment needs `ticket.edit`, everything else `ticket.assign`; 403
  `approval.not_permitted`; others who see the release: 403 `approval.not_addressed`).
  409: `approval.decided` (already decided), `approval.expired`, `approval.run_ended`
  (run finished or cancel requested), `approval.version_conflict`. The decision sets the
  run back to `queued` in its transaction (first the run is locked, then the release;
  the expiry locks in the same order).
- On continuing: the fingerprint is computed anew; if it differs, nothing runs and the
  tool result is `approval_stale` (the model can request again). Then the run's rights
  again (grant at the agent, person, agent, action per object): withdrawn →
  `rights_revoked`. Rejected → tool result `approval_rejected` with the reason (framed
  like every result). Expired → stop reason `approval_expired`. If a run ends otherwise
  (cancel), its open releases and questions are `expired`.
- `GET /api/approvals?state=pending` (paged): mine. `GET /api/approvals/{id}`: whoever
  may see the run (like `GET /api/runs/{id}`), else 404 `approval.not_found`; the
  arguments (`args`), `diff_url` and the reason of a rejection (`reason`) only for the
  asking person, for everyone else `null` with `redacted: true` (as in the run view).
  `GET /api/approvals/{id}/diff`: the page now against the content of the call (only for
  the asking person, for page tools). `step` and `call_id` name the call as the run's log
  does. `outcome` says what became of it after the release: `ran` (carried out), `stale`
  (not carried out because an object changed) or `failed` (not carried out: the step ran
  into its lock or statement limit and was rolled back entirely; the model got
  `tool_timeout`); set in the transaction of the call, together with effect and journal
  entry (`failed` in the one that records the time limit as the result), and reported
  live as `card.changed` (outbox `approval.settled`, IDs only). The card shows "Not
  carried out".
- **Questions**: `ask_user` creates `run_question`, posts the question as a card
  (`kind: question`, activity `question`), the run waits.
  `POST /api/questions/{id}/answer` (`text` up to 4,000 characters, `version`) only by
  the asking person (403 `question.not_addressed`; 409 `question.answered`,
  `question.expired`, `question.run_ended`, `question.version_conflict`); the answer
  goes to the model as a framed tool result. Without an answer the run ends with
  `waiting_timeout`. `GET /api/questions/{id}` like releases: question (`question`) and
  answer only for the asking person, for everyone else `null` with `redacted: true` (the
  card in the conversation shows the question to the audience of the place anyway).
- Outbox and live events carry only IDs (`approval.decided`, `question.answered`,
  `message.created` of the card, `notification.created`).
- The responsible person does not step in for the asking one: a run whose person is no
  longer active ends before every tool call with `rights_revoked`, so it never asks.
  Runs of automatic tasks also have an asking person (the owner); if she can no longer carry
  out the automatic task, the automatic task pauses instead of passing on releases
  ([Automations in the worker](#automations-in-the-worker-m7)).

### Limits

| Limit | Value |
|---|---|
| steps per run | `max_steps` on the agent, 1 to 25 |
| runtime per take-up | `max_runtime_seconds` on the agent, 10 to 600 s |
| identical tool call | the third ends the run (`no_progress`) |
| resumptions after a crash | 2, the third ends with `error` |
| waiting for a release or answer | `HERD_AI_APPROVAL_HOURS`, default 72 h, at most 720 |
| handovers | chain depth at most 3 |
| instructions | 20,000 characters |
| conversation history in the prompt | 24,000 characters (the newest 200 messages, then cut by characters; the message that triggered the run always stays, the oldest others go first) |
| tool result in the prompt | 8,000 characters (in full in the journal) |
| external tool | call 60 s (and the run's runtime), answer at most 512 KiB, description in the prompt 1,000 characters; at most `HERD_MCP_MAX_CALLS_PER_RUN` calls sent per run (default 20, 1 to 500) |
| Drive | at most `HERD_DRIVE_MAX_READS_PER_RUN` calls per run that ask Google (default 30); per file 200,000 characters in parts of 7,000; per search 20 hits |
| Mail | at most `HERD_MAIL_MAX_READS_PER_RUN` calls per run that ask a mailbox (default 50); per mail 50,000 characters in at most 12 parts, each with its head in 8,000 characters; per search 20 hits |
| writing mail | at most 10 drafts per run (`draft_mail`); at most `HERD_MAIL_MAX_SENDS_PER_RUN` sends per run (default 5, 1 to 100; every one begun counts, also a refused one); plus the mailbox's limits (`HERD_MAIL_SEND_PER_DAY` in 24 hours, 10 in ten minutes) |
| skill text per `load_skill` | 7,000 characters per part, skill at most 50,000 |
| skills in the context | 25, description 300 characters each |
| memory | 8,000 characters per page, 4,000 characters together in the context |
| answer to a question | 4,000 characters |
| personal agents | `HERD_AI_PERSONAL_AGENTS_MAX`, default 5, 0 to 100 |
| automatic tasks per person | `HERD_AI_AUTOMATIONS_MAX`, default 20, 0 to 1,000 (done and deleted ones do not count) |
| open runs | one per thread, conversation, page or ticket |
| tool step | 5 s waiting for a lock, 20 s per statement (then `tool_timeout` for the model) |

### Environment variables

| Variable | Default | Read by | Meaning |
|---|---|---|---|
| `HERD_RUN_CONCURRENCY` | 4 | worker | runs per worker at a time (1 to 64); for this the worker needs up to this value + 3 database connections |
| `HERD_RUN_LEASE_SECONDS` | 30 | worker | lease of a running run (at least 3), renewed every third; determines how quickly a crash is caught |
| `HERD_AI_APPROVAL_HOURS` | 72 | worker | waiting time for a release or answer (at most 720) |
| `HERD_AI_PERSONAL_AGENTS_MAX` | 5 | API | personal agents per person (0 to 100) |
| `HERD_AI_AUTOMATIONS_MAX` | 20 | API | automatic tasks per owner (0 to 1,000; done and deleted ones do not count) |
| `HERD_SECRET_KEY`, `HERD_SECRET_KEY_PREVIOUS` | – | API, worker | key for `enc:` secrets ([`AI.md`](AI.md#keys)) |
| `HERD_AI_EGRESS_PROXY` | – | API, worker | proxy for provider calls ([`AI.md`](AI.md#outgoing-calls-ssrf-guard)) |
| `HERD_AI_CHECK_TIMEOUT_SECONDS` | 20 | API | time limit for the connection test and the model list |
| `HERD_MCP_ALLOWED_HOSTS` | empty | API, worker | private hosts on which external MCP servers may run (host names or private networks, comma-separated; [`MCP.md`](MCP.md#external-mcp-servers)) |
| `HERD_MCP_CATALOG_DIR` | empty | API | directory with the installation's own catalogue templates (`*.yaml`, in addition to GitHub and GitLab; chart `mcp.catalogConfigMap`; [`MCP.md`](MCP.md#catalogue)) |
| `HERD_DRIVE_MAX_READS_PER_RUN` | 30 | worker | calls of `search_drive` and `read_drive_file` per run that ask Google (1 to 1,000); the next one does not ask (chart `drive.maxReadsPerRun`) |
| `HERD_DRIVE_READ_MAX_BYTES` | 5 MiB | API, worker | the most of a Drive file that is read (take-over as a page, `read_drive_file`; chart `drive.readMaxBytes`) |
| `HERD_MAIL_MAX_READS_PER_RUN` | 50 | worker | calls of `search_mail` and `read_mail` per run that ask a mailbox (1 to 1,000; chart `mail.maxReadsPerRun`) |
| `HERD_MAIL_MAX_SENDS_PER_RUN` | 5 | worker | sends of `send_mail` per run (1 to 100; chart `mail.maxSendsPerRun`) |
| `HERD_MAIL_MAX_BYTES`, `HERD_MAIL_TEXT_FETCH_BYTES`, `HERD_MAIL_PARSE_CPU_SECONDS`, `HERD_MAIL_SEND_PER_DAY`, `HERD_MAIL_ALLOWED_HOSTS` | see [`MAIL.md`](MAIL.md#operation) | API, worker | how the inbox reads and sends mails; the worker reads them alike for the agents' tools and the intake (chart `mail.*`) |
| `HERD_MCP_MAX_CALLS_PER_RUN` | 20 | worker | calls of external tools sent per run (1 to 500); the next one is not sent (chart `mcp.maxCallsPerRun`) |
| `HERD_MCP_RATE_PER_MINUTE` | 120 | API | calls per access token and minute to `/mcp` (chart `mcp.ratePerMinute`; [`MCP.md`](MCP.md#operation)) |
| `HERD_WRITE_RATE_PER_MINUTE` | 120 | API, worker | writes per person and per agent and minute; an agent has its own counter, a writing tool beyond it reports `rate.limited` and writes nothing (chart `writeLimit.perMinute`; [`SECURITY.md`](SECURITY.md)) |
| `HERD_AI_<NAME>` | – | API, worker | provider keys that connections refer to with `env:` |

**Compose:** the keys in the optional file `deploy/compose/ai.env` (template
`ai.env.example`), the others in `.env`; see
[`deploy/compose/README.md`](../deploy/compose/README.md).
**Helm:** `ai.existingSecret` (a Secret whose keys are these variables; goes to API and
worker, never to the migration job), `ai.checkTimeoutSeconds`, `ai.personalAgentsMax`,
`ai.automationsMax` (API), `ai.approvalHours`, `ai.runConcurrency`,
`ai.runLeaseSeconds`, `mcp.maxCallsPerRun` (worker), `mcp.allowedHosts` (API and
worker), `mcp.ratePerMinute`, `mcp.catalogConfigMap` (API). With
`networkPolicy.enabled`, API and worker reach **no provider** until
`networkPolicy.aiEgress` names rules (to the provider, or only to the proxy from
`HERD_AI_EGRESS_PROXY`); for this the chart creates a NetworkPolicy of its own only for
API and worker. Without it connection tests answer `timeout` or `unreachable`, and runs
end with `error`.

### Metrics and alerts

Only processes with a worker export them (the API does not); every worker reads the
counts from the database every 10 s, labels are only enumeration values, never content.

| Metric | Type | Meaning |
|---|---|---|
| `herd_runs_total{reason}` | counter | finished runs of this worker per stop reason |
| `herd_run_duration_seconds` | histogram | duration of a take-up |
| `herd_runs_queued` | gauge | runs in the queue |
| `herd_runs_oldest_queued_seconds` | gauge | age of the oldest queued run |
| `herd_runs_stuck` | gauge | running runs with an expired lease or whose current take-up (`taken_at`) lies further back than any run may; a run that runs again after a long wait does not count |
| `herd_runs_waiting` | gauge | runs waiting for a release or an answer |
| `herd_automation_firings_total{outcome}` | counter | terms of automatic tasks this worker fired (due loop and event rule handler, counted after the commit), per outcome: `started`, `skipped_busy`, `skipped_paused_agent`, `skipped_budget`, `skipped_policy`, `skipped_off_hours`, `skipped_depth`, `paused_owner` |
| `herd_automation_terms_set_aside_total` | counter | terms the due loop of this worker could not fire (their transaction failed) and set aside (since review M7) |
| `herd_automations_due` | gauge | active automatic tasks whose term has come and that no worker has fired yet |
| `herd_automations_oldest_due_seconds` | gauge | waiting time of the oldest due term (0 without one) |
| `herd_automations_paused{reason}` | gauge | paused automatic tasks per reason (`manual`, `owner`, `failing`) |
| `herd_budget_stops_total{scope}` | counter | runs this worker ended at a reached daily budget, per scope (`user`, `agent`, `organisation`); skipped terms count as `skipped_budget` above |
| `herd_calendar_reminders_total{outcome}` | counter | reminders of events the due loop of this worker fired (counted after the commit), per outcome: `sent`, `past` (occurrence over, skipped), `gone` (the person no longer sees the event; deleted), `set_aside` (firing failed, due again after a wait) ([`CALENDAR.md`](CALENDAR.md#reminders)) |
| `herd_calendar_subscription_fetches_total{outcome}` | counter | fetches of calendar subscriptions by this worker's subscription loop (counted after the commit), per outcome: `fetched`, `not_modified` (304), `unchanged` (the first empty answer: nothing written), `failed` (as a code on the subscription), `paused` (the fifth failure in a row), `busy` (write gate full, due again a minute later) ([`CALENDAR.md`](CALENDAR.md#the-fetch-in-the-worker)) |
| `herd_calendar_sync_rounds_total{provider,outcome}` | counter | sync rounds of linked calendars by this worker's sync loop (counted after the commit), per provider (`google`, `caldav`, since M10 Task 21) and outcome: `synced`, `failed`, `failing` (the fifth error in a row), `needs_reconnect`, `throttled` (the provider asked to wait), `busy` (write gate full), `lost` (lease lost) ([`CALENDAR.md`](CALENDAR.md#sync-of-connected-calendars-core)) |
| `herd_calendar_sync_events_total{kind}` | counter | the sync's decisions per event when reading and sending, per kind: `pulled`, `pushed`, `too_old`, `too_large`, `full_read`, `skipped` (with `skipped_*` per reason), `link_refused`, the mirror copies (`copy`, `copy_withdrawn`, `copy_no_longer_due`, `copy_declined`, `copy_decline_later`, `copy_decline_refused`, `remote_deletion_refused`, `remote_deletion_waiting`), since module review M10b `skipped_foreign_copy` and the codes of an object refused by the provider (such as `calendar_sync.copy_id_taken`, `calendar_sync.resource_unmergeable`) and others; never content ([`CALENDAR.md`](CALENDAR.md#sync-of-connected-calendars-core), [mirror copies](CALENDAR.md#mirror-copies-and-invitations-through-the-sync)) |
| `herd_calendar_reminder_lag_seconds`, `herd_calendar_sync_lag_seconds` | gauge | how long the longest-waiting reminder or the longest-waiting account a worker could take has been due (0 without); from the database (since M10 Task 21) |
| `herd_calendar_accounts{provider,state}`, `herd_calendar_links_too_large` | gauge | connected accounts per provider and state (`active`, `needs_reconnect`, `failing`, `paused`) and linked calendars that are too large; from the database (since M10 Task 21) |
| `herd_drive_calls_total{op,outcome}`, `herd_mail_provider_calls_total{provider,op,outcome}` | counter | requests to Google Drive or to mail servers and Gmail, also from the agents' tools (since M11; [`DRIVE.md`](DRIVE.md#operation), [`MAIL.md`](MAIL.md#operation)) |
| `herd_wiki_review_reminders_total` | counter | pages whose review this worker's daily pass reported ([`WIKI.md`](WIKI.md#review-interval-outdated-pages-since-m7)) |
| `herd_wiki_review_spaces_unchecked` | gauge | spaces with a review interval that the pass has not yet seen today (UTC); 0 during the day |
| `herd_external_tool_calls_total{outcome,effect}` | counter | calls of external MCP tools in runs of this worker (since M8), counted after the commit of their step, per outcome (`ok`, `error`: the tool itself reports an error, `refused`: not sent because of a rule, `limited`: the run's limit, `failed`, `timeout`, `unknown`: sent, result not recorded, also if the runtime cut the call off) and effect (`read`, `write`); never server, tool or arguments |
| `herd_external_tool_definitions_left_out_total` | counter | external tools that the limit of 100,000 characters for all external tool descriptions of a model call leaves out of this worker's runs, counted at every start and every continuation of a run (review M8 2, finding G5); never a name |

The metrics of `/mcp`, the OAuth renewal and the catalogue (also from API pods) are in
[`MCP.md`](MCP.md#metrics-and-alerts), those of the calendar from the API (feeds,
import, window, availability) and its alerts `HerdCalendarSyncFailing`,
`HerdCalendarSyncLag`, `HerdCalendarRemindersLate` and
`HerdCalendarSubscriptionsFailing` in [`CALENDAR.md`](CALENDAR.md#operation).

Alerts in the chart's PrometheusRule (with promtool tests):

- `HerdRunsStuck`: `herd_runs_stuck` > 0 for 5 minutes. No worker takes over runs with
  an expired lease; logs `runs.failed`, `runs.renew_failed`, `runs.claim_failed`.
- `HerdRunsQueued`: oldest queued run older than 5 minutes. Workers busy
  (`HERD_RUN_CONCURRENCY`, `max_concurrency`, `requests_per_minute`) or missing.
- `HerdRunsFailing`: more than half of the runs of the last 15 minutes (at least 3)
  ended with `provider_refused` or `error`, for 5 minutes. Usually a key, a quota or the
  network clearance: test the connection in the AI administration.
- `HerdAutomationsLagging` (since M7): the oldest due term has been waiting for over 3
  minutes, for 5 minutes. The due loop does not keep up (many terms at once with few
  workers, see the [fact sheet](STECKBRIEF.md#automatisierung-m7) (German): 1,000 at
  once took about 100 s with one worker) or fails again and again on a round
  (`automations.pass_failed`, such as the database unreachable; a single term that fails
  is set aside: `automations.term_failed`). A worker of an older release cannot fire
  regular checks and event rules. Remedy: more workers, read the log.
- `HerdAutomationsFailing` (since M7): at least 5 more automatic tasks paused within an hour
  because of three failures in a row. Usually a common cause (provider, key, tool; see
  `HerdRunsFailing`); afterwards the owners or those who manage the spaces resume them.
- `HerdExternalToolsFailing` (since M8): more than half of the external calls sent in
  the last 15 minutes (at least 3) failed or ran into the time limit, for 5 minutes;
  held-back ones (`refused`, `limited`) do not count. Test the server in the AI
  administration, read `mcp.tool_call` in the worker's log; the other MCP alerts in
  [`MCP.md`](MCP.md#metrics-and-alerts).
- In addition, as before, `HerdWorkerAbsent` (also covers "no worker fires
  automatic tasks": then the gauges are missing), `HerdWorkerStalled`, `HerdNotReady`.

There is no alert for waiting runs whose deadline has passed without the run loop having
ended them (`HerdRunsWaitingExpired`): no metric counts such runs (`herd_runs_waiting`
counts all waiting ones). The loop ends them in every round (about every second); if it
stops, `HerdWorkerAbsent` or `HerdWorkerStalled` reports the worker.

The runs and the due loop do not count towards the worker's readiness (`/ready`): a slow
provider should not make the worker look hung.

### What is stored where

| What | Where |
|---|---|
| agent, tool entries, the agent's skills | `agent`, `agent_tool`, `agent_skill` |
| run and journal | `run`, `run_event` (prompts, model answers, tool arguments and results in full), `run_cancel_request` |
| releases and questions | `approval` (arguments, fingerprint, decision, `outcome` `ran`/`stale`/`failed`), `run_question`; the cards as messages `kind: approval|question` |
| answers, comments | messages `kind: agent` (`client_id` = run) |
| usage | `usage_record` per model call ([`AI.md`](AI.md#usage-apiaiusage)) |
| proposals | `page_proposal`, `skill_proposal` |
| skills | `skill`, `skill_version` |
| memory | ordinary wiki pages, assignment in `agent_memory` |
| automatic tasks and their log | `automation` (task or checklist, term, state, failures in a row, for a regular check interval and active hours, for an event rule kind, filter and quiet time), `automation_firing` (per term: outcome, run, the task of the run started, whether a regular check answered `HEARTBEAT_OK`); the run names its automatic task (`run.automation_id`); activities about paused automatic tasks (`notification.automation_id`); the events an event rule took up (`automation_event`: object, IDs, depth, the term that took them); the run that caused an event (`event_outbox.run_id`) |

Runs and their journal are not deleted automatically; they go with their conversation
or ticket (a deleted automatic task keeps its runs). Content is never in logs, outbox,
`NOTIFY` or metrics: there are only IDs, counters and codes there.

### Retention

The automatic tasks' log grows with every term (`automation_firing`) and every event taken
up (`automation_event`). The due loop of every worker deletes once a minute, in batches
of at most 1,000 rows (one transaction each, rows of another worker skipped):

- events taken up 7 days after their term (`EVENT_RETENTION`);
- terms after 90 days (`FIRING_RETENTION`), with their events (index on
  `automation_firing.fired_at`, migration `a3d5f7b9c1e2`);
- never a term whose run is still open, and never its events (the run reads its task
  from the term, the rule "not on its own effect" its events); never an event that a
  rule overdue now is about to fire (after an outage, say);
- waiting events of a deleted rule, and those taken up more than 7 days ago
  (`automation_event.taken_at`) while the rule is paused, its terms start no run for
  that long or more waits than its turns take. A term counts the waiting events in SQL and reads only the
  identifiers it tells (at most 20); kind, count and these identifiers are copied for the run
  into the term's row on firing, every resumption reads this copy, never the rule;
- the call rows of `/mcp` (`mcp_call`, see [`MCP.md`](MCP.md#usage-per-token)) after
  90 days (`MCP_CALL_RETENTION`; index on `mcp_call.created_at`, migration
  `729e9c8f5547`);
- rows whose time has run out (`app/worker/upkeep.py`, since M9): ended sign-in sessions
  an hour after their end, OAuth and OIDC flows on expiry, collab grants an hour after
  expiry, rate-limit hits after their window (60 s), rate windows of the AI connections
  an hour after their start. The modules keep cleaning up by themselves along the way
  (on signing in, on the next flow, on the next grant); the due loop catches what nobody
  comes back to.

The periods are in the retention catalogue `app/core/retention.py` (one rule per table,
see [`BACKUP.md`](BACKUP.md#retention-per-table)), not settings. Consequence: an
automatic task that has not fired for 90 days no longer shows a last run (its runs stay in
the run list).

### API overview

- Runs, releases and questions: [Run view and cancelling
  (API)](#run-view-and-cancelling-api), [Releases and questions
  (API)](#releases-and-questions-api); who reads a run: [Runs in
  detail](#runs-in-detail).
- Agents, tools, skills: [Administration](#administration); page proposals:
  [`WIKI.md`](WIKI.md#proposals-since-m6).
- Answer to sending a message: `agent_run: {id, reason, agent_id}` or `null`; reasons
  without a run: `ai.unavailable`, `agent.paused`, `agent.draft`,
  `agent.responsible_inactive`, `agent.connection_unavailable`,
  `agent.personal_disabled`, `agent.external` (an external agent, M8),
  `run.thread_reply`, `run.waiting`.
- Automatic tasks: [Automations API (M7)](#automations-api-m7); budgets:
  [`AI.md`](AI.md#budgets-apiaibudgets-aimanage).
- Live: `run.progress` (`conversation_id`, `run_id`, `step`), `card.changed`,
  `proposal.changed`, `skill_proposal.changed`, `automation.changed`
  (`automation_id`, `space_id`), activity reasons `approval`, `question`,
  `run_stopped`, `proposal`, `skill_proposal`.

### Known limits

- **A step beyond its lease does not count for `max_concurrency`** (M6, kept as a limit
  with M9): if a step holds its run's row longer than the lease
  (`HERD_RUN_LEASE_SECONDS`, 30 s; a step may wait up to 5 s for locks and compute 20 s
  per statement), `lease_until` lies in the past until the commit, and claiming a further
  run on the same connection does not count it; so the connection can briefly serve one
  run more. Nobody takes up the run itself (its row is locked). An exact count would have
  to recognise locked rows; counting expired runs without a lock as running too would let
  a crashed run block its own resumption. Tool steps take milliseconds to seconds, so it
  stays that way.
- **Cancelling during a step** (M6, since M7 with a short lock limit; kept as a limit
  with M9): the cancel waits at most 0.5 s for the run's row
  (`REASSIGN_LOCK_TIMEOUT_SECONDS`). If a step holds it longer (completion of a step
  under load, a long tool step), it answers 409 `conflict.retry` with `Retry-After: 1`
  and writes nothing; the web interface asks again once by itself, an API caller has to
  do so itself. A cancel that reaches into the running step does not exist: it takes
  effect before the next step or in the completion.
- **Usage is counted too low in two rare cases**, never twice: a provider call of a
  worker that crashes afterwards or loses its lease is paid but not booked; and if, on
  the completion of a step, both storing the step and booking afterwards in a transaction
  of its own fail, this one call is missing ([`AI.md`](AI.md#usage-apiaiusage)).
- **Releases go only to the asking person**, also for automatic tasks (the owner). There is
  no substitute through the responsible person (specification 5.4, changed in M7): if
  the owner can no longer carry out the automatic task, it pauses, and someone takes it over
  explicitly. If the asking person is no longer active, a running run ends before the
  next tool call with `rights_revoked`.
- **Automatic tasks (M7):**
  - A rule does not react to its own effect only if its run concerns the same object;
    the effect on another object can trigger it again, until depth 3 ends the chain.
  - Filters of `ticket.created` read the ticket at delivery; a tag set only afterwards
    does not count.
  - A paused event rule misses the events of its pause.
  - A daily budget can be exceeded by one model call per run running at the same time; a
    euro limit applies only to calls with a stored price.
  - The due loop shares the event loop with the runs; many terms due at the same time
    come one after another per worker (1,000 in about 100 s with one worker).
  - The budget check with an organisation budget reads every usage row of the day (with
    100,000 rows about 60–80 ms per model call, fact sheet); there is no daily sum.
  - An automatic task in a direct message pauses as soon as the owner is no longer alone
    there with the agent.
  - A deleted automatic task does not cancel its open run (that is done in the run view).
- **Skills are only their SKILL.md**: additional files (references, templates, scripts)
  are not taken over on import, and fields such as `license` are lost on export.
- A run waiting for a release holds its thread (or the conversation or ticket) for up to
  72 hours; mentions there answer "run waiting" for that long.
- If a tool is blocked during the wait, the resumption no longer offers it; the replayed
  call does not run, but the run can still finish.
- **A tool step that runs into a database time limit** (lock or statement) is rolled
  back and booked as a timeout; what the tool had noted in memory as read before stays
  there (whole-app review G2-2). If a later call reads the same, the journal does not
  note it again. As long as the run continues in the same worker, the notes hold; after a
  lost worker one may be missing (such as the draft mark). Rare (a time limit between
  reading and committing), so it is left as it is.
- A run that began before its owner's assignment changed finishes with the old
  connection, but already counts for `max_concurrency` at the new one (the count reads
  the connection that is now on the agent).
- For agents from other systems (agentskills.io) scripts in skills are only text; there
  is no tool that executes code.

### Rolling update (from M5, M6 and M7)

So far no release with M5, M6 or M7 has been published; the notes apply as soon as one
follows an older one. All migrations only expand, but:

- New enumeration values come into being only with this release: state `waiting`, stop
  reasons `cancelled`, `waiting_timeout`, `approval_expired`, message kinds `approval`
  and `question`, version source `agent`, activity reasons `proposal`, `approval`,
  `question`, `run_stopped`, `skill_proposal`, release outcome `failed` (migration
  `a1c3e5f7b9d2`, only the check widened), agent level 4 (M8, migration
  `f4c6e8a0b2d4`, only the check widened; the previous release reads the level as a
  number), runs without a triggering message (ticket runs), system notices as answers in
  channel threads. A pod of the previous release does not read such rows (version list,
  activity, run view fail there) until it is replaced.
- M7: stop reason `budget` (migration `e7a9c1b3d5f7`, only the check widened, plus the
  new table `ai_budget` and an index). A pod without M7 never writes it and checks no
  budgets; run view and run list fail there on such a run until it is replaced.
- M7, run of an automatic task (migration `f2a4c6e8b0d1`): pause reasons `owner` and
  `failing`, log outcomes `skipped_budget` and `skipped_policy`, the activity reason
  `automation` (without a conversation) and system entries `automation.started` at the
  top of a channel (the messages' trigger function admits them if they name a term of an
  automatic task of this channel). A pod of the previous release writes none of this; its
  activity view fails on such an entry, and a worker without the run of automatic tasks ends
  their runs after its attempts with `error`. Automatic tasks come into being only with this
  release (administration API); replace workers promptly.
- M7, heartbeats (migration `c665b1a02d23`): the kind `heartbeat` with interval and
  active hours, the outcome `skipped_off_hours` and `automation_firing.heartbeat_ok`. A
  worker of the previous release that grabs a due heartbeat fails on computing the term;
  the transaction is rolled back and the term stays due until a worker of this release
  fires it.
- M7, event rules (migration `5e2b9c7d4a18`): `event_outbox.run_id`, the kind `event`
  with its fields, `automation_event` and the outcome `skipped_depth`. A pod of the
  previous release does not write `run_id` (its runs then cause events without depth)
  and does not have the handler; a worker of the previous release that grabs a rule with
  waiting events fails on computing the term, and the term stays due. Replace workers
  promptly.
- M7, administration API (migration `8c4e1a7f3b26`): the state `deleted` (only the
  checks widened). A pod of the previous release does not know it: its loop and its event
  rule handler do not grab a deleted automatic task (it is not active), but its activity view
  still lists entries about deleted automatic tasks. A downgrade deletes deleted automatic tasks
  for good.
- M7, review interval (migration `d4f6b8a0c2e4`): fields on space and page, the activity
  reason `review_due` ([`WIKI.md`](WIKI.md#review-interval-outdated-pages-since-m7)); the
  activity view of a pod of the previous release fails on such an entry until it is
  replaced.
- M7, retention (migration `a3d5f7b9c1e2`): only an index. A worker of the previous
  release deletes nothing from the log; the first worker of this release catches up on
  it.
- M7, fixes after review (migration `b7e9c1d3f5a7`): new columns
  `automation.term_errors`, `automation_firing.event_type/event_count/event_objects`,
  `automation_event.taken_at` (with defaults or empty). A pod of the previous release
  does not write them: a run whose term an old worker fired and that a new one takes up
  gets only the task, no events named.
- M7 in summary: replace workers first and promptly. A worker of the previous release
  grabs terms it does not know and rolls them back (they stay due until a new worker
  fires them); `HerdAutomationsLagging` reports it if it takes long. During the rollout
  API pods of the previous release cannot show activities about automatic tasks, about the
  review interval and runs with stop reason `budget`.
- The migration of the lanes (`b2d4f6a8c0e1`) replaces the index "one run in the queue
  per conversation" that a release before it relies on when queuing
  (`ON CONFLICT (conversation_id)`): as long as such an API pod runs, direct messages to
  agents and mentions through it fail. So carry the rollout through promptly (or stop old
  API pods before starting the new ones).
- A worker of the previous release does not work off runs it does not know (waiting
  ones, ticket runs); it should not keep running beside new workers.
- After 1.3.0, setting agents up (migration `d3b7f1a5c9e2`): `agent.reads_open_spaces`
  (default on), `automation.watch_space_id`, three more event kinds. A process of the
  previous release still reads the open spaces for an agent whose switch is off, passes
  none of the new events on and cannot list a rule of a new kind. Switch open spaces off
  and make such rules only once every process runs the new release.
- M8, personal mark (migration `5b7d9f1a3c6e`): the event kind `mark` (only the check
  widened). The journal replay of a worker of the previous release skips it; the run
  view of an API pod of the previous release fails on a run with `mark` (500) until it
  is replaced. From this release on the run view (API and interface) skips every event
  kind it does not know (review M8 3, finding H6).
- M8, "Start afresh" (migration `f3a7c9e1b5d8`): the column
  `conversation.fresh_start_at` (nullable, without rewriting). A worker of the previous
  release does not read it and keeps giving runs the whole history (the mark then holds
  as before) until it is replaced; only an API pod of this release sets the cut.
- M8, text of the release cards (migration `9e4b6d2f8a17`, data only): every release
  card already written in the conversation afterwards carries only the name of its tool,
  like new cards (review M8 5, finding L1); the old texts are not kept, a downgrade does
  not restore them. Repeatable. A worker of the previous release still writes new cards
  with the old summary until it is replaced.

### How to recognise problems

- **Agent does not answer, the "is working" card stays:** `herd_runs_queued` and
  `herd_runs_oldest_queued_seconds` (is a worker running? `HerdWorkerAbsent`), then
  `herd_runs_stuck`. In the run view state and attempts.
- **Runs end with "Provider refused" or "Error":** test the connection in the AI
  administration; check the network clearance (`networkPolicy.aiEgress`) and proxy;
  `HerdRunsFailing`.
- **"Stopped by a space's AI policy" (`policy_blocked`):** a space read does not admit
  the agent's connection, or a page read (also the page in whose thread the question was
  asked) is locked for AI; this is intended ([`AI.md`](AI.md)).
- **Many waiting runs** (`herd_runs_waiting`): releases are left lying; the asking
  people's "Releases" list shows them.
- **Automatic task does not run:** the automatic task's log (skipped with a reason?), its state
  (paused with a reason?), then `herd_automations_oldest_due_seconds` and
  `automations.pass_failed` in the workers' log. "Skipped: a daily budget was reached":
  the budgets in the AI administration; the day's usage is shown there.
- Logs of the runs: `runs.claim_failed`, `runs.failed`, `runs.renew_failed`,
  `runs.metrics_failed` (with run ID and error class, never content), plus
  `ai.provider_call` (path, state, duration) on connection tests. The HTTP clients
  (`httpx`, `httpcore`, `hpack`, `httpx2`, `httpcore2`, `openai`) stay at WARNING even
  with `HERD_LOG_LEVEL=DEBUG`, because otherwise they log the providers' header lines.
