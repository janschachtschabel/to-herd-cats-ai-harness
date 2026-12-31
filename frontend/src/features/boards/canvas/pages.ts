import type { BoardApi } from './api'
import { merge, type Base } from './store'

/** What lies on the board now, in as many looks as it takes, and the revision the first of
 *  them saw: what changed while it was read is asked for from there. */
export async function readLive(api: BoardApi): Promise<{ base: Base; revision: number }> {
  let base: Base = new Map()
  let first: number | null = null
  for (let since = 0, more = true; more;) {
    const page = await api.items(since, true)
    first ??= page.revision
    base = merge(base, page.items)
    since = page.items.at(-1)?.revision ?? since
    more = page.more && page.items.length > 0
  }
  return { base, revision: first ?? 0 }
}
