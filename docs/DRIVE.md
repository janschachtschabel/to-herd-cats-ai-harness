# Google Drive

**English** · [Deutsch](de/DRIVE.md)

With Google Drive, people connect their own Drive or a space's, so that files can be
referenced and read from pages, tickets and spaces. Built with M11 (completed on
17.12.2026, not yet checked against real Google, question J1): the foundations
(Task 1: accesses, rights, switches), the read-only Drive client (Task 2), the
**connections** (Task 3), the **links** on pages, tickets and spaces (Task 4),
**browsing folders and the search** (Task 5), **taking a file over as a page**
(Task 6), the **interface** for it (Task 7), **agents that read Drive** (Task 17), and
operation (Task 21). Demonstrated in [`demo/m11.md`](demo/m11.md) (German). M5 rest
(Task 9) added the **copy as an attachment**.

![A ticket with a Drive folder attached, besides status, assignment, due date, sprint and tags](images/tour/en/19-ticket.webp)

![Administration → Integrations: the switches for Google Drive and mail, the Google apps and every Drive connection](images/tour/en/35-integrations.webp)

## For people

- **Where to find what**: Your own connections are in your **profile** under "Google
  Drive" (connect, connect again, rename, disconnect). A space's connection and the
  files on the space itself are on the **space's page**; it also says there who sees
  what through the space's connection. Below a **page** and in a **ticket** there are
  "Drive files" with "Attach a Drive file". The **Drive search** is a page of its own,
  reached through the command palette ("Search Drive for …", offered to whoever may
  connect Drive or has already seen a linked folder); it asks Google only when you
  press "Search". After the consent at Google you come to a page that says how it
  went and leads back to the page you set out from.
- **What the interface lets Google be asked**: The list of links never asks Google. Only
  "Details", a folder's "Content", browsing while attaching, the search, "Take over as a
  page" and "Copy as an attachment" ask Google, each on an explicit press; each of these
  requests counts against the 60 per person in 10 minutes, and none is repeated on its
  own: not after a refusal or an error (not even after an error at Google), nor when
  rights change or the network comes back. Only a request that never reached the network
  is repeated once.
