# The AI chat

**English** · [Deutsch](de/CHAT.md)

The AI chat is the direct way to the AI: open it, ask, get an answer. Nobody has to create
or choose an agent for it. It reads documents, knows the knowledge of the app and can
work with tickets, calendars, mail and the rest, as far as the administration allows it and
the person asking may do so herself.

It is **on from the start** for everyone who has an AI model assigned. What people ask and what
the chat reads for them goes to the AI provider the administration connected; before that there
is no model and no answer. The administration can [switch the chat off](#for-the-administration)
at any time.

![The AI chat: an answer that names its page, and an Excel file made on request](images/tour/en/62-ai-chat.webp)

## For people

"AI chat" stands in the sidebar for everyone who has an AI model assigned. It opens on a
start page with a text field: write your question, attach files if you like, and send it. The
chat is made with this first message and takes its title from it. "New chat" leads back to
this page. You can rename a chat and delete it; deleting removes its messages for good.

What the chat can do for you is listed on the start page, with a few questions to begin with.
It names only what is there for you now: mail, for example, only once you opened a mailbox of
yours for AI, Google Drive only where files are linked. A click writes one of the questions
into the field, where you can finish it before you send it. Useful to know:

- **It never sees more than you do.** It reads with your memberships. Spaces, pages and
  files locked for AI stay hidden from it, for you as for everyone.
- **It asks before it changes something**, unless the administration set it otherwise: a
  card in the chat shows what it is about to do, and you release or refuse it. Inviting
  people from outside always waits for your release, and so does sending mail.
- **Your chats are yours.** Nobody else sees them in a list. An administrator can open one
  only through the inspection, which is logged and shown to you, as for direct messages.
- **Not every model can look things up.** If yours cannot use tools, the start page says so:
  the chat then answers only from what the model knows itself and what you write.
- **When the chat is switched off**, the entry in the sidebar stays as long as you have chats:
  you can still read and delete them. The same holds when no AI model is assigned to you any
  more; you cannot go on writing then.

### Documents

Attach files with the paperclip, by dropping them or by pasting them. They are uploaded to
your own space (page "Files"), which only you see, and linked in the message. Before you send,
each file says whether the AI you chat with can read it:

- Text, Markdown, CSV and HTML files work everywhere.
- **PDF, Word, Excel and PowerPoint** files (`.pdf`, `.docx`, `.xlsx`, `.pptx`, up to 25 MiB)
  work everywhere too: the chat reads their text and tables. It does not see pictures and
  charts, and a table in a PDF arrives as lines of text.
- **Scans**, PDFs that are only pictures of pages, need the optional conversion service, which
  recognises text: [PDF and Office files](WIKI.md#pdf-and-office-files-the-role-convert). A
  file with a password cannot be read; save it without one first.

Taking a file out of a message leaves it in your space. You delete it there, under "Files".
If [an agent keeps a wiki](WIKI-CARE.md) in your space, it does not take these files in; put a
file on the page "Sources" for that.

### Word and Excel files

Ask for a file and you get one: "Put this together as a Word file", "Make me an Excel table of
these costs with a total". The answer holds the link to open it.

- **Word files** have real headings, lists and tables, so you can go on working with them and
  give them your own look.
- **Excel files** calculate with formulas, not with fixed numbers: change a value, and the
  total follows. Amounts, percentages and dates are set as such.
- The file lies in your own space, on the page "Files", which only you see. Name another space
  or page, and the chat asks you before it puts the file there.
- To change a file, say what should be different: the chat makes a new one. It does not change
  a file you already have, and it makes no charts, pictures, PDF or PowerPoint files.

Check figures and statements before you pass a file on, as with every answer of an AI.

### Asking AI agents

If it is allowed, the chat can ask your [AI agents](AI-AGENTS.md): "Ask Hilda how we handle
returns." Your question and the agent's answer then stand in your direct message with that
agent, and the chat waits for it and goes on with the answer. It asks only agents you may
address yourself. If it has read something before that not everybody may see, you release the
question first. You also release it when the agent [works on its
own](AI-AGENTS.md#agents-that-work-on-their-own): it may change things without asking you
again, and the card says so. Does the agent need a release from you first, or longer than 15 minutes,
the chat tells you where the answer will appear. While it waits, the chat and its run say for
which agent.

While the chat waits, a further message of yours there is taken up once it is done.

## For the administration

![Administration: the AI chat with its switch and what it may do in each area](images/tour/en/65-ai-chat-settings.webp)

The chat is on without anybody setting it up; "Administration → AI chat" (right
`agent.manage`) changes what it may do and switches it off or on again. Your choice stays
through every update. An area that is new with an update is set as the others are at first; if
you had switched an area off, the new one starts switched off too. You need an AI connection and a model for
the people who are to chat: [Connecting a language model](AI.md#connecting-a-language-model).
Everyone chats with the model assigned to **them**; usage and
[budgets](AI.md#budgets-apiaibudgets-aimanage) count for them as always.

What you allow below needs a model that can use tools; whether it can is set at the
[AI connection](AI.md#connecting-a-language-model). With any other model the chat only talks,
and its start page says so.

Set the name, notes that hold in every chat (tone, abbreviations) and, per area, what the
chat may do:

| Area | Read | Change |
|---|---|---|
| Knowledge and files | search, pages, files | propose changes, change pages, make Word and Excel files |
| Tickets and tasks | search, read | create, comment, set the status, assign |
| Calendar | events, free times | propose, create, change events, invite |
| Mail | the person's own mailboxes she opened for AI | draft, send (always released) |
| Google Drive | linked files | – |
| Channels | read the channels the person reads | write messages |
| Whiteboards | what stands on them | suggest notes, which people take over |
| Asking agents | – | ask |
| Memory | – | keep notes in the person's own space |

The settings mean:

- **Off**: the chat has no tool for it, and the search shows it no hits of that kind.
- **Read only**: it finds and reads, and changes nothing.
- **Asks before every change**: proposals and drafts are made at once, every change waits for
  the person's release. A Word or Excel file for her own space is made at once, one for another
  space waits. This is what everything is set to at first.
- **Without asking**: it changes things right away when asked to, within the person's rights
  and the rules of each space.

Below, the skills and, folded, the single tools are for finer settings: assign [skills](AI-AGENTS.md#skills),
or release tools of connected [MCP servers](MCP.md). If you set a single tool, its area shows
"Set one by one" until you choose a setting for the area again.

Switching the chat off deletes nothing: people can still read and delete their chats, but
get no answers. The same holds for a person who has no AI model (any more): they read and delete
their chats but cannot go on writing, and the chat says why. Changes to the settings are in the audit log ("AI chat set").

When you update from 1.3.0 with several app processes side by side, let people use the chat only
once every one of them runs the new release: a process of 1.3.0 shows the AI chats among the
direct messages.

## Keeping knowledge from AI

These locks hold for the AI chat, the agents, the search by meaning and connected programs
alike. They do not change what people see.

| What | Where |
|---|---|
| A whole space, with its pages, files, tickets, calendars and messages | when creating the space "Lock for AI", later in the space's settings under "AI policy" |
| A page, on request with everything below it | "More actions → Lock for AI" on the page (moderators) |
| A single file | the lock beside the attachment |
| A Google Drive link | the lock at the link; it holds for that file in every space |
| Your mailbox | is closed for AI until you open it in your profile |

A new page below a locked page is locked from the start, and so is a page moved,
imported or brought back from the trash there. A
locked space carries a sign with words in the list of spaces and on its pages.

A space can also be open only for AI that runs on your own machine ("only certain
locations"): see [AI policy](AI.md#ai-policy-per-space-and-ai-lock).

What a lock cannot do: take back what the AI read before it was set. Earlier answers stay in
the chats and conversations where they were given; an agent no longer gets to read them if
they came from a space that is locked now.

## How it works

The chat is a built-in agent (`agent.assistant`, one per organisation) on the same run loop
as all [agents](AI-AGENTS.md): rights, locks, budgets, releases, the run journal and going on
after a lost worker are the same. It differs in three things: it runs on the asking person's
model, it reads with her roles (never with an administrator's power over other spaces), and
it is no colleague: it stands in no directory, cannot be mentioned, given a ticket or an
automatic task, and is not reachable through `/mcp`.

A chat is a conversation of the person with it (`conversation.chat`). Routes:
`GET /api/assistant`, `GET|POST /api/assistant/chats`, `PATCH|DELETE
/api/assistant/chats/{id}` and `GET|PUT /api/admin/assistant`; messages, live delivery and the
run view are those of every conversation. The areas are stored as the agent's entries per tool
(`agent_tool`) and read back from them.

A question to an agent carries what the chat has read. So it is asked only if that may go to
the agent's connection. When the chat read something of the person's own (calendar, mailbox),
something from outside, a draft or a space not open to everybody, she releases the question
first.

What the chat had read is stored with the question (`question_reads`: ids only, deleted with the
message) and judged at every step of the asked agent, and again in every later run that is given
the question from the history of that direct message. So these hold even after the chat was
deleted:

- If a space the chat had read is not open to the asked agent's model, or was locked since, or a
  page or file of it was locked for AI or put into the trash, the agent does not get the
  question. A release does not change that: it decides who may read the text, never what a
  model may be given.
- Without a release the agent writes nothing from it to where others read who may not see what
  the chat had read.
- An answer that rests on such a question is not handed out over `/mcp`; it stands in the app.
