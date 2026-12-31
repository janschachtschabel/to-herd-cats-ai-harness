# Open Knowledge Format

**English** · [Deutsch](de/OKF.md)

The [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format)
(OKF) is an open format for knowledge that people and AI tools read alike: a folder of
Markdown files, each saying at its top what it is. A space of the wiki leaves as such a
bundle, and a bundle from another tool arrives as pages. The app writes version 0.3.

## For people

### Taking a space along

"Actions for this space" (the three dots) → "Export as Open Knowledge Format (ZIP)".
Everybody who reads the space can do it and gets what they may read: readers get no drafts.

Unpacked, the ZIP can be read by any tool that knows OKF, opened by an AI assistant that
works with files, or kept in a Git repository. The same ZIP can be imported here again.

### Bringing a bundle in

1. Pack the bundle's folder into a ZIP.
2. In the app, open the space: "Actions for this space" → "Import Markdown …". Only the
   space's managers may import. Try it in a space of its own first when you are not sure.
3. The app sees by itself that the ZIP is a bundle. At the end it says how many pages and
   files arrived and what it left out, with the reason.

What arrives:

- **Concepts** (the Markdown files) become pages, **folders** become pages with subpages. A
  folder without a concept of its name shows what its `index.md` says. The order of the
  pages follows the `index.md` files.
- **Links** between concepts lead to the right page, also to a heading. A link to something
  the bundle does not hold stays as it was written.
- **Tags** become tags of the page, `status: draft` makes a draft. **Everything else at the
  top of a file** (`type`, `description`, `sources` and so on) stands above the page's text
  as its properties; you change it under "More actions" → "Properties …".
- **Other files** are attached to the page that uses them; those no page uses go to the
  space's page for loose files ("Files").

Pages that are there already stay as they are; links lead to them.

## How it works

- **When a ZIP counts as a bundle:** the `index.md` at its root (or in its one folder) names
  an `okf_version`. A ZIP without one counts too when every Markdown file in it names a
  `type` and none links with `[[…]]`. Anything else is read as Markdown, or as an Obsidian
  vault.
- **Names:** a page is `<path>.md`, its subpages lie in `<path>/`. OKF reserves `index.md`
  and `log.md`, so a page with one of these addresses is written as `index-page.md` or
  `log-page.md` and comes back under that address. Files lie in `_attachments/<path>/`.
- **`type`** is required by the format. It is the page's property `type`, else `Wiki Page`.
  The `description` is the page's property of that name; the listings use its first words
  when there is none.
- **`generated`** names who wrote the version shown and when: `human:<id>` for a person,
  `process:<id>` for an AI member. Ids only, never a name or an address.
- **`log.md`** lists the newest published changes by day.
- **The AI lock travels with the bundle:** a locked page says
  `x-to-herd-cats-ai-locked: true`, and where a file is locked,
  `_attachments/to-herd-cats-ai.json` says for each file whether it is. An import only
  locks, it never unlocks, and locks in doubt: when that list is missing or damaged, or does
  not know a file. `no_ai` at the top of a file locks as well. Another tool may not know this
  mark: whoever passes a bundle on passes on its locked pages too.
- **Limits:** as for every import, 100 MiB, 200 MiB unpacked and 2,000 entries. Raw HTML in
  a page is shown as text. Tags longer than the app allows are left out.
- `[[Title]]` and pictures become ordinary links in the bundle, as OKF asks for; they come
  back as links by address.

The import names a reason for each entry it leaves out: "the bundle's index or log, not a
page" is normal for those files, as the app keeps both itself.
