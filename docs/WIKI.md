# Wiki: use and operation

**English** · [Deutsch](de/WIKI.md)

The wiki has been part of every space since milestone 2. This page describes who may
do what, how the visual editor and the Markdown editor work together, where the visual
editor's mapping to Markdown has limits, and how live editing is run behind a reverse
proxy. The rules themselves
are in the specification (sections 9, 10 "Tags", 11 "Search").

![A page in the wiki of "Team North" with the page tree, a linked ticket, Drive files and attachments](images/tour/en/08-page.webp)

![Two people in one page in the visual editor: Ben writes in a table cell, his cursor with his name shows it to Anna; below the table a formula](images/tour/en/09-page-live-editing.webp)

## Use

### Rights

What someone sees is decided by their role in the space (`my_role`); the API checks
every action again.

| Role in the space | may |
|---|---|
| Reader (`viewer`) | read published pages in their current version, export, search (no version history) |
| Author (`editor`) | in addition create pages, edit them (Markdown and live), rename, move, set tags, upload attachments; view, compare, name and restore versions; see everyone's drafts, publish their own |
| Moderator (`moderator`) | in addition publish other people's drafts, move pages to the trash and restore them, manage the space's tags, accept and reject proposals |
| Manager (`admin`) | in addition members, settings, import |

System-wide: deleting from the trash for good (`page.purge`) and system-wide tags
(`tag.manage`) are for owners and administrators only. Spaces someone may not see, and
the pages in them, do not exist for that person: the API answers 404, and search does
not count them.

### Pages and tree

- The page tree is on the left. Arrow keys move, Right/Left expand and collapse,
  Home/End jump, Enter opens. Whoever may change pages drags them with the
  mouse: onto another page, and it stands below that one, or between two pages. Stay over a
  folded branch for a moment and it opens. The app then says where the page is now and offers
  "Undo". If the new place locks the page for AI, the app says so; "Undo" does not lift that
  lock. Nothing can be dragged while the tree is filtered. From the keyboard and on a phone
  use "More actions" → "Move" (target and position).
- From eight pages on, the field above the tree filters it by title. The pages above a hit
  stay visible, so one sees where it belongs.
- "+" on a page's row creates a page below it. What you fold away stays folded in this
  browser; the page you open is always shown.
- "More actions" → "Copy link" copies an address that still works after the page was moved
  or renamed.
- "Filter by tag" above the tree shows only the pages with that tag; clicking a tag on
  a page does the same.
- A new page is a draft. It can only be published when its parent page is published;
  a published page cannot be moved below a draft.
- `[[Title]]` links another page of the space by its title. If it does not exist, the
  link is marked as missing, and whoever may create pages can create it from there.
- At most 16 levels, 200,000 characters of Markdown per page.

### Templates for new pages

"New page" asks for a template. Meeting, decision, how-to and project come with the app, in the
language of the interface. Whoever may change a page makes one of their own: open the page,
"More actions" → "Use as a template". It stays an ordinary page one goes on editing; the tree
marks it, and the space offers it under "New page". "Stop using as a template" takes that back.

The new page gets a copy of the text and the properties; later changes to the template do not
change it. Tags and attached files do not come along, and a picture in the text stays a file of
the template. If the template is locked for AI, so is the new page. Templates belong to their
space; export and import do not carry the mark.

![The dialog "New page" with the template "Meeting" chosen](images/tour/en/60-page-template.webp)

### Watching pages

The eye beside a page's title sets whether one hears about its changes: "Only this page" or
"With all pages below it". When somebody else changes it, "Activity" says so, with the name and
the way to the page; a newly published page below counts, too. Until the entry is read there is
only the one, however often the page is saved; changing the page oneself takes it away. One's own
changes, drafts and posts in the discussion are not told. Nobody else sees what one watches. It works in spaces one is a member of
or that are open to everybody, for at most 200 pages; whoever may no longer read a space hears
nothing more of it.

