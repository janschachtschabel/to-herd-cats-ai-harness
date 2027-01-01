import type { ActivityEntry } from '@/lib/api'

/** Where „Öffnen“ leads for a linked calendar account's entry (task 17): the
 *  conflicts when only changes that lost wait there, else the connected calendars
 *  (to connect again, see why it fails, or a calendar too large or gone). */
export function syncTarget(
  entry: ActivityEntry,
): '/calendar/accounts' | '/calendar/conflicts' | null {
  const account = entry.calendar_account
  if (entry.reason !== 'calendar_sync' || !account) return null
  const fine = account.state === 'active' && account.too_large === 0 && account.gone === 0
  return fine && account.conflicts > 0 ? '/calendar/conflicts' : '/calendar/accounts'
}

/** Where „Öffnen“ leads for a Drive connection to connect again (M11 task 7): her
 *  own connections in the profile, a space's on the space's page. */
export function driveTarget(
  entry: ActivityEntry,
): { to: '/profile' } | { to: '/spaces/$spaceId/settings'; params: { spaceId: string } } | null {
  const account = entry.drive_account
  if (entry.reason !== 'drive_reconnect' || !account) return null
  if (!account.space_id) return { to: '/profile' }
  return { to: '/spaces/$spaceId/settings', params: { spaceId: account.space_id } }
}

/** Where „Öffnen“ leads for a mailbox that rests (M11 task 16): her own mailboxes in the
 *  profile, a space's on the space's page (where its moderators connect it again). */
export function mailTarget(
  entry: ActivityEntry,
): { to: '/profile' } | { to: '/spaces/$spaceId/settings'; params: { spaceId: string } } | null {
  const mailbox = entry.mailbox
  if (entry.reason !== 'mail_paused' || !mailbox) return null
  if (!mailbox.space_id) return { to: '/profile' }
  return { to: '/spaces/$spaceId/settings', params: { spaceId: mailbox.space_id } }
}

/** Where „Öffnen“ leads for a page one watches: the page itself, wherever it is now. */
export function pageTarget(
  entry: ActivityEntry,
): { to: '/go/page/$pageId'; params: { pageId: string }; search: { file: true } } | null {
  if (!entry.page) return null
  return { to: '/go/page/$pageId', params: { pageId: entry.page.id }, search: { file: true } }
}
