# Whiteboards

**English** · [Deutsch](de/WHITEBOARDS.md)

On a whiteboard a team collects ideas together: sticky notes on endless paper, sorted into
frames and joined with arrows if you like, with pictures beside them. You vote on them with a
thumb or a star, and show the frames one after another like a presentation. Everybody who has
it open sees the others' changes within a second or two. Agents and the AI chat can read a whiteboard and suggest notes.

![A whiteboard with ideas for the kick-off: two frames with notes, joined by an arrow](images/tour/en/56-whiteboard.webp)

Whiteboards are **switched on** after the installation.

## For people

"Whiteboards" in the sidebar lists the boards of all your spaces, those changed last first, and
every space has a tab "Whiteboards" with its own. Whoever may write in the space (authors
and above) makes one with "New whiteboard"; whoever may read the space may look at it.

### Notes, text, frames and connections

- **A note**: double-click an empty place and write. Or press "Note" at the bottom.
- **Text** is writing without paper, for a heading or a remark.
- **A frame** is an area with a name. What lies in it moves with it, smaller frames too.
- **A connection** is an arrow: point at a note and drag from one of the dots at its edge to
  another one. "Connect" does the same with two lists. A double click on the arrow writes
  words on it. To lead an arrow elsewhere, click it and drag one of its two ends onto another
  thing; "Change ends …" in the bar does the same without a mouse.
- **A sticker** is a large sign, such as 🎉, ❓ or 💡: press "Sticker" and choose one.
- **A picture**: press "Picture" and choose one or several files, drag them onto the board, or
  paste a picture with Ctrl+V (Cmd on a Mac). "Change description" says in a line what it
  shows, for people who do not see it and for agents.

Click a thing to select it. The bar above then offers its colour, connecting, bringing it to
the front or the back, and deleting. A click with Ctrl (Cmd on a Mac) adds another thing, and
dragging with Shift selects all in an area. What you deleted comes back with "Undo" in the notice at the bottom. You move the board by dragging its empty
area, and zoom with the mouse wheel or the buttons at the left.

To make a selected thing larger or smaller, pull one of its four corners or a side; you need
not hit the corner exactly. If it is very small on your screen, the corners stand a little
outside it, so that you can still move it. Pictures and stickers keep their proportions.

### Voting

Select a note, a picture or anything else and press 👍, 👎 or ⭐ in the bar above; the smiley
next to them holds more: heart, smile, celebrate, thinking and surprised. The signs then stand
at the lower edge with their number. Press one there to join in, and press again to take your
vote back. Everybody who may read the board may vote, once per sign and thing. The board shows
how many voted, not who.

The button "Result of the vote" at the left shows a ranking for each sign; a click on a line
takes you to it. For a new round authors press "Reset votes …" there: that deletes everybody's
votes on this board and cannot be undone.

### Showing frames like a presentation

"Play frames" at the left shows one frame after another on the whole screen, row by row from
top left to bottom right. As soon as there are two frames, the small number before each name
says when it comes. For another order, select a frame and choose its place in the bar above;
the others move up. "Play all frames as they lie again" beside it goes back to the order in
which they lie. The order holds for everybody. To show only some of them, select those first; if you select a single
one, it starts there. Turn the page with the arrow keys, the space bar or the buttons below, and
end with Escape. While it runs nothing can be moved or written by mistake, but you can vote:
click a thing and choose a sign below. Frames that lie within another frame are shown as part of
it. Everybody plays on their own screen; the others do not follow along.

![One frame of the whiteboard on the whole screen, with the buttons to turn the page](images/tour/en/57-whiteboard-playing.webp)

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

- A board holds up to 1,000 notes, texts, frames, stickers and pictures (100 of them pictures)
  and 2,000 connections; a space up to 100 boards; a note up to 2,000 characters. With the
  deleted ones, which can come back for 30 days, it keeps at most 200 pictures.
- Pictures are made smaller in your browser before they are sent (at most 1,600 pixels a side)
  and stored without place and camera data. What is transparent becomes white, and moving
  pictures stand still. They are stored with the board, not under "Files".
- Authors delete the boards they made themselves, moderators every board of the space.
  "Undo" right afterwards brings it back; after 30 days it is gone for good.
- On a phone you can read, move about, add notes and write.
- The search does not find words on whiteboards yet, and there is no export and no
  drawing by hand.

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
