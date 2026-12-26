import { forgetWithPerson } from './signedIn'

export interface Notice {
  id: string
  text: string
  /** `error`: only for an action of a notice that was refused; it stays until closed. */
  tone: 'done' | 'error'
  action?: NoticeAction
}
export interface NoticeAction {
  label: string
  run: () => void
}

/** More at once is noise: the oldest gives way. */
const MOST = 3
let notices: readonly Notice[] = []
let counter = 0
const listeners = new Set<() => void>()

function set(next: readonly Notice[]) {
  notices = next
  for (const listener of listeners) listener()
}

/** Says in a few words that something was done which the page itself does not show, with
 *  a way back where there is one. Never for a failure of what was just pressed: that
 *  stands where it was pressed. The same `id` replaces the notice before. */
export function notify({
  id,
  text,
  tone = 'done',
  action,
}: {
  text: string
  id?: string
  tone?: Notice['tone']
  action?: NoticeAction
}): void {
  counter += 1
  const kept = id ? notices.filter((n) => !n.id.startsWith(`${id}#`)) : notices
  // The number makes a replaced notice a new one: said again, with its time anew.
  const next: Notice = { id: `${id ?? 'notice'}#${counter}`, text, tone, action }
  set([...kept, next].slice(-MOST))
}

export function dismiss(id: string): void {
  if (notices.some((n) => n.id === id)) set(notices.filter((n) => n.id !== id))
}

export function clearNotices(): void {
  if (notices.length > 0) set([])
}

export const currentNotices = () => notices

export function onNotices(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

forgetWithPerson(clearNotices)