- **Your own connection**: Whoever in the company may use Drive (all active people
  except guests, as long as the administration has switched Drive on) connects up to
  **three** Google accounts of their own. When connecting, Google asks for consent;
  only after that is the connection **active**. You can change the name ("Google
  Drive" if none was chosen) at any time.
- **A space's connection**: Whoever moderates a team or open space connects it with
  **one** Google account. Everyone who reads the space sees the connection and later
  reads through it; only the moderators can change it, connect it again and
  disconnect it. A personal space has no space connection (your own connection serves
  for that).
- **What a list shows**: your own connections and those of your spaces, with name,
  kind (your own or a space's) and state; never a token or the Google account itself.
  Others do not see a person's own connection, not even the administration through
  the list.
- **States**: *active*; *connect again* (the consent is still missing, Google no
  longer accepts the access, or the administration has changed the Google app);
  *paused* (the administration has switched Drive off, or the person's account is
  deactivated).
- **Connect again** keeps the connection and everything attached to it. The consent
  must come from the **same Google account** as the first time; if it comes from
  another one, nothing changes and the page says so.
- **Disconnect** revokes the access at Google and removes the connection; links that
  used it stay with their title. Disconnecting also works while Drive is switched off.
  Google revokes the whole consent of this Google account for this app: if a second
  connection (your own or a space's) uses the same Google account and the same app, it
  must be connected again afterwards.
- **A failed consent** (Google does not answer, another account) changes nothing and
  revokes nothing: the new tokens are only forgotten, so that a running connection of
  the same account keeps working. (Still to be confirmed against real Google,
  question J1.)
- **Notification**: When a connection must be connected again, its person learns of
  it, for a space everyone currently moderating it, once in the activity; if the
  access was lost while the connection was paused, the notice comes when it is
  resumed.
  The notice names the connection's name and its current state.
- **Links**: A file or a folder from Drive can be attached to a page, a ticket or the
  space itself (at most 50 per page or ticket, 200 on the space). Whoever can read the
  target sees the link with the title the file had when it was attached, its kind and
  the link to Google, nothing more. Size, date and content are shown only by opening
  the details, and only to whoever can open the file at Google themselves: through
  their own connection, or through the space's if the link was made through it.
  Whoever cannot, and whoever opens a file that no longer exists, gets the same
  answer.
- **Attaching** is allowed to whoever may edit the target (for the space itself: the
  moderators), through their own connection any file it opens. Through the space's
  connection, the moderators attach any file; everyone else only what lies in a folder
  already linked in the space through this connection. Whoever may edit the target and
  can open the file refreshes the title.
- **Lock for AI**: the moderators can lock a link; only they can detach a locked link
  too (otherwise detaching and attaching again would lift the lock). A link shows when
  the same file is locked elsewhere, but not where. No agent sees anything locked, nor
  anything from a space that does not allow AI.
- **Folders**: A linked folder can be opened and browsed downwards, through the same
  connection as its details, at most five folders deep; folders on the deepest level
  are no longer buttons but only lead to "Open at Google", and the list says so.
  Through a space's connection you reach in this way only what really lies in the
  folder; everything else of the same Google account stays hidden. When a folder is
  attached, the system reads once which subfolders it has (up to 200 folders, five
  levels); "Read the subfolders again" repeats that when the folder has changed.
- **Browsing the whole account** (to choose a file to attach) is possible only for
  whoever manages the connection: your own for its person, as long as she may connect
  Drive (not as a guest or while Drive is switched off), a space's for the moderators.
  The top is called "My Drive" for your own connection and "The space connection's
  Drive" for a space's. The profile says "Drive is switched off" only when one of your
  own connections really rests because of that; otherwise (for example as a guest) it
  says that you cannot make a new one but can let go of the existing ones.
![The Drive search with a hit in a linked folder, with "Open at Google" and "Take over as a page"](images/tour/en/44-drive-search.webp)

- **Search**: The Drive search finds files by their text in all linked folders (and
  their subfolders as read) whose links you can read, each through the connection
  through which you would also open the details. It asks Google anew for every search;
  nothing is stored. Which subfolders it searches it knows from the last reading; a
  hit through a space's connection counts only if its folder still lies below the
  linked folder at Google (checked at every search). A folder that was moved elsewhere
  thus yields nothing more; the search finds new subfolders only after "Read the
  subfolders again". If there are very many folders, only some are searched and the
  answer says so. If something about the folders changed between two pages of the
  answer, you must search again. The Drive search does not search files linked one by
  one (Google cannot limit a search to single files), only folders.
- **Take over as a page**: Whoever may create pages in a space and can open a file makes
  a page draft from it, a copy at that moment; the new page carries a link to its
  source. This works with the linked file itself or with a file in a linked folder
  (whether it still lies there is checked at Google). Google Docs come as formatted
  text, Google Sheets as a table (the first sheet, at most 500 rows), Google Slides as
  text, as well as text, Markdown and HTML files (HTML only as text: scripts, forms and
  images are dropped) and CSV files as a table (like a Sheet; separated by comma,
  semicolon or tab, whichever the first line holds most often outside quotes; a cell
  over 1,000 characters is cut and the page reported as truncated). Whether a file can
  be taken over, the server says for each link and each entry of a list; where it
  cannot, the dialog says so before Google is asked. PDF and Office files cannot be
  taken over; copy them to a page as an attachment (next point). At most 5 MiB per file
  (Google's own limit for the export also counts as "too large"). If the file is locked
  for AI (its link, that link's page, the same file elsewhere or a locked folder above
  it, whichever link you take it over through), the page is created locked as well; so it
  is when the space of the link you take it over through has the AI policy "No AI",
  whatever space the page goes to. The new page's link to the file is locked with it, and
  one locked link counts for the whole organisation: agents then read this file through no
  other link either, also in spaces that allow AI, until the page and its link are
  unlocked or gone. People notice nothing of it. The dialog says so beforehand. A later lock, or a
  policy changed later, no longer reaches the copy. Which folders lie above the file is seen by the
  connection you take it over through: a file that was shared directly with a person and
  lies at Google in a locked folder that this connection does not see is taken over
  through the person's own connection as an unlocked page. Plain text is not read as
  formatting: `- item` or `---` makes no list and no heading; bare addresses
  (`https://…`, `mailto:`) do become links, as everywhere in the wiki (only these three
  kinds). Through a space's connection a page is created only in that space; you take a
  file over into another space only through your own connection.
- **Copy as an attachment** (M5 rest, Task 9): Whoever may edit a page and can open a
  file attaches a copy of it to that page, as it is now; later changes at Google do not
  follow, and nothing leads from the copy back to Drive. Offered for every file with
  content of its own (PDF, Office, images, text, ZIP …), on the link, in a linked
  folder's content and on a hit of the Drive search; Google Docs, Sheets and Slides have
  no file to copy, take them over as a page. The page the link hangs on is preselected.
  From then on the copy is an attachment like an uploaded one: whoever reads the page
  downloads it, even without access at Google; the same file types, the same size (25
  MiB) and the same virus scan apply, and text, Markdown, CSV and HTML are converted
  ([`WIKI.md`](WIKI.md#attachments-as-markdown-since-m5-rest)), PDF and Office files too
  where the role `convert` runs
  ([`WIKI.md`](WIKI.md#pdf-and-office-files-the-role-convert)). If the name has no
  ending, the copy gets that of its type. If the file is locked for AI anywhere, or
  the link's space has the AI policy "No AI", so is the attachment; the same holds here as for taking over as a page, and a space's
  connection likewise copies only to pages of that space. A lock set while the copy is
  still running reaches it. A large file can take a minute or more; the dialog says that
  the copy is running and may be closed, the copy then goes on, and the page shows
  whether the file is attached.
- **Disconnecting** a connection leaves its links standing with their title. When the
  moderators connect the space again, the new connection takes over the links that
  were made through the old space connection; whoever attaches such a file again
  rebinds the old link instead of making a second one.

- **Agents** (Task 17) read Drive as you do, only less: they see the links of a
  ticket, a page or a space, search in linked folders and read the text of a linked
  file, never more. A link in a space whose AI policy does not allow it, or one locked
  for AI (even if only the same file elsewhere, its page or a folder above it is
  locked), does not exist for agents. Through a space's connection an agent reads what
  was attached through it; through your own connection only when it works for you
  alone (in your direct message with it or in your own automatic task), and what it reads
  that way it passes on nowhere else without a release. What that means in detail:
  [`AI-AGENTS.md`](AI-AGENTS.md#reading-drive-since-m11).

## For the administration

How to make the Google app at Google, step by step and shared with sign-in, calendar
and Gmail: [Setting up Google](GOOGLE.md).

- **Drive apps**: The administration adds a Google app for Drive (name, client ID,
  client secret; endpoints and the scope "read Drive" come from the template) and
  registers the callback address shown at Google. People choose among these apps when
  connecting; they see only their names.
- The page **Administration → Integrations** (`/admin/integrations`, for whoever
  manages Drive or mail) holds the switches, the Drive apps (create from the template,
  copy the callback, remove; changing stays with the API) and the overview of Drive
  connections with "Disconnect". Only the switches you touched are sent; whoever
  manages only mail sees the Drive switch but does not change it.
- The switch for Drive is among the integrations; it is **off** at first. Switching
  it off pauses every connection; switching it on resumes exactly those the switch
  paused (that of a deactivated person stays paused until she is active again).
- Whoever manages Drive sees **all** connections in the overview with person or
  space, name and state, never content, and can disconnect any of them (recorded as
  disconnected by the administration). The administration cannot read through someone
  else's connection; when an administrator reads through the connection of a space
  she is not a member of, that is recorded.
- A space's connection runs through the Google account of the moderator who gave
  consent, and **stays in operation** when that person is deactivated or leaves the
  space (only personal connections are paused). If the account should no longer read,
  the space's moderators disconnect the connection (also while the switch is off) or
  the administration does so in the overview; then the moderators connect the space
  again with another account.
- When the administration changes the endpoints of a Drive app, its accesses are
  lost: the connections stay, stand at *connect again*, and their people or
  moderators are notified. Connecting again then goes through a Drive app.

- Administration power opens no link through another person's connection; lists
  across several targets show only links from spaces you are a member of. Whoever
  cannot read a target learns nothing about its links.

For developers: `backend/app/modules/drive/` (`accounts.py`, `ending.py`,
`notifications.py`, `consent.py`; links: `links.py`, `details.py`, `link_store.py`,
`attaching.py`, `sight.py`; folders and search: `walk.py`, `browse.py`, `search.py`,
`search_plan.py`, `search_check.py`, `search_cursor.py`; take-over: `takeover.py`,
`taking_over.py`, `locks.py`; copy as an attachment: `copying.py`, shared with the
take-over `fetching.py`; the converters in `backend/app/modules/conversion/`),
`oauth/purpose_hooks.py`; interface `frontend/src/features/drive/` and
`features/admin/integrations/`; section "Reference".

## Operation

- One setting: `HERD_DRIVE_READ_MAX_BYTES` (API, default 5 MiB, 64 KiB to 25 MiB), the
  most of a file that a take-over as a page reads (Google's export or the file, counted
  unpacked; a size Google states is compared beforehand); since Task 17 the worker reads
  it too, for `read_drive_file`. A copy as an attachment has the limit of every
  attachment instead (`HERD_ATTACHMENT_MAX_BYTES`, 25 MiB) and 60 seconds for the
  download, which goes piece by piece into a file under `HERD_DATA_DIR/tmp`, never whole
  into memory. In addition `HERD_DRIVE_MAX_READS_PER_RUN` (worker, default 30, 1 to
  1,000): at most this many calls of `search_drive` and `read_drive_file` that asked
  Google does one run of an agent make; tool calls are counted, not requests to Google
  (a search makes several, review M11 R17-4). Both are in the Compose files (API and
  worker, or worker only) and in the chart (`drive.readMaxBytes`,
  `drive.maxReadsPerRun`); in the Docker server stack the defaults apply. The worker reaches
  Google like the API through the egress guard (`HERD_AI_EGRESS_PROXY`, with
  `networkPolicy.enabled` through `networkPolicy.aiEgress`).
- Callback addresses: Each Google app has its own
  (`https://<domain>/api/ai/oauth/<app id>/callback`). Whoever connects calendar,
  Drive and Gmail registers all three at Google (those of the calendar app, the Drive
  app and the mail app); see [`MAIL.md`](MAIL.md#for-the-administration). Whether Google
  must verify the app beforehand is still to be confirmed with real Google (J1).
- Metrics: `herd_drive_calls_total{op,outcome}` (API and worker; `op` `about`, `get`,
  `list`, `export`, `download`; `outcome` `ok`, `missing` (403/404: the file is not
  there for this connection), `http_4xx`, `http_5xx` or Google's code without
  `google.`, for example `timeout`, `throttled`, `not_authorized`, `too_large`) and the
  gauge `herd_drive_accounts{state}` (worker, from the database: `active`,
  `needs_reconnect`, also a connection without access, `paused`). Never a file ID, a
  name or an account in a label.
- Alert `HerdDriveAccountsFailing` (chart, `metrics.prometheusRule.enabled`): more than
  half of the requests to Google in 30 minutes failed (at least 10; `missing`,
  `too_large` and `throttled` do not count) or at least half of the connections stand
  at *connect again* (at least 3, for half an hour); for 15 minutes.
- The identity of a Google account is stored only as an HMAC under
  `HERD_SECRET_KEY` (with the key's fingerprint; after a key change
  `HERD_SECRET_KEY_PREVIOUS` counts too, and an unknown key learns the account anew at
  the next connect). Without a key, connecting fails (`failed`).
- When connecting, the server asks once `GET https://www.googleapis.com/drive/v3/about`
  (`fields=user(permissionId)`) through the egress guard, with no transaction open.
- Retention: A connection stays until it is disconnected or its person or space goes
  (then it is revoked at Google first). A link stays until it is detached or its
  target goes (a page only once it is deleted from the trash).
- Links ask Google only when attaching (`files.get`, through the space's connection
  for non-moderators also at most 5 steps up the folders), when the details are opened
  and when the title is refreshed, each with no transaction open; a list never asks
  Google. Details count 60 per person in 10 minutes (429 `drive.limited` with
  `Retry-After`). Attaching and refreshing the title count only against the general
  write limit (120 per minute), not against these 60 (review M11 R4-4: decided so);
  through a space's connection an author can therefore make more requests against its
  Google quota than by opening: up to 6 per attachment, and for a folder she may
  attach, the reading of its subfolders as well. A refused attachment reads no folder
  (review M11 R5-2).
- Folders and search (Task 5): Reading a folder (when attaching and on "Read the
  subfolders again") asks Google at most 20 times in at most 20 seconds (`files.list`
  for subfolders, up to 40 folders per request). Browsing (a folder, an account) is
  one page of `files.list` and one `files.get` for each step of a path; the search at
  most 8 requests `fullText contains` per search, at most 8 per page of the answer, and
  for hits through a space's connection at most 40 `files.get` per page of the answer
  to check their folders upwards (what is left unchecked after that is missing and the
  answer says `truncated`; review M11 R5-4).
  Browsing, the search and "Read the subfolders again" count with the details under
  the same 60 per person in 10 minutes. The pages' cursors are sealed with a key
  derived from `HERD_SECRET_KEY`; after a key change, running cursors are invalid (422,
  start again).

## Reference: the rules in detail

- Table `drive_account` (migration `c7e2a4f9d1b3`): `owner_id` or `space_id`,
  `connector_id` (`NULL` when the access is deleted, shown as `needs_reconnect`),
  `label` (1–120), `google_sub_hash`, `state` (`active`, `needs_reconnect`, `paused`),
  `pause_code` (`switch_off`, `user_deactivated`), `last_code`, `version`. At most 3
  per person and 1 per space, counted under the advisory lock `drive-accounts:<id>`
  (409 `drive.account_limit`, `details.limit`).
- Routes (all `COUNTED`):
  - `GET|POST /api/drive/accounts`: your own and those of your spaces (never by
    administration power); connecting needs `drive.connect` (the switch is held
    `FOR SHARE` meanwhile), answer 201 with `account` and `authorization_url`.
  - `PATCH /api/drive/accounts/{id}` (`label`, `version`), `DELETE …?version=` (204),
    `POST …/{id}/reconnect` (`version`, `oauth_client_id` only if the access was lost:
    otherwise 422 `drive.app_required`). Someone else's own connection, also for the
    administration, and that of a space you do not read: 404
    `drive.account_not_found`; changing a space's needs `drive.moderate` (403); a wrong
    `version`: 409 `drive.account_version_conflict` with `details.current_version`.
  - `GET|POST /api/spaces/{id}/drive-account`: reading with `drive.read`, connecting
    with `drive.moderate` and `drive.connect`; a personal space 422
    `connector.space_invalid`.
  - `GET /api/admin/drive-accounts`, `POST /api/admin/drive-accounts/{id}/disconnect`
    (`drive.manage`).
  - Drive apps (OAuth clients with purpose `drive`, `drive.manage`, audited
    `oauth_client.*`, never a secret in the answer): `GET
    /api/admin/drive/oauth-clients`, `POST …/google` (`name`, `client_id`,
    `client_secret`; Google's endpoints, issuer and the scope
    `https://www.googleapis.com/auth/drive.readonly`, plus `access_type=offline` and
    `prompt=consent`), `GET|PATCH|DELETE …/{id}` (`version`; new endpoints disconnect
    the accesses, deleting an app in use 409 `oauth_client.in_use`). For people `GET
    /api/drive/apps` (`drive.connect`, only `id` and `name`).
- Return from Google: `/drive/connected?status=connected|denied|failed|invalid|issuer_mismatch|other_account`.
  `other_account`: the consent came from another Google account; nothing is stored.
  With `failed`, `other_account` and `invalid` the new tokens are only forgotten, never
  revoked (a revocation would take the whole consent of account and app at Google,
  the tokens of a running connection too; review M11 R3-2; to be confirmed against
  real Google at J1).
- Audit (only IDs, reasons, numbers): `drive.connected` (`ownership`, `first`,
  `space_id`), `drive.account_identity_relearned` (`ownership`, `space_id`: an account
  whose identifier lay under an unknown key, learned anew), `drive.renamed`, `drive.disconnected` (`reason`: `disconnected`,
  `by_admin`, `user_deleted`, `space_deleted`), `drive.paused`/`drive.resumed`
  (`reason`, `count`, `ids`).
- Notification `drive_reconnect` (target `notification.drive_account_id`, one per
  person and connection, renewed): when Google refuses the consent (`last_code` a
  `google.*` code) and when the access is lost (`drive.access_lost`), only on the turn
  from *active*, and when a paused connection is resumed that was connected once and
  lost its access meanwhile (switch, reactivation). The activity shows it to the
  connection's person or to those who moderate the space now (`drive_account`: `id`,
  `label`, `space_id`, `state`).
- Lock order: switch → `drive_account` → access. Deactivating and reactivating also
  hold the switch `FOR SHARE` before they pause or resume connections; changes in bulk
  lock the rows by `id`.
- Table `drive_link` (migration `d8f3b1a6c4e9`): always `space_id`, exactly one of
  `page_id`, `ticket_id` (both `ON DELETE CASCADE`) and `space_target`;
  `account_id` (`ON DELETE SET NULL`: the link stays with its title), `via_space`
  (made through a space connection), `file_id` (Google's characters, ≤ 128),
  `title` (≤ 255, when attached), `mime`, `is_folder`, `no_ai`, `added_by_type`/
  `added_by_id`, `version`; unique per target and `file_id`; index `(org_id, file_id)
  WHERE no_ai`.
- Routes (all `COUNTED`): `GET|POST /api/pages/{id}/drive-links`,
  `/api/tickets/{number}/drive-links`, `/api/spaces/{id}/drive-links` (the target read
  as its own route reads it: unseen, its 404; attaching with `account_id`, `file_id`,
  `no_ai`, 201; lists paged, stored fields only, `web_link` from the checked
  identifier, `locked_elsewhere`). `GET /api/drive/links/{id}`
  (details: `link`, `access`, `file` with name, kind, size, change; `access: false`
  and `file: null` alike for missing access and a vanished file; counted under
  `long:drive:<principal>`), `PATCH …/{id}` (`no_ai`, `version`; `drive.moderate`),
  `DELETE …/{id}` (editing the target; a link locked for AI also `drive.moderate`,
  else 403, review M11 R4-1), `POST …/{id}/title` (`version`). A link whose target
  you do not read: 404 `drive.link_not_found`. Codes: 404 `drive.file_not_found`
  (every refusal of a connection or file alike), 409 `drive.link_exists`,
  `drive.link_limit` (`details.limit`), `drive.link_version_conflict`
  (`details.current_version`), 502 with Google's code.
- Lock order of links: target (page, ticket; the space under the advisory lock
  `drive-links:<id>`) → `drive_account` (`FOR SHARE`, read afresh when writing: a
  connection paused, to be connected again or disconnected meanwhile is 404
  `drive.file_not_found`, review M11 R4-2) → `drive_link`; counting happens under the
  target's lock (`test_two_sessions_cannot_both_add_the_fifty_first_link`).
  Connections Google refuses when opening are locked by `id` (R4-3).
- Outbox `drive_link.created|updated|deleted` (only `link_id`), live `drive.changed`
  (only `space_id`, to the members with `drive.read`, never by administration power);
  a ticket's timeline `ticket.drive_linked`/`ticket.drive_unlinked` (only the link's
  identifier). Audit `drive.link_locked` (`no_ai`, `space_id`). No title in outbox,
  live, audit, log or metric (`tests/test_private_path_drive.py`).
- The one rule of who sees links: `drive/sight.py` (`readable_links_sql`,
  `for_agents_sql`: space in `ai_space_ids`, no lock on the link, on its page or on
  the same file anywhere; `locked_elsewhere_sql`).
- Folders (Task 5, migration `f2a6c8e4b1d7`): `drive_link.folder_ids` (JSONB, the
  folder and the folders below it that the last reading found, 1–200, the folder
  first), `walked_at`, `walk_truncated` (the reading stopped with more to find: 20
  requests, 20 s, 200 folders, 5 levels, a failure at Google); only on folders (check
  `ck_drive_link_walk`). `DriveLinkOut` shows `walked_at` and `walk_truncated`, never
  the folders. `POST /api/drive/links/{id}/walk` (`version`; editing the target, a
  connection that opens the folder; a link to a file 422 `drive.not_a_folder`; 409
  `drive.link_version_conflict`), `drive_link.updated`. When attaching, a folder is
  read only once the attachment is admitted and the target has room (otherwise 404 or
  409 without a further request, review M11 R5-2). If Google refuses a connection
  when opening, that is noted in a short transaction of its own before anything more
  is asked (review M11 R5-1).
- `GET /api/drive/links/{id}/children?path=…&limit=&cursor=`: the content of the
  folder, or of the folder that `path` (at most 5 identifiers) leads to below it; each
  step must be a folder whose `parents` name the one before, else 404
  `drive.file_not_found` (also for a folder that no connection of the person opens).
  Connection as for the details (the space's only for a link made through it, an
  admin outside the space audited).
- `GET /api/drive/accounts/{id}/browse?folder=&q=&limit=&cursor=`: root, a folder or
  files whose name contains `q`, across the whole account; only your own connection
  (with `drive.connect`, else 404 `drive.account_not_found`, review M11 R5-3) or a
  space's with `drive.moderate` (someone else's: 404 `drive.account_not_found`, a space
  you read without moderating it: 403); not active: 409 `drive.account_unavailable`
  with `details.state`.
- `GET /api/drive/search?q=&limit=&cursor=`: answer `items` (each `link`, a
  `DriveLinkOut`, and `file`: `id`, `name`, `mime`, `kind`, `size`, `modified`,
  `web_link`, `convertible`, `copyable`), `next_cursor`, `truncated`. `convertible` (on
  `DriveLinkOut` and every entry of the lists, review M11 R7-4) says, by
  `takeover.convertible_type`, whether "Take over as a page" can convert the type;
  `copyable` there says, by `fetching.copyable_type`, whether the file has bytes of its
  own (everything but Google's own types `application/vnd.google-apps.*`); the interface
  keeps no list of types of its own. The folder links you read
  (`readable_links_sql`, at most 500, oldest first), each through one connection: the
  space's if the link was made through it and you hold `drive.read` there; else your
  own through which it was attached, else your own oldest active one; never another
  person's. Per connection its folders (`folder_ids`, else the folder) in requests of
  at most 40, at most 8 requests; more, a refused connection or Google's
  `incompleteSearch`: `truncated`. A page of the answer is one page of Google's answer
  to one request. A hit names the oldest link whose folder contains it, read again
  after Google's answer. Through a space's connection a hit counts only if its folder
  still lies below the linked one: checked upwards after the search
  (`search_check.still_below`: at most 5 steps, at most 40 `files.get` per page of the
  answer, each folder once; the rest is missing, `truncated`; review M11 R5-4).
  Without this check the search works on the last reading (`folder_ids`); the
  take-over as a page (Task 6) checks the chain at Google as well, never through
  `folder_ids`, and so must the agents (Task 17). The cursor carries the number of the
  request, Google's page token, the folders reported as gone and a checksum of the
  requests; if the requests are different meanwhile: 409 `drive.search_changed`.
- All three lists and "read again" count under `long:drive:<principal>` (429
  `drive.limited`); a cursor that does not fit list, person, link, path, account or
  text, or that was altered, is 422 `validation_failed` before anything is counted or
  asked. If Google refuses a connection, it stands at *connect again* (as when
  opening, locked by `id`).
- Take-over as a page (Task 6): `POST /api/drive/links/{id}/page` with `space_id`,
  optionally `parent_id` and `file_id` (a file below the linked folder; else the
  linked file), answer 201 `page` (a `PageOut`, a draft, a version with source
  `import`, without the page's events), `link` (the new page's link to the source,
  through the connection that opened the file) and `truncated` (the page holds less
  than the file: more than 500 rows of a table, more than 200,000 characters).
  Order: counted under `long:drive:<principal>` (429 `drive.limited`), the link as
  every route reads it (404 `drive.link_not_found`), `page.create` in the space (403
  or the space's 404), a `file_id` on a link to a file 422 `drive.not_a_folder`, a
  folder or a type not convertible at attaching 422 `drive.conversion_unavailable`
  (all before Google is asked); then opened like the details, into another space than
  the link's only through your own connections; a named file by `files.get` and its
  `parents` up to 5 steps up (else 404 `drive.file_not_found`; also a linked file: its
  folders count for the lock); then Google's export (Docs `text/markdown`, Sheets
  `text/csv`, Slides `text/plain`) or the file (`alt=media`), at most
  `HERD_DRIVE_READ_MAX_BYTES` (413 `drive.file_too_large`; Google's 403
  `exportSizeLimitExceeded` likewise, R6-3, to be confirmed at J1).
  Converted in a thread (`takeover.CONVERTERS`, the same registry as for attachments:
  `conversion/registry.py`, M5 rest decision 1; `takeover.py` registers Google's three
  types with `register`, in the process only, never in the bounded child process;
  Sheets as a table with commas (`tables.from_sheet`), a `text/csv` file with the
  separator of its first line (`tables.from_csv`); `takeover.text_of` is also used by
  Task 17); text and cells escaped, HTML only
  through `core/html_text.to_markdown`, never raw HTML. Locked (`page.no_ai`, the new
  link `no_ai`) by `drive/locks.py` (R6-1; Task 17 uses the same rule): a link of the
  file or of a folder of the chain above it (the up to 5 steps, the linked folder
  included) is locked anywhere in the organisation (itself or through its page), or
  the last walk of a locked folder link (`folder_ids`) holds a folder of the chain; or
  the space of the link gone through has the policy `none` (`locks.locked_as_copy`,
  review M5 MB5-4, as committed at that moment; only that link's space, and only for what
  is made here: agents read a link by their own rule, and that counts the new, locked link
  for the file everywhere, audit AU1-3: kept, the lock follows the content). A lock further up than both reach is not seen by the take-over; nor is anything the
  opening connection does not see (a chain through your own connection, review M11
  Task 7). Plain text: characters that act only at the start of a line (`-`, `+`, `=`,
  `1.`) are escaped too (R6-2). Audit `drive.taken_over` (on the link: `page_id`,
  `space_id`, `link_id`, `no_ai`; never a name or text). The file's name becomes the
  page's title; the page's own `page.created` names its path, as for every page.
- Copy as an attachment (M5 rest, Task 9): `POST /api/drive/links/{id}/attachment` with
  `page_id` and optionally `file_id` (a file below the linked folder), answer 201
  `AttachmentOut`. Counts against the write limit, the uploads' too, and under
  `long:drive:<principal>` (429 `drive.limited`). Order, all before Google is asked: the
  link as every route reads it (404 `drive.link_not_found`), `page.edit` on the page
  (its own 404 or 403), a `file_id` on a link to a file 422 `drive.not_a_folder`, a type
  without bytes of its own 422 `drive.copy_unavailable` (judged again on Google's
  answer). Then opened like the take-over, to a page of another space only through your
  own connections; the file's chain read at Google now (404 `drive.file_not_found`),
  never through `folder_ids`; a size Google states beyond `HERD_ATTACHMENT_MAX_BYTES` is
  413 `attachment.too_large` before the download, otherwise it is counted while reading.
  Stored through `AttachmentService.upload`: type by the content (415
  `attachment.type_not_allowed`, `attachment.type_mismatch`), virus scan (422
  `attachment.rejected_by_scan`), conversion, event and audit as for every upload. The
  link, page and connection are looked at once more before the file is stored (a refusal
  stores nothing) and judged after it, in the transaction that adds the attachment;
  `attachment.no_ai` where `locks.locked_as_copy` says so there. That
  transaction holds the connection, the links that count for the file and their pages
  `FOR SHARE`: a lock being set is waited for, one set later waits for the copy. No
  transaction is open while Google, the scanner or the store answers. The file's
  tombstone is committed before it is stored, so the file of a copy refused afterwards
  goes after 48 hours like a deleted attachment's. Audit `drive.copied` (on the link:
  `attachment_id`, `page_id`, `space_id`, `no_ai`; never a name or content; the file name
  is in `attachment.uploaded`, as for every upload).
- Agents (Task 17, `drive/agent_access.py`, `drive/agent_reading.py`; the tools in
  `agents/toolbox/drive_*.py`): A run knows a link by `sight.readable_links_sql` (its
  actor) and `sight.for_agents_sql` (policy for its data location, no lock) together,
  else `No Drive links found (or not readable).`, the same words as for an unknown ID.
  Through a space's connection only with `via_space`, an active connection and
  `drive.read` of the run; else the asking person's own only in her direct message
  alone with the agent or her own automation (`agents/own_things.py`), with the
  personal mark. A file below a folder only if the folder lies in its chain at Google
  (`locks.chain_of`), and not if the chain is locked anywhere (`locks.locked_chain`); a
  search hit likewise not if its chain at Google up to the linked folder is locked
  (`search_check.chain_to`, at most 40 `files.get` per connection and search; a hit
  whose chain this does not settle is dropped and the answer says that not everything
  was searched; review M11 R17-3: never by the stored walks alone). What a run reads
  through a link notes the link's target as reading the target itself would: a page
  like `read_page` (a draft as a draft, which then stays with its editors), a ticket
  like `read_ticket` (R17-1). Text by `takeover.text_of` up to
  `HERD_DRIVE_READ_MAX_BYTES`, to the model at most 200,000 characters in parts that
  fit the loop's cut with their header line (the name cut to 200 characters); lists
  end one page before that cut (R17-2). Google is asked between two transactions
  (`agents/outside_step.py`); at most `HERD_DRIVE_MAX_READS_PER_RUN` tool calls per
  run that asked Google (not requests to Google). Not over `/mcp`.
