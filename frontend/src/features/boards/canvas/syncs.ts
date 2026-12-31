import { api, unwrap } from '@/lib/api'
import { beforeLogout } from '@/lib/beforeLogout'
import { forgetWithPerson, isPersonChanged } from '@/lib/signedIn'
import type { BoardApi } from './api'
import { BoardSync } from './sync'

/** The boards open in this tab, and those left while something of hers was not stored. */
const syncs = new Map<string, BoardSync>()
forgetWithPerson(() => syncs.clear())

const waiting = () => [...syncs.values()].filter((sync) => sync.snapshot().unsaved)

// Signing out waits for the last second's work, as for the live editor.
beforeLogout(async () => {
  await Promise.allSettled(waiting().map((sync) => sync.settled()))
})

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
  if (known?.hers()) return known
  const sync = new BoardSync(requests(boardId))
  syncs.set(boardId, sync)
  return sync
}

/** What this tab holds of a board it has shown. */
export function leftOn(boardId: string): BoardSync | undefined {
  const sync = syncs.get(boardId)
  return sync?.hers() ? sync : undefined
}

/** Boards left behind, each with what ends the watch over it. */
const behind = new Map<string, () => void>()

/** She sees in the board's place what she wrote on it: once she leaves that page too, the
 *  tab does not ask about it for good. */
export function show(boardId: string, sync: BoardSync): () => void {
  behind.get(boardId)?.()
  return () =>
    queueMicrotask(() => {
      if (sync.watchers() === 0) syncs.delete(boardId)
    })
}

/** While a board is open: what it is left with goes on by itself and is found again on
 *  coming back; a board with nothing left is let go. `onStuck`: what is left was refused,
 *  and nobody looks at the board who could see it there. */
export function enter(boardId: string, sync: BoardSync, onStuck: () => void): () => void {
  behind.get(boardId)?.()
  syncs.set(boardId, sync)
  return () => {
    sync.flush()
    let told = false
    const look = () => {
      // Somebody looks again: they leave it in their turn.
      if (behind.get(boardId) !== stop) return
      if (!sync.snapshot().unsaved) {
        stop()
        if (syncs.get(boardId) === sync) syncs.delete(boardId)
      } else if (!told && stuck(sync)) {
        told = true
        onStuck()
      }
    }
    const unsubscribe = sync.subscribe(look)
    const stop = () => {
      unsubscribe()
      behind.delete(boardId)
    }
    behind.set(boardId, stop)
    // Whoever comes in its place begins to look only after this.
    queueMicrotask(look)
  }
}

function stuck(sync: BoardSync) {
  const { problem } = sync.snapshot()
  return problem !== null && !problem.waiting && !isPersonChanged(problem.error)
}

// The browser asks before the tab closes over something not stored, on whatever page.
window.addEventListener('beforeunload', (event) => {
  const left = waiting()
  for (const sync of left) sync.flush()
  if (left.length > 0) event.preventDefault()
})
// A phone closes an app put aside without asking anything.
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'hidden') for (const sync of waiting()) sync.flush()
})
