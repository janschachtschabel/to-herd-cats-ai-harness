# Visueller Editor als Standard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** People who know no Markdown write, link, illustrate and tabulate wiki pages.

**Architecture:** The live editor (`features/wiki/collab`) becomes the default behind „Bearbeiten“; its toolbar gets insert tools in `collab/insert/`. No schema, API or storage change.

**Tech Stack:** React 19, Tiptap 3, Yjs, Hocuspocus, Vitest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-25-visueller-editor-als-standard-design.md`

## Global Constraints

- Files ≤ 300 lines; texts in de and en; API calls in `queries.ts` hooks.
- Every action outside the editor's surface calls `markInput(editor)` first.
- What a tool makes must survive `jsonToMarkdown` and parsing back (`collab` check).
- No tour pictures here (the layout thread takes them all at the end).

## Review Focus

- The caret moves (another person types above) while an upload runs: inserted at the caret as it is then.
- The connection stops while a dialog is open: nothing is inserted into a read-only editor.
- Deleting a table's header row: the next row becomes the header.
- A link dialog on an existing link shows and changes its address.
- `javascript:` typed as an address is refused.

### Task 1: Entry points
Files: `PageActions.tsx`, `NewPageDialog.tsx`, `editor/MarkdownEditor.tsx`, `locales/{de,en}/wiki.json`; tests `WikiPages.test.tsx`, `WikiEditing.test.tsx`.
- [ ] Tests: „Bearbeiten“ leads to `view=live`; the menu's „Als Markdown bearbeiten“ to `view=edit`; a new page opens `view=live`; the Markdown editor links to `view=live`. Then implement.

### Task 2: A way out when live editing cannot be reached
Files: `collab/liveSession.ts` (`MARKDOWN_STOPS` + `off`, `connection_limit`), `collab/useUnreachable.ts` (`useUnreachable(waiting: boolean): boolean`, 8 s), `LiveEditor.tsx`.
- [ ] Tests: after 8 s without a sync the notice with the Markdown link; gone once synced; 4503 offers the Markdown editor.

### Task 3: Table tool
Files: `collab/insert/tableCommands.ts` (`insertTable(editor)`, `editTable(editor, action)`), `TableTool.tsx`.
- [ ] Tests on `jsonToMarkdown`: insertion in an empty paragraph, in text, in a list, in a table's stead; every action; header row deleted; last column.

### Task 4: Link tool
Files: `collab/insert/address.ts` (`webAddress(typed): string | null`), `pageLink.ts`, `LinkTool.tsx`.
- [ ] Tests: address forms; `[[Titel]]` and `/go/page/<id>`; editing an existing link.

### Task 5: Images and files, pasted pictures
Files: `collab/insert/media.ts` (`insertAttachment(editor, attachment, alt?)`), `MediaTool.tsx`, `pastedImages.ts`, `LiveSurface.tsx`.
- [ ] Tests: upload and insert; choose an existing one; a refused upload says why and inserts nothing; paste of an image file uploads it.

### Task 6: Undo, redo, names on hover
### Task 7: Proof behind Traefik
Files: `deploy/scripts/docker-server-smoke.sh`: a page made by the owner, the editor's authentication through Traefik. Locally: the real app behind a Traefik binary, driven by Chromium.
### Task 8: Browser test, documents
`e2e/tests/visual-editor.spec.mjs`; WIKI, USAGE, TOUR, FEATURES in both languages, `RELEASE-NEXT.md`, `CLAUDE.md`. Review, fixes, PR.
