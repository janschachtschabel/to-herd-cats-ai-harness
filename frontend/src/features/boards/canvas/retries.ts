import { ApiError } from '@/lib/api'

const LONGEST_WAIT_MS = 30_000

/** How long to wait before the very same request goes out again, after so many in a row
 *  without an answer; null for one the server understood and refused. */
export function waitAfter(error: unknown, inRow: number): number | null {
  const status = error instanceof ApiError ? error.status : 0
  if (status !== 0 && status !== 429 && status < 500) return null
  const told = error instanceof ApiError ? (error.retryAfter ?? 0) * 1_000 : 0
  return Math.max(told, Math.min(LONGEST_WAIT_MS, 1_000 * 2 ** inRow))
}

/** Refusals that reading the board anew may settle. */
export function maySettle(error: unknown): boolean {
  const codes = ['board.item_conflict', 'board.item_exists', 'board.connection_invalid']
  return error instanceof ApiError && codes.includes(error.code)
}

/** Until the board says that something is different. */
export function nextChange(sync: { subscribe: (listener: () => void) => () => void }) {
  return new Promise<void>((done) => {
    const stop = sync.subscribe(() => (stop(), done()))
  })
}
