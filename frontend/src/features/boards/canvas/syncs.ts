import { api, unwrap } from '@/lib/api'
import { forgetWithPerson } from '@/lib/signedIn'
import type { BoardApi } from './api'
import { BoardSync } from './sync'

/** The boards open in this tab, and those left while something of hers was not stored. */
const syncs = new Map<string, BoardSync>()
forgetWithPerson(() => syncs.clear())

const LOOK = 100

const requests = (board_id: string): BoardApi => ({
  items: async (since, live) =>
    unwrap(
      await api.GET('/api/boards/{board_id}/items', {
        params: { path: { board_id }, query: { since, live, limit: LOOK } },
      }),
    ),
  change: async (body) =>
    unwrap(
      await api.POST('/api/boards/{board_id}/changes', { params: { path: { board_id } }, body }),
    ),
})

export function syncFor(boardId: string): BoardSync {
  const known = syncs.get(boardId)
  if (known) return known
  const sync = new BoardSync(requests(boardId))
  syncs.set(boardId, sync)
  return sync
}

/** While a board is open: what it is left with goes on by itself and is found again on
 *  coming back; a board with nothing left is let go. */
export function enter(boardId: string, sync: BoardSync): () => void {
  syncs.set(boardId, sync)
  return () => {
    sync.flush()
    const release = () => {
      // Somebody looks again: they leave it in their turn.
      if (sync.watchers > 1) stop()
      else if (!sync.snapshot().unsaved) {
        stop()
        if (syncs.get(boardId) === sync) syncs.delete(boardId)
      }
    }
    const stop = sync.subscribe(release)
    // The page itself stops looking only after this.
    queueMicrotask(release)
  }
}

// The browser asks before the tab closes over something not stored, on whatever page.
window.addEventListener('beforeunload', (event) => {
  const waiting = [...syncs.values()].filter((sync) => sync.snapshot().unsaved)
  for (const sync of waiting) sync.flush()
  if (waiting.length > 0) event.preventDefault()
})
