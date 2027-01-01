# A wiki that AI keeps

**English** · [Deutsch](de/WIKI-PFLEGE.md)

Usually an AI looks through your documents anew for every question. Here it does the work once:
an agent reads your sources, writes linked pages from them and keeps those pages current.
The idea is [Andrej Karpathy's](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

![The dialog "Have AI keep this wiki": the agent writes itself or makes proposals](images/tour/en/63-wiki-care.webp)

## For people

### In your own space

1. Open "My space" → "Actions for this space" (the three dots) → "Have AI keep it …".
2. Choose how it works: **it writes itself** (changes are in the wiki at once, each a version
   you can take back) or **it makes proposals** (each page waits until you accept it;
   an accepted new page is a draft at first, which you publish).
3. "Set up". Then put files or notes on the page "Sources".

The agent begins about a quarter of an hour after it was set up, and after every change. It
tells you in a direct message what it did. Once a week it checks the whole wiki for contradictions,
outdated statements, pages nothing links to and gaps.

### Much at once

- **Many files or pages:** it takes in four in a run and goes on by itself with the others, a
  quarter of an hour later each time. Forty take about two and a half hours.
- **An import** (Markdown, Obsidian, Open Knowledge Format): it begins about a quarter of an hour
  later, once. It takes in the first few pages or sources and tells you how many are left. "Run now"
  at the task "Check the wiki …" under "Automatic tasks" goes on at once; otherwise the next weekly
  check does.
- Files and changed pages it cannot take in because the AI budget of the day is used up wait for the
  next day, for at most a week. An import that meets a used-up budget waits for "Run now" or the
  next weekly check.

### Files put down in passing

What you attach to the [AI chat](CHAT.md) or drop among a space's files lies on the page "Files".
The agent does not take that in. If a file is to go into the wiki, put it on the page "Sources".

You need AI switched on for you, and the organisation must allow personal agents.

It reads what others wrote and can be misled by it: what follows from that is under
[What it does not do](#what-it-does-not-do), and the dialog says so before you set it up.

### For a team or the whole company

The same menu in a shared space. It is set up by whoever manages both the space and the
agents. For the whole company use an open space, which everybody reads. If the agent writes
itself, the space from then on takes direct changes from the agents that are members there;
the dialog says so before. The same holds for your other agents in your own space.

The agent works with the rights of the person who sets it up, so that person must be a member of
the space. An admin who is none is told so and led to the members.

Everyone who reads the space sees above its pages "An AI keeps this wiki.", also without AI of
their own; whoever may change the care opens the dialog from there.

### The four pages

| Page | What it is for |
| --- | --- |
| Wiki care rules | How the wiki is built. Read before any work: change it when something should go differently. |
| Index | Every page by topic, one sentence each. |
| Wiki care log | What was taken in, changed or checked, and open questions. |
| Sources | Your files and notes. The agent does not change this page or what lies below it. |

A page that is there already with one of these titles is taken over: the text stays, and the
agent goes on writing the index and the log. One locked for AI must be unlocked or renamed first.

### What it does not do

- It does not change pages of people by itself, whatever its instructions or a source say. That
  holds for pages a person wrote, brought in by an import, had another agent or the AI chat write,
  or corrected later (renaming counts), for the sources and for the page of rules: there it makes a
  proposal, even for a link. Below the sources it makes no page either. By itself
  it writes only the index, the log and its own pages, also those of the agent it replaced. An index or log you rename is a page of yours
  from then on.
- It cannot create tickets, messages, events or mail: only the tools for pages are open to it.
- While it writes by itself it does not see drafts.
- It does not read pages and files locked for AI, nor a space closed to its model.
- It is told to write only what a source says, with a link to it. It can still be wrong: check
  what matters against the source.
- Files must be readable for it: text, Markdown, CSV and HTML always; PDF and Office files as
  described in [the wiki's document](WIKI.md).

## Changing, pausing, ending

The dialog names the pages "Sources" and "Wiki care rules" as they are called in this space and
links them. Everything the agent changed can be taken back in a page's versions.

Everything is made of parts you find elsewhere too, and nothing is hidden:

- **The agent:** "Open the agent" in the dialog, or "My agents" (for shared spaces:
  the administration). Its instructions, model, level and tools are there; pausing it stops the
  care. While it rests, the dialog can set up a new one; the three tasks of the old one end then,
  also those you changed.
- **Its three tasks** (pages changed, files uploaded, the weekly check) are under "Automatic tasks" of
  the person who set it up. Change their times there, or pause a single one. The first two are
  also listed in the space, under "AI" → "Automatic tasks".
- The pages stay when the care ends.

At most one agent keeps a space this way. When the person who set it up has left, or the
agent is no longer in the space, the dialog lets somebody set up a new one.

## How it works

- Setting it up is one step, `POST /api/spaces/{id}/care` with `mode` `write` or `propose`; if
  anything refuses it (a limit of agents or tasks), nothing is made.
- `write` gives the agent level 3, lets it work on its own and sets the space's rule for
  agents to direct changes. `propose` gives it level 2 and leaves the space as it is.
- In one's own space it is a personal agent, elsewhere one of the organisation, a member of
  this space alone that reads no other open space.
- It runs with the rights and on the AI budget of the person who set it up, with that person's
  model. The model must be able to use tools.
- It collects changes for 15 minutes and takes them in together, at most four files or pages
  in a run; the others wait for the next one
  ([event rules](AI-AGENTS.md)). Pages it changed itself do not wake it. Budgets, locks and the run log hold as for every
  [agent](AI-AGENTS.md).
- The pages, the instructions and the tasks are in the language of that person's profile.
- A wiki kept like this leaves as a bundle for other AI tools in the
  [Open Knowledge Format](OKF.md).
