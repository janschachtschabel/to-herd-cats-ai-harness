# Oberfläche nach den Regeln von Astryx Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close findings U1 to U18 with our own components.

**Architecture:** Shared parts first (`components/ui`, `features/shared`), then the views that use them. One backend field (`photo_tag` on a message's author), no migration.

**Tech Stack:** React 19, `radix-ui` (Tooltip, Toast), Tailwind 4, i18next, vitest; FastAPI for the one field.

**Spec:** `docs/superpowers/specs/2026-12-26-oberflaeche-mit-astryx-design.md`

## Global Constraints

- No new dependency; no code copied from Astryx.
- Every string through i18n, `de` and `en`; files ≤ 300 lines.
- What to offer comes from permissions and `my_role`, never a role name.
- Errors stay where they are (alerts beside the control), never in a toast.
- Every step: failing test first, then `npm test` for the touched files; commit per task.

## Review Focus

- A toast's undo pressed after the thing changed again: the refusal is said, nothing silently lost.
- A tooltip on a button that opens a menu or dialog: the trigger still opens and gets its focus back.
- A clock that runs behind the server: a time in the future reads "just now" or absolute, never "in 3 minutes".
- A snippet whose match marker sits inside Markdown marks (`**⟦Wort⟧**`): the highlight stays.
- An activity entry without a target (deleted page): no dead row that looks clickable.

### Task 1: Tooltip on icon buttons (U1)
**Files:** Create `components/ui/tooltip.tsx`; modify `components/ui/button.tsx`, `app/providers.tsx`; test `components/ui/button.test.tsx`.
**Produces:** `Hint({ text, children })`; `Button` uses it for `size` starting `icon` with `aria-label`; `title` on such buttons goes.
- [ ] Tests: focus shows a tooltip with the label; no `aria-describedby` on the button; inside a `DropdownMenuTrigger asChild` the menu opens by keyboard. Implement, commit.

### Task 2: Notices (U2)
**Files:** Create `features/shared/notify.ts`, `components/ui/toaster.tsx`; test `features/shared/notify.test.tsx`; use in trash, sign out everywhere, settings, unlink page, copy, ticket created.
**Produces:** `notify({ text, id?, action?: { label, run } })`, `<Toaster />`.
- [ ] Tests: shown and announced; same `id` replaces; at most three; action runs once and closes; cleared by `forgetWithPerson`; undo restores a trashed page, a refused undo says so. Implement, commit.

### Task 3: Times (U3)
**Files:** Create `lib/when.ts`, `features/shared/When.tsx`; tests beside.
**Produces:** `whenText(iso, now, locale, t)`, `<When at={iso} />`.
- [ ] Tests at fixed `now`: 20 s, 5 min, today, yesterday across midnight, same year, other year, future. Implement, use in the lists of the spec, commit.

### Task 4: Empty states, breadcrumbs, sections, confirm (U4, U5, U6, U16, U18)
**Files:** Modify `features/shared/{states,ConfirmDialog}.tsx`, `components/ui/dropdown-menu.tsx`; create `features/shared/{Breadcrumbs,PageSections,FilteredEmpty}.tsx`.
- [ ] Tests: `alertdialog` with focus on cancel; reset clears the filters; last crumb `aria-current`; sections list only headings present. Implement, use, commit.

### Task 5: Messages and search (U7, U8)
**Files:** Backend `modules/messaging/message_schemas.py` and its repository; frontend `messaging/conversation/MessageItem.tsx`, `search/snippet.ts`.
- [ ] Tests: author carries `photo_tag`, none for a deactivated person; avatar is decorative; `plainSnippet` keeps `⟦…⟧`. Implement, `npm run generate:api`, commit.

### Task 6: Activity and mail (U9, U10)
- [ ] Tests: entries under day headings; the row opens the target and reads it; without target no link; "Neue Mail" in the header. Implement, commit.

### Task 7: Ticket, people, approval, epics, chat (U11 to U15, U17)
- [ ] Tests: the link's menu holds the rare actions; user menu holds sign out and deactivate; the approval names the space, never `space_id=`; legend in words; `/chat` without AI explains. Implement, commit.

### Task 8: Proof and documents
- [ ] All frontend, backend and browser checks; the app by eye (dark, 390 px, English); tour pictures; `RELEASE-NEXT.md`, both languages; `CLAUDE.md`; fresh review and fixes.
