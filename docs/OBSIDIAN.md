# Obsidian

**English** · [Deutsch](de/OBSIDIAN.md)

A space of the wiki and an [Obsidian](https://obsidian.md) vault understand each other in
three ways: a whole vault arrives by import, a space leaves as a vault by export, and a
folder of a vault stays in step with a space, both ways, through a plugin that comes with
the app.

![The dialog "Connect Obsidian" with the plugin and the steps](images/tour/en/64-obsidian.webp)

## For people

### Bringing a vault in

1. Pack the vault's folder into a ZIP on your computer.
2. In the app, open the space and choose "Actions for this space" (the three dots) → "Import …". Only the
   space's managers may import. Try it in a space of its own first when you are not sure.
3. The app sees by itself that the ZIP is a vault. At the end it says how many pages and
   files arrived and what it left out, with the reason.

What arrives:

- **Notes** become pages, **folders** become pages with subpages. A folder and a note of
  the same name (`Project/` and `Project.md`) become one page.
- **Pictures and files** from anywhere in the vault are attached to the note that uses
  them. Files no note uses go to the space's page for loose files ("Files").
- **Links** lead to the right page, also with an alias (`[[Plan|our plan]]`) and to a
  heading (`[[Plan#Costs]]`). **Embeds** show the picture, with its size
  (`![[sketch.png|300]]`).
- **Tags** from the properties and from the text become tags of the page. Whoever may not
  make tags in the space keeps unknown ones in the properties.
- **Properties** stay as they were written.

A ZIP may hold 100 MiB, 200 MiB unpacked and 2,000 entries. A larger vault comes in
through the [plugin](#keeping-a-folder-and-a-space-in-step), which sends file by file.

### Taking a space along

"Actions for this space" (the three dots) → "Export for Obsidian (ZIP)". Unpack it and open the folder in Obsidian as
a vault. Links, embeds, tags and properties are written the way Obsidian writes them. The
same ZIP can be imported again without losing anything; it also remembers the order of the
pages, which page each file belongs to and which files are locked for AI. You get what you
may read: readers get no drafts.

### Keeping a folder and a space in step

The administration switches this on once ([below](#for-the-administration)). Guests cannot
use it.

1. In the app, open the space: "Actions for this space" (the three dots) → "Connect with Obsidian …".
2. Download the plugin and unpack the ZIP into the folder `.obsidian/plugins` of your vault.
   Folders that begin with a dot are hidden on many computers; Obsidian opens the right
   place under Settings → Community plugins, with the folder icon beside "Installed
   plugins". On a phone, let the vault's own sync bring the plugin over.
3. In Obsidian, switch on "To Herd Cats Sync" under Settings → Community plugins.
4. In the app, make a **key**, one for each device or vault. It is shown this once.
5. In the plugin's settings, enter the app's address, the key and a folder. Without a
   folder it makes one with the space's name.

From then on, the plugin works while Obsidian is open: a few seconds after you write, and
once a minute for what others changed in the app. The command "Sync now" does it at once.

Only that one folder is sent. **Everything in it can be read by whoever reads the space.**
That includes a picture only a draft shows so far. Notes elsewhere in your vault never leave
your device, and neither do hidden folders such as `.obsidian`.

What happens when…

- **…both sides changed the same note:** nothing is lost. The app's text stays in its place,
  yours lies beside it as "Name (conflict 2026-12-25 1430)". That copy stays on your device
  until you have sorted it out and deleted it.
- **…both have a note from before:** if the two texts differ only in how properties are
  written (`tags: [a]` or a list), nothing happens. Otherwise it is as if both changed it.
- **…something in the app already has the name**, maybe something you may not see: the
  plugin says so and tries again as soon as the app's side changes.
- **…this device cannot create, rename or delete a file** (the disk is full, for example):
  the plugin names it, goes on with the others and tries again with the next run.
- **…a backup was restored in the app:** the plugin notices and compares everything anew.
  Nothing is deleted; notes made since the backup go to the app again.
- **…you delete a note:** it goes to the app's trash. A page deleted in the app goes to the
  trash you chose in Obsidian. **Pictures and other files have no trash in the app:** deleted
  is deleted there. When a page goes to the trash and another published page still shows its
  picture, the picture belongs to that other page from then on. If only a draft shows it, it
  stays with the page in the trash and is back when the page is restored.
- **…you delete a note and give its name to another one:** the deleted one goes to the app's
  trash, the other page gets the new name.
- **…very many files are gone at once** (more than ten and more than half): the plugin stops
  and asks before it deletes anything. Losing the connection never deletes anything.
- **…you may only read the space:** you get everything, and what you change stays in your
  vault. Deleting needs the role that may put pages into the trash (moderator); otherwise
  the plugin says that the app refused it.
- **…you rename or move a note:** the page keeps its history, its discussion and its links
  by address. Obsidian rewrites the `[[links]]` in your vault. If you rename a page in the
  app, `[[Title]]` in other pages stays as written, as everywhere in the wiki.
- **…someone is writing on the page live:** what you send from Obsidian becomes a new
  version, and the open editor says that the page has changed.

You see your connections in the same dialog and can end each one. The notes stay on both
sides.

### What a page shows

| Written in Obsidian | On the page |
|---|---|
| `> [!tip] Title` | a coloured box; `[!tip]-` can be opened |
| `==important==` | highlighted |
| `![[picture.png\|300]]` | the picture, 300 pixels wide |
| `![[Other note]]` | a link to the note, not its text |
| `%%comment%%`, `^block-id` | not shown while reading |
| properties | a list above the text; change them under "More actions" → "Properties …" |
| `$x^2$` | stays as written: formulas of the app are `` $`x^2`$ `` ([Wiki](WIKI.md#two-editors)) |
| Dataview, Templater, canvas | kept as text or file, not run |

The visual editor keeps all of this when you edit a page.

## For the administration

**Administration → Integrations → "Obsidian"** (owners and administrators). It is off at
first, also after an update. Import and export work without it.

Switching it off **ends every key for good**; whoever wants to go on makes a new one after
it is switched on again. Making someone a guest or deactivating them ends their keys too.
Someone who leaves a space keeps the notes that are already on their device, and gets
nothing more. The audit log names every connection made and ended, never the key.

The plugin speaks to the app's own address over https. A reverse proxy needs no extra rule
as long as it lets request bodies of the attachment size through.

## How it works

- **The key** `herd_obs_…` opens one space with the rights its person has there at that
  moment, and only the routes under `/api/obsidian/vault`. Only its SHA-256 is stored. In the
  vault it lies in the device's local storage, never in a file that a sync could carry away.
  At most 10 per person; 600 calls a minute with each key, in place of the write limit of people
  ([Security](SECURITY.md)). With a second factor, making one needs a code.
- **Names:** a page is `<Title>.md`, its subpages lie in `<Title>/`. Characters that file
  systems or Obsidian's links do not allow become a space, and the true title is then kept
  as `title` in the properties. Siblings of the same name get " 2", " 3" (upper and lower
  case do not count).
- **File names that Windows or Android refuse** (`What is this?.png` from a Mac) are given
  out everywhere without those characters: `What is this.png`. Links with the old name still
  find the file.
- **An empty page with subpages** is only a folder in the vault. Files uploaded in the app
  lie in `_attachments/`.
- **Properties the app keeps itself:** `tags`, `title` (when the file's name could not hold
  it), `status: draft` and `no_ai`. They are written first; all others keep every character,
  at most 20,000. A note with `status: draft` becomes a draft.
- **The AI lock:** import and sync lock, they never unlock. A file that comes to another page
  stays locked if it was locked itself or through its old page.
- **Versions:** every write names the version it read, else it is refused. Saves of one
  sitting (10 minutes) are one version of the page.
- **Files:** what the app takes as an [attachment](WIKI.md#versions-trash-tags-attachments-search),
  up to 25 MiB each. Others stay in the vault and the plugin names them.
- **A difference that remains:** a picture that arrives long after its note is shown once
  the note is saved again.
- **Renamed and changed while Obsidian did not see it** (in the file manager with Obsidian
  closed, for example): the app then takes the file for a new one and the old one for
  deleted. If a picture was locked for AI, lock it again afterwards. Notes carry their lock in
  their text (`no_ai: true`) and keep it.
- **Not included:** Obsidian's own settings and plugins, and an entry in Obsidian's
  directory of community plugins. The plugin has the same licence as the app; its source is
  in `frontend/obsidian`.