![The eye beside the page's title opened: the page is watched with all pages below it](images/tour/en/61-page-watch.webp)

### Two editors

Nobody needs to know Markdown: **Edit**, and every new page, opens the visual editor.
The Markdown editor stays for whoever prefers it: "More actions" → **Edit as Markdown**.

- **The visual editor** shows the page as it will look. The toolbar holds undo and redo,
  bold, italic, headings, lists, quotes and code, and it inserts what a page needs:
  - **Table:** "Insert table" makes one with a header row; with the cursor in a table
    the same button adds and removes rows and columns or deletes the table.
  - **Link:** to a web address, an e-mail address or a page of this wiki, chosen from a
    list. If text is selected, it becomes the link; on a link the button changes it.
  - **Formula:** mathematical formulas in the text or on a line of their own. The dialog
    takes LaTeX and has building blocks (fraction, root, superscript and subscript, sum,
    integral …) and a preview. Click a formula to change it; Backspace or Delete removes
    it. Nothing is calculated, not in tables either.
  - **Image and file:** from your computer or from the page's attachments. An image shows
    in the text, any other file as a link. Pasting a picture (Ctrl+V) or dropping files
    on the text does the same. What you insert becomes an attachment of the page.
    **Done** waits until every file has arrived in the text. Pictures inside text copied
    from Word do not come along: insert them on their own. A picture cannot be a link.

  The toolbar, the status and **Done** stay at the top of the window while you scroll. On
  a phone the toolbar is one row that scrolls sideways.
- **It is a shared editor** (this document also calls it the live editor): everyone who
  has the page open this way sees the others' changes at once, along with names and
  cursors (the server sets name and colour from the sign-in; nobody can pose as someone else or overwrite someone
  else's entry). Saving is automatic (at most every 2 s, at the latest after 10 s); the
  status shows "Synchronised", "Saving …" or "Disconnected". **Done** saves at once and
  then shows the page as the server has it; if the server cannot confirm that (e.g.
  the API is briefly away), the editor stays open and says so. Readers do not get
  "Edit". The collab process confirms every saved state to every connection; as long
  as one of your own changes is not part of a confirmed state, leaving saves first:
  if you move on within the app (link, page tree, Back), the editor saves your changes
  at once, and you are only asked if the server does not confirm it. The question says
  why: changes did not reach the server (connection lost), the state cannot be saved
  (notice), or saving was not confirmed. Reloading and closing the tab cannot wait;
  the browser then asks with its own message as long as a change is not confirmed
  (what reached the server is saved when the connection ends anyway). Without a change
  of your own nothing asks, not even during "Connecting …" or the first sync. "Done"
  waits for the confirmation.
- **The Markdown editor** shows the text as Markdown with a preview beside it. Save with
  Ctrl+S, optionally with a change note. If someone else saved in the meantime, a dialog
  asks: bring your own version up to date and save again, or discard it.
- **When the visual editor cannot open a page**, it says why and offers the Markdown
  editor: the page holds Markdown it could not write back unchanged, the page is too
  large, or live editing is turned off or busy. If the connection does not come about
  within a few seconds, it keeps trying and offers the Markdown editor meanwhile.
- **Generations:** saving in the Markdown editor, restoring a version, moving and the
  trash end a running live session. The open live editors report "The page was changed
  outside the live session", load the new state and carry on in a new session. An old live state
  never overwrites the new one; it takes up to 5 s for the open editors to notice the
  end.
- **Text the server never confirmed** (typed while the connection was down, for example)
  is not thrown away silently when its session ends: whatever ended it, the editor stays
  open and offers the text as Markdown to copy. Leaving asks until you copied it.
- If someone loses the right to write during live editing (role, deactivation, being
  signed out by an administrator), their connection is closed and their editor becomes
  read-only; their unsaved input is not saved, only offered for copying. A normal sign-out or an expired session
  is not a loss of rights: what the person typed is saved first, then only their
  connection ends.

### Versions, trash, tags, attachments, search

![The versions of a page: version 3 brings back version 1, and the difference to version 2 in red](images/tour/en/43-page-versions.webp)

- **Versions:** every save is a version with person, time and source (`human`,
  `collab`, `import`, `restore`, `agent`). Live saves of the same session are merged
  into one version over 60 s. Two versions can be compared (up to 20,000 lines), named
  and restored (as a new version). Only those who may edit the page see the version
  history; readers see only the current published version, never draft states or
  their authors.
- **Trash:** pages moved to the trash take their subpages with them; restoring puts
  them at the end of their siblings. A file that another published page still shows belongs
  to that page from then on and stays visible there. If only pages locked for AI show it, the
  file itself is locked for AI too and stays so after a restore; the lock can be lifted at
  the attachment. A file that only drafts still show stays with the page in the trash: the
  drafts show it again once the page is restored. A restored page shows its files again,
  also those that went into the trash with another page meanwhile.
- **Tags:** system-wide tags (Administration → Tags) exist in every space, space tags
  (the space's settings) only there. Name and colour can be changed; a deleted tag
  disappears from all pages.
- **Attachments:** up to 25 MiB, recognised by their content: PNG, JPEG, GIF, WebP
  (shown inline), PDF, TXT, Markdown, CSV, JSON, HTML, DOCX, XLSX, PPTX, ZIP, and what a
  vault may hold: SVG, Canvas, Base, MP3, M4A, OGG, WAV, FLAC, 3GP, MP4, MOV, WebM, MKV,
  AVIF, BMP (all as a download). Only valid UTF-8 without NUL counts as text. The rule for HTML: after at
  most one BOM and white space the text begins with `<!doctype html`, `<html`, `<head`
  or `<body` (case ignored, the name ending in white space, `>` or `/`), and the file is
  called `.html` or `.htm`; under any other name that is a contradiction (415
  `attachment.type_mismatch`). If the text does not begin so but one of the marks
  `<html`, `<svg`, `<script`, `<!doctype`, `<?xml`, `<body`, `<head` or `<iframe` stands
  in its first 1,024 bytes after that, the file is refused (415
  `attachment.type_not_allowed`); only an SVG picture named `.svg` is taken, for download
  alone. An HTML file must
  therefore be a whole document in UTF-8: no XHTML with an `<?xml` preamble and no
  comment before the document (415 `attachment.type_not_allowed` when a mark stands in
  it or after it), no other encoding (UTF-16 or windows-1252, like the "web page"
  exports of Word and Outlook: 415 `attachment.type_not_allowed`); a fragment such as
  `<p>…` under `.html` is text with the wrong extension (415
  `attachment.type_mismatch`). The detection is no content filter: markup that opens no
  document, and markup after the first 1,024 bytes, is stored as text. The protection
  lies in how files are served: an HTML file is never served as HTML and never shown in
  the app, always as `application/octet-stream` to save (`Content-Disposition:
  attachment`, also with `?inline=1`), text as `text/…; charset=utf-8`, everything with
  `nosniff` and a CSP with `sandbox`. An upload sends the event
  `attachment.uploaded` (ids only; since M7, for agents' event rules,
  [`AI-AGENTS.md`](AI-AGENTS.md)); an import sends none. A published page that gets a new
  version, is restored or is published sends `page.changed` (ids only, for the same
  rules). Identical content is stored
  only once. When the last attachment of a content is deleted (also when a page is
  deleted for good), the file stays for another 48 hours (a tombstone,
  `storage_tombstone`); after that the worker removes it unless it is used again. This
  way a running backup finds every file of its database state (M9). Every file (an
  upload, an import, a Drive copy) is stored first and gets such a tombstone with it;
  the attachment follows once the file is there. So no database connection waits for a
  slow storage, and the file of an upload that fails afterwards goes after 48 hours too.
- **Virus scan (optional, since M9b):** with `HERD_CLAMAV_ADDRESS` (`host:port` of a
  `clamd` that the operator runs; chart `virusScan.clamavAddress`) the app checks every
  attachment, every wiki import (the whole archive) and every skill import before
  storing it; during the scan the request holds no database connection. It does not
  check uploaded backup archives ([`BACKUP.md`](BACKUP.md)). A find is refused with 422
  `attachment.rejected_by_scan` ("The file was rejected by the virus scan."). If the
  scanner cannot be reached, answers with an error or takes longer than 120 s, nothing
  is stored: 503 `attachment.scan_unavailable` (fail closed). `clamd`'s
  `StreamMaxLength` must be at least as large as the import limit (100 MiB), otherwise
  it refuses large files with an error. The metric `herd_virus_scans_total{outcome}`
  (`clean`, `found`, `failed`) counts the results; names or content never end up in
  logs or metrics. Empty (the default) checks nothing. An example service is in
  `deploy/compose/compose.yml`, commented out.
- **Files of a space:** the tab "Files" lists every attachment on the pages someone may read
  in the space, newest first, and filters by name (files on drafts only for those who see
  drafts, on trashed pages never). Authors add files there, onto a page they choose or onto
  the page "Files", which the first loose file creates; a published page of that name (or
  "Ablage") at the top of the tree becomes it instead. Beyond the uploads a person has per
  minute (`HERD_UPLOAD_RATE_PER_MINUTE`) the browser waits as long as the server says and
  goes on with the same file, here, in a page's attachments and for files put into the
  visual editor. If someone else signs in meanwhile, in another tab too, a waiting file
  is not sent any more.
- **Search:** Ctrl+K (or the search box at the top) searches the titles and content of
  all pages you may read, optionally only in the current space; with the semantic index
  also by meaning ([AI.md](AI.md#searching-by-words-and-by-meaning)). Drafts are found only
  by those who may see them. The whole content is indexed, except when PostgreSQL
  cannot fit it into a search index (over 1 MiB of word forms, such as very many
  different words in rare scripts): then the title and as much of the content's
  beginning as fits (the trigger `page_search_tsv`, since M5 rest). The page is saved
  in any case.
- **Import and export:** "Actions for this space" (the three dots) in the space's header. Export as a ZIP with
  one `.md` per page (front matter `title`, `status`, `tags`) and the attachments;
  import of the same format (space managers, up to 100 MiB, 2,000 entries). Every page
  can also be downloaded on its own as `.md`. While an export reads files or an import
  stores them, no database connection is held; the pages of an import then appear all
  at once or not at all. A file the archive cannot give is skipped as `unreadable`; if
  the storage cannot write (a full disk, say), the import fails. The file is named after the
  space; `-obsidian` or `-okf` at its end tells the other two forms of export.
- **Obsidian:** a ZIP of an Obsidian vault is imported as it is, "Export for Obsidian
  (ZIP)" gives a space as a vault, and a plugin keeps a folder and a space in step
  ([OBSIDIAN.md](OBSIDIAN.md)).
- **Open Knowledge Format:** a space leaves as a bundle other AI tools can read, and such a
  bundle arrives as pages ([OKF.md](OKF.md)).
- **AI care**: an agent can keep a space's wiki from its sources
  ([WIKI-CARE.md](WIKI-CARE.md)).
- **Properties:** a page can carry properties like a note's (`status: active`). They
  come with a note from Obsidian, stand above the text and are changed under "More
  actions" → "Properties …"; a page without properties does not offer the entry.
- **The AI lock travels with the export:** a page locked for AI has `no_ai: true` in its
  front matter, and `_attachments/manifest.json` lists the ids of locked files under
  `no_ai`. In a space with the AI policy "none" every page and file counts as locked. An
  import takes these locks over and never lifts one. In doubt it locks: a `no_ai` with any
  value but `false`, every file when the manifest cannot be read, and a file the
  manifest does not list once it names locks. If a locked page's own file is skipped (too
  large, say) or cannot be read, its attachments and the empty page made for its subpages
  arrive locked. The result says how many pages and files
  arrived locked. What an import puts below a page that is locked already arrives locked too,
  at every level. An export made before this change does not name any locks: check the
  pages yourself after importing one.
- **Versions by agents:** when an agent writes (or its proposal is accepted), the
  version has the source `agent`, the agent as author, the run (`run_id`) and the AI
  mark (`ai`); the person with whose rights the run wrote is not in the version.

### Attachments as Markdown (since M5 rest)

The worker converts text, Markdown, CSV, HTML, PDF, DOCX, XLSX and PPTX attachments to
Markdown, so that the search, the AI chat and agents can read their text. Scanned pages
and the tables of a PDF need the optional role `convert`
([below](#pdf-and-office-files-the-role-convert)); where operations run it, it reads all
PDF and Office files in the worker's place. Images, ZIP files and the old formats `.doc`,
`.xls` and `.ppt` get no state: attachments without text.

**What the worker reads by itself:**

- **PDF:** the text page by page, and the filled-in fields of a form. A table arrives as
  lines of text. A page without text (a scan) is left out.
- **Word:** headings, lists with their numbers and tables; not text that tracked changes
  deleted.
- **Excel:** every visible sheet under its name as a table, with the values as last saved
  and dates and amounts readable: at most 2,000 rows and 50 columns a sheet. The app
  calculates no formula itself.
- **PowerPoint:** every visible slide under its title, with tables and speaker notes.
- **What is missing is said:** where a page is a scan, a chart or an uncomputed formula has
  no text or the file holds more text than the app stores, the text is marked as incomplete. Pictures are
  never described; macros and links in a file are never followed.

- **State:** Every such attachment gets a state when it is uploaded (also in a wiki
  import): `queued` (waiting), `done` (text stored, at most 200,000 characters; longer:
  cut, `truncated`) or `failed` with a code: `conversion.too_large` (larger than
  `HERD_CONVERT_MAX_BYTES`, 5 MiB; a PDF or Office file: larger than 25 MiB, or an Office
  file of more than 200 MiB unpacked or 5,000 entries), `conversion.too_costly` (the
  conversion needed more than `HERD_CONVERT_CPU_SECONDS` of CPU time, twice that in run
  time or 1 GiB of address space, 256 MiB for a PDF or Office file, or its process ended
  otherwise, as with a broken file), `conversion.protected` (the file asks for a password),
  `conversion.empty` (no text; with a PDF mostly a scan),
  `conversion.unavailable` (the storage could not be read five times) or
  `conversion.error` (an unexpected error five times). Lists of attachments name the
  state (`conversion`), never the text. Attachments from before the update are queued
  bit by bit by the worker's cleanup round (at most 200 every ten minutes, until none
  is left); after that it is re-checked hourly, and at once when maintenance ends, so
  files stored by an API of 1.1.0 during the rollout or put back by a restore are
  queued too.
- **When:** An upload wakes the worker's loop at once; files of an import are taken at
  its next look (every 15 seconds). Each worker converts one file at a time, in a child
  process of its own without settings or secrets; while it runs, the worker holds no
  database connection. A storage error and every unexpected error are retried after 1,
  2, 4 and 8 minutes, the fifth ends the file as `failed`; a failing file moves behind
  the others meanwhile, so it holds none up. When all slots for child processes are
  taken, the file comes up again after a minute, without counting as a failure.
- **In the interface** (M5 rest Task 6): A page's attachment list names the state of
  each such file in words beside a sign ("Making the text readable …", "Text can be read
  and searched", "…, but was cut short", "Conversion failed" with the reason: too large, too costly,
  no text, storage unreachable); while a file waits, the list asks again, first after
  three seconds, then each time twice as long up to at most once a minute; after a
  failed request it does not ask again until "Try again" or a reload brings an answer.
  Finished files offer **Preview** (the text is loaded only when opened and shown like a
  page, but without raw HTML, without `javascript:` links, without images from other
  hosts, which appear only as "[Image from elsewhere: …]", without alternative text as
  "[Image from elsewhere]", without anchors on the headings and without resolved wiki
  links or mentions; once closed nothing of the text stays in the browser, opened again
  it is loaded anew) and, for whoever may create pages in a space, **Create as page**
  (space, parent page and title, prefilled with the file's space and page and the file
  name without its extension; the file's space is always offered first; the page is
  created under the parent page the field shows: while the space's pages load, the
  button waits, and if they cannot be loaded, the dialog says so and creates the page at
  the top level; left empty, the server takes the file name; the dialog says
  beforehand whether the new page will be locked for AI and whether the text is cut,
  cannot be closed while creating and says afterwards what was created, with "Open
  page"). With the page's edit right a failed file offers **Convert again**. A refusal
  is shown in words (a 409 on converting again with the conversion's reason); a 409
  reloads the list and keeps the input. On narrow screens the file name stands in a
  line of its own, size, date and buttons below it.
- **Preview, "Convert again", "Create as page"** (M5 rest Task 4, the API): Whoever
  reads a file's page gets its state with `GET /api/attachments/{id}/markdown` and,
  once converted, the text (a file without conversion: 404
  `attachment.not_convertible`). With the page's edit right `POST
  /api/attachments/{id}/conversion` (`version`) starts a failed conversion again (else
  409 `attachment.conversion_state` or `attachment.conversion_version_conflict`). `POST /api/attachments/{id}/page` (`space_id`, optional `parent_id`, `title`) makes a draft
  from the converted text where she may create pages (an unseen space: 404
  `space.not_found`; not converted yet: 409 `attachment.not_converted`): the title is
  `title` or the file name without its last extension (direction marks removed,
  control characters and line separators as spaces; joiners as in emoji families or in
  Persian, variation selectors and new emoji stay; at most 200 characters; empty 422
  `attachment.title_invalid`); locked for AI when the file or its page is locked or its
  space's AI policy is `none` (the lock follows the content, locked when in doubt; read
  after the target space is locked for page changes); the version counts as an import,
  mentions in the text notify nobody. Every call creates a new page; the file stays on
  its page. The audit names only ids and the lock for `attachment.taken_over`; the new
  page's entry `page.created` names its path as for every page, and its slug comes from
  the title, so mostly from the file name (as when taking over a Drive file). Whoever
  does not read the file's page (a draft without the edit right, the trash, another
  space) gets the same answer as for an unknown file; an admin outside the space reaches
  it like the download, audited.
- **Search and agents** (M5 rest Task 5; in the Ctrl+K search since Task 6: a file line
  names file name, page, space and excerpt and opens the file's page, "Files only"
  searches only in files): `GET /api/search` finds converted files (`type` `file`: file
  id, page, file name, space, excerpt with `⟦…⟧`) with pages, messages and tickets in one
  ranking; `types=file` searches only files, with tags (`tag`) none come. The text is
  searched, never the file name; a file appears only where its page would appear (no
  draft without the edit right, no trash, no other space, with `space_id` only that
  one). The whole text is indexed, except when it comes near what PostgreSQL fits into
  a search index (over 3/4 of its 1 MiB of word forms, with very many different short
  words; the margin keeps a restore on another PostgreSQL version from failing): then
  only its beginning, as much as stays within that, and the excerpt comes from that
  beginning. A search with
  only excluded words (`-word`) finds no file (the search index could not serve it); a
  file is ranked only once it is settled that the person may see it. Agents read the
  text with `read_attachment`
  ([AI-AGENTS.md](AI-AGENTS.md#reading-files-since-m5-rest)).
- **Operation:** The settings are in
  [CONFIGURATION.md](CONFIGURATION.md#files-and-attachments), together with the rule
  for the worker's memory (worker plus one child process at `HERD_CONVERT_MAX_BYTES`:
  measured 151 MiB at 5 MiB, 701 MiB at 25 MiB; for a PDF or Office file never more than
  256 MiB). During the conversion the file is
  copied to `HERD_DATA_DIR/tmp`; in the chart the worker has an `emptyDir` under `/data`
  for it when there is no shared file storage. With local storage on a
  `ReadWriteOncePod` volume the worker cannot read the files: their conversions end as
  `conversion.unavailable` (use `ReadWriteMany` or S3 instead). Metrics:
  `herd_conversions_total{outcome}` (`done`, `too_large`, `too_costly`, `empty`,
  `unavailable`, `error`, `retried`), `herd_conversion_backlog` (waiting files),
  `herd_conversion_lag_seconds` (how long the longest waiting one has been due); the
  alert `HerdConversionLagging` fires above 15 minutes of waiting, for 15 minutes.
  Unexpected errors are logged as `conversion.unexpected` (only the error class), never
  a file's name or content.
- **How fast:** One worker converted 200 files of 200 KiB each (text, Markdown, CSV,
  HTML) in about 26 seconds, growing by 2 to 3 MiB; each child process took about
  16 MiB (measured 18.12.2026, [fact sheet](STECKBRIEF.md#gemessen-umwandlung-von-anhängen-m5-rest),
  German). Almost all of that time is starting the child processes, one at a time.

#### PDF and Office files: the role `convert`

The ordinary worker reads the text of PDF and Office files
([above](#attachments-as-markdown-since-m5-rest)). For scans, for the tables of PDFs and for
a layout in columns there is a more thorough way: with `HERD_CONVERT_DOCLING` the app queues
PDF, DOCX, XLSX and PPTX attachments in a lane of their own, which only the role `convert`
takes, never the worker: a process in an image of its own
(`Dockerfile.convert`, about 2 GB) with [Docling](https://github.com/docling-project/docling)
from IBM. Everything runs on your machine; no file goes to a service outside.

- **What comes out:** headings, lists and tables as Markdown (a sheet of a workbook as a
  table, a slide under its title). PDF pages go through Docling's layout and table
  models; a page **without text** (a scan) is read with Tesseract, German and English
  (`HERD_CONVERT_OCR`, on by default: otherwise a scanned PDF ends as
  `conversion.empty`). So is a page with hardly any text of its own (fewer than 200
  characters) under one picture that covers at least 60 % of it: a scan with a stamp or
  a page number. Unless OCR reads every word the file itself says there, exactly as
  spelled, the file's own text stands before what OCR read, so a few words may come twice.
  Any other page that holds text is never read by OCR, pictures are not described, and macros and scripts in a file never run. Recognised text can hold
  mistakes; the file itself stays the original. Where Docling's table model leaves out
  words or whole rows of a PDF's table, the app puts them back into their cells and rows,
  and where their place is not certain, as a paragraph behind the table; a table for
  which that is not possible marks the text as cut short.
- **Limits:** 25 MiB a file (`HERD_CONVERT_DOCLING_MAX_BYTES`) and 200 PDF pages, slides
  or sheets, else `conversion.too_large`. A Word file has no page limit, because it has
  no pages until a program lays it out: size, time, memory and the length of the text
  bound it. 5 minutes a file
  (`HERD_CONVERT_DOCLING_SECONDS`) and 4 GiB of address space
  (`HERD_CONVERT_DOCLING_MEMORY_MB`), else `conversion.too_costly`. A long PDF, above all
  a scanned one, can need more than 5 minutes (measured on 4 CPUs: 23 to 37 pages a
  minute with text, 16 to 23 scanned): raise the seconds, or give the role more
  CPUs (it uses up to 4). A broken file and one with a password end as
  `conversion.too_costly` too. If only some pages of a PDF cannot be read, the others
  become text and the text is marked as cut short.
- **Attempts:** one file at a time. An attempt counts as soon as it begins, so a file that
  takes the whole role down with it is given up after the fifth (`conversion.error`)
  instead of coming back for ever. Stopping the role gives the running attempt back.
- **What a hostile file can reach:** each file is read in a child process of its own,
  without settings or secrets in its environment. Where the Linux kernel has Landlock (5.13 and later, not blocked by the
  container's seccomp profile), the child besides reads only the programs, the models and
  its own copy of the file, and writes only its own directory; from Linux 6.7 on it opens
  no TCP connection either. **Without Landlock** the role says so once at its start
  (`convert.landlock_missing`) and converts all the same, but a file that took the child
  over could read what the role can read: every attachment, a mounted database password,
  and through the container's first process (`tini`) and its health check the role's
  settings, the store's secret key among them. If the kernel has Landlock but refuses the
  rules, the role logs the error `convert.landlock_refused` at its start, and every file
  ends as `conversion.too_costly` until that is mended.
- **Its network:** Compose puts the role into a network without a way out (`internal`),
  which holds the database and the store of `compose.s3.yml`. An S3 store outside this
  file set lies beyond it and needs the ordinary network as well, and with it the way to
  the internet; the lines to add are in
  [the Compose README](../deploy/compose/README.md#pdf-and-office-files).
  In the chart the pod is held to the database and the store **only with
  `networkPolicy.enabled=true`** (off by default) and a cluster network that enforces
  NetworkPolicies; else it can reach whatever the cluster lets it.
- **Switching it on:** Compose: `docker compose -f compose.yml -f compose.convert.yml up
  -d --build --wait` in `deploy/compose/` (the first build compiles Tesseract and takes
  some minutes; name both files in every later command too; with `compose.s3.yml` or
  `compose.roles.yml` add `compose.convert.s3.yml` or `compose.convert.roles.yml`). Chart: `convert.docling.enabled=true`. Both
  fetch the two pinned models (about 365 MiB) from huggingface.co once, each file checked
  by its hash; without internet access fetch them elsewhere with
  `deploy/scripts/fetch-docling-models.sh`. Without the models the role ends with
  `convert.models_missing` (exit 5) and converts nothing. The worker's cleanup round
  (every ten minutes, 200 files at a time) hands the role what still waits, what the worker
  could not read, such as scans, and what it read incompletely; a text it read whole stays
  as it is. Not in the Docker server stack: the role needs about
  5 GiB of memory beside the app.
- **Switching it off:** Files already converted keep their text; files still waiting go
  to the ordinary worker with its next cleanup round, which reads new ones too. The lag
  below reads 0 meanwhile, so no alert fires.
- **Watching it:** `herd_conversion_docling_backlog` and
  `herd_conversion_docling_lag_seconds`, read by the ordinary worker, so that they show
  a missing role too; the alert `HerdDoclingLagging` fires above an hour of waiting, for
  30 minutes. `herd_conversions_total{outcome}` on the role's own port counts its files.
- **Licences:** Docling is MIT, its models and Tesseract are Apache-2.0. The image carries
  further libraries under permissive licences that ask for their texts to be passed on;
  they lie in the image under `/app/licenses/convert/` (`INDEX.txt` names each) and are
  summed up in [`NOTICE`](../NOTICE). Whoever passes the image on passes them on with it;
  nothing else is asked, commercial use included.

### Proposals (since M6)

Agents do not write pages themselves at first; they propose changes. A proposal is
either a **change** to a page (the proposed content, based on the page's state when it
was made: the base version) or a **new page** below a page or at the top level (title
and content). It always comes with a short reason, which becomes the version's change
note when it is accepted.

- **Who sees proposals:** whoever may edit pages in the space (from `editor` up).
  Readers do not see them: a proposal shows unpublished content and the page's earlier
  state, like drafts and versions. Proposals for pages in the trash are hidden. The
  list per space (`GET /api/spaces/{id}/proposals`, filter `state`) shows the newest
  first; a proposal (`GET /api/proposals/{id}`) shows the difference from the base
  and, if the page was changed meanwhile, its current content and the three-way merge.
- **Who decides:** moderators (`page.moderate`) accept or reject (with an optional
  reason); an agent never decides, not even about its own proposals. Every decision
  names the proposal's `version` (outdated: 409).
- **Accepting** writes the page like saving in the Markdown editor: a new version
  (source `agent` for proposals by agents), a new generation (open live editors
  reload). Never into a page in the trash, never into a page locked for AI if an agent
  made the proposal (409 `proposal.page_no_ai`). A new page is created as a draft below
  its parent page, which must still exist (409 `proposal.parent_gone`).
- **Page changed meanwhile:** then nothing is taken over. The answer 409
  `proposal.base_outdated` holds the three-way merge (base, proposal, current state;
  line by line): the merged text if the merge is clean, otherwise the conflicts. It is
  taken over only once the moderator confirms the text explicitly (accept again with
  `merged_content` and the page's current `page_version`). If the page has changed
  again by then, 409 comes again. Texts over 20,000 lines (together) are not compared
  (`too_large`).
- **Notices:** new proposals appear in the activity of the space's moderators
  (through their membership, direct or through a group; administrators without a
  membership do not get them), decisions in the activity of a person who made the
  proposal themselves. The page's thread (for new pages: the parent page's) gets a
  system entry without content for each proposal and decision. New pages at the top
  level have no such thread: they appear only in the space's list. Every change goes
  live as `proposal.changed` (only space and proposal) to everyone who may edit pages
  in the space. Nothing appears in channels.
- **Setting "How agents change pages"** (`agent_write_policy`, the space's settings,
  `space.manage`): `propose` (the default, agents propose) or `direct` (level 3 agents
  may write pages directly with `update_page`). An agent writes its own memory page
  itself in both cases (`update_memory`). Agents, levels and tools:
  [`AI-AGENTS.md`](AI-AGENTS.md#levels-and-tool-grants).

Proposals by people (`human_review`) do not exist yet; the service accepts them, but
there is no interface or route for them.

### Review interval: outdated pages (since M7)

A space can have a **review interval** (`review_interval_days`, 7 to 730 days;
default: off). It is set in the space's settings (`PATCH /api/spaces/{id}` with the
space's `version`, outdated: 409; only whoever manages the space, `space.manage`;
`null` switches it off). The change is in the audit log (`space.updated`).

- A page counts as **reviewed** when it is published and when someone who may edit it
  (`page.edit`) **marks it as reviewed** (`POST /api/pages/{id}/reviewed`, audit log
  `page.reviewed`). Marking does not change the page: no new version, `version` and
  `updated_at` stay, and it needs no `version`. Drafts cannot be marked (409
  `page.not_published`); a page you cannot see answers 404 `page.not_found`. Pages
  published before M7 count as last reviewed when they were published.
- A published page outside the trash is **due** when the interval has passed since its
  last review, counted in whole UTC days: reviewed on day D, with 30 days it is due
  from 0:00 UTC on day D + 30, whatever the time of day. Never due are drafts, pages in
  the trash, pages in spaces without an interval and agents' memory (the memory pages
  and the folders `_agenten/…`).
- **Display:** a due page carries the mark "Review due" (on the page and in the page
  tree) and says when it was last reviewed; whoever may edit it sees "Mark as
  reviewed". The page tree has the filter "Only pages whose review is due". In the API
  every page has `reviewed_at` and `review_due`, the page tree's entries
  `review_due`; the tree filters with `?review_due=true` (paginated like the tree,
  only what you see).
- **Daily pass in the worker:** the worker's due loop (the same one that fires
  automations, every 5 seconds) goes through every space with an interval once per UTC
  day and reports each due page **once per interval** with the event `page.review_due`
  (ids only). If a report goes unanswered, the next one comes only after another
  interval; marking or publishing resets the clock. A space is only ever worked on by
  one worker (a lock on the space's row, other workers skip it), in steps of at most
  100 pages per transaction; only after the last step is it done for the day
  (`space.review_checked_on`). **At most 20 pages per space and day** are reported,
  those unreviewed the longest first; the rest follow on the next days. Whoever gives a
  space with many old pages an interval for the first time therefore does not get all
  the reports at once; the page tree's filter still shows every due page at once. If
  the step for a space fails, the worker skips it for the rest of the round and tries
  again in the next one. This holds exactly once with any number of worker replicas.
  When the interval changes, the next pass looks again at once: a shorter interval
  makes pages due on the same day.
- **Notice:** for each `page.review_due` the page's thread gets a system entry "Review
  due" without content, and the space's moderators (through their membership, direct
  or through a group; administrators without a membership do not) get an entry in
  their activity (reason `review_due`), only if they see the page. If the page has
  been reviewed meanwhile or is in the trash, nothing is created. Nothing appears in
  channels. Agents' event rules can react to `page.review_due`
  ([`AI-AGENTS.md`](AI-AGENTS.md#automations-agents-work-without-a-prompt-since-m7)), for
  example to summarise or check a due page; the agent reads it with its own rights.
- **Operation:** `herd_wiki_review_reminders_total` counts the reported pages,
  `herd_wiki_review_spaces_unchecked` the spaces the pass has not seen yet today (0
  during the day; if the number stays, no worker is running or the pass fails:
  `automations.pass_failed` in the log). Measured (fact sheet, locally): a worker
  reports 10,000 due pages in 10 spaces in about 6 s; the outbox works off the entries
  and activity entries for them in just under 3 minutes.
- **Rolling update:** a pod of the previous release that reads an activity entry with
  the reason `review_due` fails on it until it is replaced (as with other new reasons
  of a release).

## Limits of the Markdown mapping in the live editor

Markdown is the stored format; the live editor works on a document tree (Tiptap/Yjs),
which the collab process writes back into Markdown when saving. The Markdown editor
saves exactly what is there. In the live editor:

- **Shown and editable:** headings, paragraphs, bold, italic, strikethrough, inline
  code, links (only `http`, `https`, `mailto` and relative targets), images, bullet
  lists, numbered lists, task lists (nested too), quotes, code blocks, tables,
  horizontal rules, wiki links `[[Title]]`.
- **Links while typing:** only what starts with `http://`, `https://` or `www.`
  becomes a link when typed or pasted, as the page view links it; file names and words
  with a dot (`README.md`, `app.py`, `example.com`) stay text. The toolbar's link button
  links any text and adds `https://` to an address without it; its "Remove link" button takes a link away again (the text stays); from the text you reach it
  with Shift+Tab.
- **Formulas** stand in the Markdown as at GitHub and GitLab: in the text as code between
  two dollar signs (`` $`x^2`$ ``), on a line of their own as a code block with the
  language `math`. Only that is a formula; amounts such as "5 $ and 10 $" and the notation
  `$x^2$` stay text. The export holds the same notation; messages and tickets show it as
  code. What the display (KaTeX) does not understand appears as its source, and so does a
  formula of more than 5,000 characters, one with definitions of its own (`\def`,
  `\newcommand` and the like), one nested very deeply and, on a page with very many
  formulas (some 900 short ones), every further one. So no formula can hold up the browser;
  nor does it paint over the page around it. A formula copied from a page becomes a
  formula again in the visual editor and its source in the Markdown editor; a double click
  selects the whole of it.
- **Passed through unchanged:** what the editor cannot show (raw HTML, reference
  links, footnotes, linked images and the like) appears there as a code block and is
  written back on saving exactly as it came. The same goes for every block that the
  editor would otherwise write back differently from what was meant.
- **Rewritten, but with the same meaning:** after a live save the Markdown can look
  different from before: tables are compact (one space around each cell, no padding
  to column width), list and emphasis markers are made uniform (`*` → `-` for lists,
  `*italic*` → `_italic_`, `__bold__` → `**bold**`; if a list directly follows
  another, it takes the other marker so they stay two), Setext headings become ATX
  headings, indented code becomes a fenced code block, loose lists become tight where
  the content allows, named characters such as `&copy;` appear as the character
  (`©`), addresses in text as `<https://…>` or `<name@example.org>`, characters with a
  Markdown meaning in text are escaped (`[x]` becomes `\[x\]`, wiki links excepted).
  The page view then shows the same; the version diff shows the spelling as a change,
  but only once someone has changed something live. Open proposals to that page may then
  need resolving by hand, as they are merged line by line.
- **Wiki links** `[[Title]]` count only in text, as the page view reads them: in code,
  code blocks and link texts they are none. A `(` right after `]]` is escaped so that
  it does not become a link.
- **Tables** are as GFM knows them: cells hold one line of text (Markdown has no line
  breaks in cells), Enter, Shift+Enter and Ctrl+Enter insert nothing there. If more
  than one line is pasted into a cell (text, paragraphs, rows or columns of a
  spreadsheet), everything goes into that cell, lines and tabs each separated by one
  space; the table stays one table. The first row is the header row. Every row is as
  wide as the widest: a shorter one gets empty cells at the end, and if a row has more
  cells than the header row, the header row gets empty cells at the end (each cell
  stays below its heading; the page view did not show the surplus cells). There are no
  merged cells: a pasted table with `colspan`/`rowspan` is split first, the content is
  in the first cell. A column has one alignment, that of its header cell; a row added
  with Tab takes it over.
- **Images** appear in the text as in Markdown; typing `![Alt](address)` makes an
  image. Like links, only with `http`, `https` and relative addresses, as the page
  view shows them: the editor does not accept a pasted or typed image from `blob:`,
  `file:` or `data:`, and such an image in the stored Markdown appears as a code block
  (the page view does not show it). If another client still sends such an image into
  the shared state, the editor does not load it (it only shows the spot), and that
  state cannot be saved. **Only images of this app are loaded** (an attachment's address,
  as "Copy Markdown" gives it): the browser may ask no other server, so a reader's
  address reaches nobody else. An image with an `https` address of another server shows
  in the page view as its words with a link, "[Image from elsewhere: …]"; in the live
  editor only its spot and its alternative text show. To have it in the page, attach the
  file and use that address.
- **Save check:** before every live save the collab process reads the Markdown it is
  about to write back in and compares it with the document in the editor; it also has
  to pass the check on opening (below). If either fails, that state is not saved: the
  last saved Markdown stays, `herd_collab_saves_total{result="unrepresentable"}`
  counts it, and everyone in the editor sees a notice ("The current state cannot be
  saved as Markdown like this …"); the session carries on. The notice names the kind
  of cause (would read differently as Markdown; could not be opened live again;
  structure invalid) and, as far as the check knows it, the block (number and start of
  its text): the first that also fails on its own, otherwise the first two neighbours
  that fail only together. For "would read differently" it names, if known, the kind
  (code with a backslash in a table cell; an address the page links differently; a
  list that would be read as another block) with a matching example, otherwise none.
  Anyone who leaves the editor in this state is asked. As soon as a later state is
  saved, the notice disappears. Known case: code in a table cell with a backslash
  right before `|` (GFM reads `\|` there as an escaped bar and `\\|` as the end of the
  cell; no Markdown says this). This is checked with generated documents
  (`collab/test/generative.test.mjs`, 2,000 per run; a run over 20,000 found no
  further case after the fixes).
- **Safety net:** before a page is opened live, the collab process reads its Markdown
  with the same parser as the page view (micromark with GFM), converts it into the
  editor and back and compares both syntax trees (whitespace within text and
  tight/loose for lists do not count). If they differ, the affected block is passed
  through unchanged as a code block; if that does not work either, the live editor
  does not open the page (close code 4422) and offers the Markdown editor. This only
  affects unusual things, such as an indented code block right before a numbered list
  starting at 0 made from HTML. Among other things, numbered task lists
  (`1. [ ] …`), which the editor does not know, and lists that mix tasks and ordinary
  items (`- [ ] one` / `- two`) stay code blocks: the editor has two kinds of list for
  them, so one list would become two. A kind of list with an optional checkbox would
  fix that, but it is a change to the stored live format and is still to come. Bold or
  linked images likewise stay code blocks.
- **Opening without changing changes nothing:** whoever opens the live editor and
  closes it again without input creates neither a version nor different Markdown. A
  change that was undone again also leaves the stored Markdown as it was. For this the
  collab process runs the browser's editor without an interface over the document
  before delivering it (`collab/settle.mjs`): what its extensions would change on
  loading (evening out tables, linking addresses …) is already in the delivered
  document, provided it does not change the meaning; otherwise the block becomes a
  code block, or a stored live state is not opened (4422). As the last net, the browser
  sends no change that does not come from input (keyboard, paste, drag, toolbar): if
  its editor still changes the document by itself, it ends the session with the notice
  that it cannot show the page unchanged, and reports it
  (`herd_collab_load_mutations_total`, should be 0).
- **Whitespace:** several spaces, spaces at the start of a line and empty paragraphs
  are shown by the editor, not by the page view: Markdown collapses them, and the save
  check compares what the page view shows.
- **Addresses without a space after them:** an address typed right at the end of a
  paragraph, in the middle of a word or with a punctuation mark right after it
  (`(https://example.org/x).`), and an e-mail address are text in the editor but a
  link on the page (GFM links them). The next time it is opened, the editor shows the
  link too, and the next save writes `<https://…>`. Markdown cannot express "not
  linked" there (`collab/autolink.mjs`).
- **Not available:** underline (there is no Markdown for it), custom sizes or colours,
  embedded content.
- A live state holds at most 5 MiB and 200,000 characters of Markdown, a WebSocket
  frame at most a whole state (5 MiB + 64 KiB: whoever joins a page gets the state in
  one message; the API passes through exactly as much as the collab process accepts,
  both from the same state limit). The live editor does not open a page whose state
  would already be above it on opening (4413). Near the limit the collab process
  measures before each change exactly how large the page would become with it (at most
  once per second and page; another change in the same second waits for the next
  measurement); a change above it is refused, only for the person who sent it (4413),
  the others carry on. Larger pages are edited in the Markdown editor; the live editor
  then says so.
- **Large pages:** opening a page of 200,000 characters and checking it on saving take
  a few seconds. They run in threads of their own in the collab process
  (`HERD_COLLAB_CHECK_WORKERS`, default 1), so all other live pages stay fluid
  meanwhile; blocks already checked are not checked again. A thread checks one page
  after the other; waiting checks take their turn by size, the smallest first, so a
  small page does not wait behind large ones. A large check is overtaken at most four
  times, then it is its turn (so it never waits endlessly). Each of these threads has
  at most 192 MB of heap (planned into the memory limit, see "Memory of the collab
  process"). If a check needs more, only that check ends, and it is not repeated: the
  page is then too large for live editing (4413, Markdown editor), or such a state is
  not saved and everyone sees the notice (cause unknown). The thread is replaced, and
  the checks that were waiting for it run on the new one; other pages notice only the
  wait. Each further thread needs up to about 250 MB more.
- **Time limit of the check:** a check may take at most
  `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` (default 10). After that its thread is ended and
  replaced, as when memory runs out: on opening, the page is "too large or too heavy"
  for live editing (4413, Markdown editor, nothing saved, the same page is then refused
  at once without a new check); on saving, the state is not saved, and everyone sees
  the notice that checking took too long. The checks that were waiting run on the new
  thread; a small page thus waits at most the time limit and the start of a thread
  (measured: limit + about 0.3 s). While a connection's page is still being opened, the
  collab process does not close it for the handshake timeout (10 s), at most two time
  limits longer. Heavy are above all very many emphases in a single paragraph: the
  Markdown parser (micromark, as in the page view) needs time for them that grows with
  the square of their number (40,000 `*a*` in one paragraph: about 8 s per read, and
  opening reads the page several times).
- **Memory of the collab process:** a page opened live costs the collab process a
  multiple of its stored size. Measured (RSS, one check thread, 1 to 12 pages open at
  once): 190,000 characters of text about 18 MB per page, 5,000 table cells about
  25 MB, 9,600 cells about 45 MB; plus, once, the process with an empty check thread
  (about 130 MB) and the check thread after a large check (up to about 250 MB, its heap
  is limited to 192 MB). The collab process estimates per loaded page 0.5 MB + 30 ×
  bytes of the live state + 3 KB per table cell (somewhat above what was measured;
  before loading, from the stored state or 4 bytes per Markdown character + 100 per
  cell) and loads no further page if the sum would exceed
  `HERD_COLLAB_MEMORY_BUDGET_MB` (default 400): whoever opens one then sees "The visual
  editor is busy right now … Try again shortly, or edit the page in the Markdown
  editor" (close code 4507; the browser does not reconnect by itself, "Reload" and the
  Markdown editor are offered; nothing is saved). The first page is always loaded. When
  the last person leaves a page, it is unloaded as soon as it is saved, and its
  estimate is released. Metrics at the collab process's port (`/metrics`, in the chart
  through the ServiceMonitor; in role `all` also given out at the app's internal port
  9090): `herd_collab_memory_estimate_bytes`, `herd_collab_memory_budget_bytes`,
  `herd_collab_memory_refusals_total`, `herd_collab_documents`.
  **Rule of thumb for the memory limit:** limit ≥ (130 MB + 250 MB × check threads +
  budget) / 0.8. With the defaults (one thread, budget 400) that is 975 MB: the chart
  and `compose.nodes.yml` set 1Gi. Whoever raises the budget raises the limit with it.
  In role `all` (Compose with one container) the collab process is a child process; if
  it ends (for instance because the kernel ends it for lack of memory), the whole app
  exits with code 3, and the orchestrator (`restart: unless-stopped`, Kubernetes)
  starts it again. This is intended: without the collab process, live editing would
  silently be off.
- **Table cells:** the tables of a page may have at most 5,000 cells together live
  (each cell costs about a hundred bytes in the live state and about 1.5 KB in the
  collab process's memory while the page is open; checking very large tables blew up
  the thread, and a few open pages with 9,600 cells took the process above 512 MiB).
  Larger tables are edited as Markdown source in the Markdown editor. They are counted
  before every check, without a thread: the live editor does not open a page above
  this (4413, "too large", offering the Markdown editor); a state above it is not
  saved, everyone sees "too large for live editing" with the affected block, and the
  session carries on so that rows can be taken out again. In the Markdown editor only
  the limit of 200,000 characters applies.
- **Signing out:** an open live connection ends with the next check, that is up to
  5 s after signing out; what still arrives in those seconds is saved under the
  person's name. They had the right to do so (otherwise it would be a loss of rights
  and be discarded); this was decided so (review M2, S9).

## Permissions of the collab process

The session cookie does not leave the API (since M9, R14). After its checks, the API
issues a short-lived permission of its own for each live connection (`herd_cg_…`, 256
random bits) and passes only that to the collab process (`Authorization: Bearer`). It
is valid for exactly one page and one generation:

- **What it allows:** loading, saving and checking this page in this generation
  through the internal API, as the person whose sign-in it was issued for, and only as
  long as that person may edit the page. For another page or another generation it is
  not found. A compromised collab process thus reaches only the pages that are open
  right now, and no sign-in; with a made-up or someone else's permission it cannot end
  a generation either.
- **Expiry:** ten minutes; every check of the open document (every 5 s) extends it. If
  it expires (for instance because the API could not be reached for more than ten
  minutes), the connection is closed with 4403 and the editor does not reconnect by
  itself ("Reload").
- **Signing out** is still not a loss of rights: the permission no longer accepts new
  connections, but what the person typed is saved under their name (until the ended
  sign-in is cleaned up after one hour).
- **With the sign-in:** when a sign-in is deleted (signed out by an administrator,
  deactivation, password change, one hour after signing out or expiry), each of its
  permissions loses all effect at once. The row stays until one hour after expiry,
  only so that the check recognises that unsaved changes came through it, and ends the
  generation. The API cleans up expired permissions in batches when issuing new ones.
- **After a restore** no permission is valid any more (the step after restoring
  deletes them along with the sessions).
- Only the SHA-256 is stored (`collab_grant`). The permission appears in no log, URL,
  audit entry or error message; the internal API takes it in the header `X-Herd-Grant`
  when loading, otherwise in the body.
- The limits per sign-in (3 connections per page, 10 in all) are counted by the collab
  process through an opaque identifier of the sign-in (`session_ref`) that the API
  gives it with the permission; it can do nothing with it.
- There is no transition layer for older collab processes: API and collab process come
  from the same image and are rolled out together; a collab process that still
  expects cookies refuses every connection with 4401 until it is replaced.

### Changing the internal token

The collab process also identifies itself to the internal API with
`HERD_INTERNAL_TOKEN`. It can be changed without an outage (since M9b): during the
change the API also takes `HERD_INTERNAL_TOKEN_PREVIOUS`, while the collab process only
ever sends `HERD_INTERNAL_TOKEN`.

1. Generate a new token (`openssl rand -hex 32`). For the API, set the old one as
   `HERD_INTERNAL_TOKEN_PREVIOUS` (or `…_PREVIOUS_FILE`) and the new one as
   `HERD_INTERNAL_TOKEN` and restart the API processes; they take both.
2. Restart the collab processes with the new `HERD_INTERNAL_TOKEN`.
3. Remove `HERD_INTERNAL_TOKEN_PREVIOUS` and restart the API processes once more; the
   old token is then no longer valid.

In the chart the token is in the Secret `collab.internalToken.existingSecret` (or the
generated `<release>-internal-token`) under `token`; for the change the old one goes
under the key `previous` (optional, only the API pods read it), followed by a restart
of the API and collab pods (`kubectl rollout restart`) and the removal of `previous`.
In role `all` (Compose) the one process restarts both sides at once; there it is
enough to replace the token.

## Several collab instances (since M9b)

The collab process holds a page's live document in memory. So that several collab
processes can run side by side (chart `collab.replicas`, Compose `compose.nodes.yml`
with `collab-a` and `collab-b`), **each page is bound to exactly one instance in
PostgreSQL** (plan M9, decision 17; without Redis):

- **Announcing:** each instance chooses an identifier of its own at start and
  announces itself every 5 s to the internal API (`POST /internal/collab/instances`)
  with the address under which the API reaches it: `HERD_COLLAB_ADVERTISE_URL`
  (`ws://host:port`, without a path; required, without it the process does not start).
  In role `all` the app itself sets `ws://127.0.0.1:<HERD_COLLAB_PORT>` (one instance,
  the child process); the chart takes the pod IP (`ws://$(HERD_COLLAB_POD_IP):1234`,
  Downward API); in Compose the container's name. An instance that is silent for 15 s
  counts as gone (measured by the database server's clock, so that API nodes with
  differing clocks agree); after one hour of silence the due loop cleans up its row
  (`collab_instance`).
- **Binding:** the API's relay sends every connection of a page to its owner
  (`collab_page_owner`). If the page has no valid owner (binding expired or instance
  gone), it binds it to the live, non-draining instance with the fewest pages and
  raises the page's `epoch` atomically. The binding is valid for 30 s and is extended
  with each call of the owner (the check of every open document every 5 s). This way
  all editors of a page end up in one instance, and the saving logic (generations,
  rights per session, merging of versions) stays as it is.
- **Protection against two writers:** loading, saving and checking name the instance,
  saving and checking also the `epoch` with which it loaded the page. Whoever is not
  (or no longer) the owner gets 409 `collab.not_owner`, discards the document and
  closes its connections with 4409; the browsers fetch the page again and connect
  through the relay to the new owner. The new owner's saved content stays; what was
  typed in the old instance since its last save (at most about 10 s) is lost. This
  happens only if an instance could not reach the API for 30 s or counted as dead for
  15 s while it was still running.
- **Draining (SIGTERM):** an instance that is being stopped (rollout, draining a node,
  `docker compose stop`) reports itself as draining (no new pages), saves all open
  documents, closes the connections with 1012 and then releases its pages
  (`DELETE /internal/collab/instances/<id>`). The browsers reconnect by themselves and
  end up on another instance, without loss; until the release (usually under a
  second) they get 4502 and keep trying. With `collab.replicas` ≥ 2 the chart rolls one
  pod at a time (`maxSurge` 1, `maxUnavailable` 0) and creates a
  PodDisruptionBudget; with one replica it stays at `Recreate`. If an instance is ended
  hard (SIGKILL, crash), its pages are free as soon as its last heartbeat is 15 s old,
  that is 10 to 15 s after the crash; add the browser's wait until its next connection
  attempt. What it could not save any more is lost (as before with the one collab
  process). Demonstrated ([`demo/m9.md`](demo/m9.md) (German), end of M9b): after
  SIGTERM the page was on the other instance after 1.1 s, after SIGKILL after 11.7 s
  and in a trial run after 17.7 s; measurement with 40 editors in the
  [fact sheet](STECKBRIEF.md) (German).
- **No instance:** if no live instance has announced itself (for instance shortly after
  the start, before the collab process has announced itself), the relay closes with
  4502 `collab.unavailable`; the editor keeps trying.
- **Maintenance mode:** while an archive is being restored, the internal API accepts
  neither announcements nor releases of instances (503 `maintenance.active`; the
  heartbeat also writes into the database that is being replaced). The instances keep
  running, count as gone after 15 s and announce themselves again within 5 s after
  maintenance mode; until then the relay closes with 4502, and the editor keeps trying.
- **Sizing:** each instance has its own memory budget (`HERD_COLLAB_MEMORY_BUDGET_MB`)
  and limit (rule of thumb above). The instances share the pages, not the editors of
  one page: a single page in high demand always lies in one instance.
- **Updating from 1.0.0:** a collab process of 1.0.0 names no instance. The API serves
  it as before as long as no instance owns the page (so its last saves on shutdown are
  not lost); as soon as a new instance owns the page, it counts as an outdated owner
  (409). It does not announce itself, so the relay sends no new connections to it:
  until the new collab process runs, browsers briefly see "Disconnected – retrying …".
- **Only checked over IPv4:** the address from the pod IP is an IPv4 address; a pure
  IPv6 cluster needs an address in square brackets, which the chart does not build
  today.
- Metric: `herd_collab_saves_total{result="not_owner"}` counts refused saves of an
  outdated owner; `herd_collab_documents` per instance shows the distribution.

## Operation behind a reverse proxy

Live editing is a WebSocket on `/collab/<page-id>?generation=<n>` at the API's public
port (8080), that is on the same host and service as everything else. The API checks
the origin, session cookie, rights and generation and only then passes it on to the
collab process (see "Permissions of the collab process"). For proxy and ingress this
means:

1. **Pass the upgrade through** (`Upgrade` and `Connection` headers, HTTP/1.1 to the
   backend). A path of its own for `/collab` is not needed.
2. **Origin:** set `HERD_PUBLIC_URL` to the address under which browsers open the app
   (`https://wiki.example`). Without that value the origin must match the `Host` the
   app sees; if the proxy rewrites the host, every live connection fails with HTTP
   403. Without `publicUrl` the chart takes the first ingress host.
3. **Idle:** the API sends a WebSocket ping every 20 s. Any idle timeout from 30 s up
   is enough. A limit on the whole duration of a connection (GKE), on the other hand,
   also ends active sessions: the editor then reconnects, without data loss, but with
   a brief "Disconnected".
   The app keeps idle HTTP connections (keep-alive) open for `HERD_KEEP_ALIVE_SECONDS`
   (default 150, allowed 5 to 3600; another value is a start error). Rule: **longer
   than the proxy's idle timeout towards its upstreams.** A proxy that reuses
   connections to the app must close them earlier than the app, otherwise a request
   occasionally hits a connection the app is just closing (502 from the proxy). Out of
   the box, 150 s fits nginx and ALB (60 s), Traefik (90 s) and Caddy (120 s). Google
   load balancers keep backend connections for 600 s: there use about
   `HERD_KEEP_ALIVE_SECONDS=620`; whoever raises an ALB's idle timeout sets the value
   above it.
4. **Sizes:** attachments up to 25 MiB, imports up to 100 MiB; the proxy must let that
   through (otherwise 413 from the proxy). All other requests at most 1 MiB.
5. **Client address and scheme:** set `HERD_FORWARDED_ALLOW_IPS` to the proxy's
   address (audit, sign-in limits, `Secure` cookie with https).

The following examples follow the documentation of the respective controllers; in this
project only direct access, Compose and `helm template` are tested.

**ingress-nginx** (upgrade without a setting; `proxy-read-timeout` 60 s fits):

```yaml
ingress:
  enabled: true
  className: nginx
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: 100m
```

**Traefik:** WebSocket without a setting. Traefik sets no size limits out of the box;
whoever uses a buffering middleware sets `maxRequestBodyBytes` to at least 104857600.

**HAProxy** (haproxy-ingress, HAProxy Kubernetes Ingress Controller): for WebSockets
`timeout tunnel` applies (not `timeout client`/`server`); at least 30 s, 1 h is common.

**AWS Load Balancer Controller (ALB):** idle timeout 60 s out of the box, fits. Larger
only if needed:

```yaml
annotations:
  alb.ingress.kubernetes.io/load-balancer-attributes: idle_timeout.timeout_seconds=120
```

**GKE Ingress (GCLB):** the BackendConfig's `timeoutSec` limits the whole duration of a
WebSocket connection (default 30 s). Create a BackendConfig with `timeoutSec: 3600` and
link it to the Service `<release>` with the annotation `cloud.google.com/backend-config`
(the chart has no value of its own for this; the Service can be annotated afterwards).

**nginx in front of Compose:**

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $connection_upgrade;  # map $http_upgrade → "upgrade"/"close"
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 120s;
    client_max_body_size 100m;
}
```

In addition, in `.env`: `HERD_PUBLIC_URL=https://wiki.example`,
`HERD_FORWARDED_ALLOW_IPS` set to the nginx's address, `HERD_COOKIE_SECURE=true`.

### How to recognise problems

- The live editor stays at "Connecting …" or "Disconnected – retrying …": the upgrade
  does not get through, or the collab process is not running (`/health` on port 1234
  in the collab pod; in Compose a child process of the app). If setting up ends with
  1011 three times in a row (server error, for instance a message a proxy in between
  does not let through), the editor stops and offers the Markdown editor ("keeps
  failing with a server error while loading"). Without `HERD_INTERNAL_TOKEN` the editor
  reports that live editing is turned off.
- HTTP 403 on the WebSocket in the browser: the origin does not match
  `HERD_PUBLIC_URL` or the host.
- Close codes (in the browser's developer tools): 4401 session invalid, 4403 no right
  to write (or the connection's permission has expired), 4404 page not visible, 4409
  generation ended, 4413 state too large, 4422 page cannot be edited live without
  loss, 4429 too many connections (per sign-in 3 per page and 10 in all, per person 20
  across all sign-ins, never more than a quarter of all), 4507 live editor busy (the
  collab process's memory budget, see above), 4408/4504 connection setup too slow or
  nothing sent for 15 minutes (the browser reconnects), 4502/4503 no collab instance
  reachable (the browser keeps trying) or live editing off; 4503 with the reason
  `maintenance` or `maintenance.active`: the installation is in maintenance mode
  (restoring an archive,
  [`BACKUP.md`](BACKUP.md#restoring-into-a-running-installation-maintenance-mode)), and
  the document is discarded unsaved. 4409 also comes when another collab instance has
  taken over the page (see "Several collab instances").
- Metrics on port 9090: `herd_collab_connections` (open connections),
  `herd_collab_saves_total{result}` (saves: `saved`, `generation_ended`, `revoked`,
  `too_large`, `not_owner`, `refused`, `unrepresentable`: a state that could not be
  saved as Markdown), `herd_collab_load_mutations_total` (editors in the browser that
  would have changed a just-loaded document by themselves and were therefore ended;
  any value above 0 is a bug in the editor). At port 1234 of the collab process
  (`/metrics`; in role `all` also on 9090): the memory budget
  (`herd_collab_memory_estimate_bytes`, `…_budget_bytes`, `…_refusals_total`,
  `herd_collab_documents`). If the refusals rise, the budget is too small for the use:
  raise budget and memory limit together (rule of thumb above).
