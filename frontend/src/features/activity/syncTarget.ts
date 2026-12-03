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
