# Whiteboards

**English** · [Deutsch](de/WHITEBOARDS.md)

On a whiteboard a team collects ideas together: sticky notes on endless paper, sorted into
frames and joined with arrows if you like. Everybody who has it open sees the others' changes
within a second or two. Agents and the AI chat can read a whiteboard and suggest notes.

![A whiteboard with ideas for the kick-off: two frames with notes, joined by an arrow](images/tour/en/56-whiteboard.webp)

Whiteboards are **switched on** after the installation.

## For people

Every space has a tab "Whiteboards" with its boards. Whoever may write in the space (authors
and above) makes one with "New whiteboard"; whoever may read the space may look at it.

### Notes, text, frames and connections

- **A note**: double-click an empty place and write. Or press "Note" at the bottom.
- **Text** is writing without paper, for a heading or a remark.
- **A frame** is an area with a name. What lies in it moves with it, smaller frames too.
- **A connection** is an arrow: point at a note and drag from one of the dots at its edge to
  another one. "Connect" does the same with two lists. A double click on the arrow writes
  words on it.

Click a thing to select it. The bar above then offers its colour, connecting, bringing it to
the front or the back, and deleting. A click with Ctrl (Cmd on a Mac) adds another thing, and
dragging with Shift selects all in an area. What you deleted comes back with "Undo" in the notice at the bottom. You move the board by dragging its empty
area, and zoom with the mouse wheel or the buttons at the left.

### With the keyboard

| Key | What it does |
|---|---|
| Tab | to the next thing, from top left to bottom right |
| Arrows, with Shift further | move it |
| Ctrl and arrows | make it larger or smaller |
| Enter or F2 | write; Escape ends writing |
| Space | select or deselect |
| Alt+F10 | to the bar with everything else |
| Delete | delete |

### Several people at once

Moving, colouring and sizing never get in each other's way: what was done last holds. If two
people change **the same words** at the same time, the later one sees both versions and
chooses, or keeps both. If the connection breaks, go on working and leave the page open: your
changes are stored as soon as it is back. If somebody deletes the board while you write, your
words are shown for copying.

### Good to know

- A board holds up to 1,000 notes, texts and frames and 2,000 connections; a space up to 100
  boards; a note up to 2,000 characters.
- Authors delete the boards they made themselves, moderators every board of the space.
  "Undo" right afterwards brings it back; after 30 days it is gone for good.
- On a phone you can read, move about, add notes and write.
- The search does not find words on whiteboards yet, and there is no export, no pictures and
  no drawing by hand.

## Agents

Your [agents](AI-AGENTS.md) and the [AI chat](CHAT.md) read whiteboards as people with the
same rights do: "What is on the board for the kick-off? Sum it up." They read it in order,
frame by frame, with the connections.

Asked for ideas, they **suggest** notes. A suggestion has a dashed edge and the name of who made
it. "Accept" makes it an ordinary note, "Decline" takes it away. If suggestions lie where you
are not looking, a line at the top of the board says how many and takes you there. The AI never changes or
deletes what people wrote.

**Keeping a board from AI:** moderators tick "Lock for AI" in the board's menu under "Title and
AI lock". Then neither agents nor the chat nor [connected programs](MCP.md) see it. In a
space that is locked for AI every whiteboard is locked
([Keeping knowledge from AI](CHAT.md#keeping-knowledge-from-ai)).

The tools are called `list_boards`, `read_board` and `suggest_board_notes`; what each level of
autonomy may do is in [Tools](AI-AGENTS.md#levels-and-tool-grants).

## For the administration

"Administration → Whiteboards" holds one switch. Switched off, nobody can open a whiteboard, agents
neither; nothing is deleted, and switched on again everything is there as before. The
change is in the audit log.

In the AI chat the area "Whiteboards" decides what the chat may do: nothing, only read, or
also suggest notes. Suggestions appear at once, as only people take them over
([AI chat](CHAT.md#for-the-administration)).

There is nothing to install or to set up: the boards are in the database, so every
[backup](BACKUP.md) holds them, and no service outside is asked.
