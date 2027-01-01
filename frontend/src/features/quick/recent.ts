import { useEffect } from 'react'
import { useMe } from '@/features/auth/queries'

/** A page or a ticket, by its id. */
export interface Opened {
  kind: 'page' | 'ticket'
  id: string
}

export const MAX_RECENT = 12

const ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/
const storeOf = (personId: string) => `herd.recent:${personId}`

/** What the page in view shows: nobody needs a way to where she is. */
let shown: string | null = null

function isOpened(value: unknown): value is Opened {
  const { kind, id } = (value ?? {}) as Partial<Opened>
  return (kind === 'page' || kind === 'ticket') && typeof id === 'string' && ID.test(id)
}

/** What a person opened last in this browser, the latest first: ids only. */
export function recentOf(personId: string): Opened[] {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(storeOf(personId)) ?? '[]')
    return Array.isArray(stored) ? stored.filter(isOpened).slice(0, MAX_RECENT) : []
  } catch {
    return []
  }
}

/** The same without the page or ticket in view. */
export const recentElsewhere = (personId: string) =>
  recentOf(personId).filter((one) => one.id !== shown)

export function noteOpened(personId: string, { kind, id }: Opened): void {
  const before = recentOf(personId).filter((one) => one.id !== id)
  try {
    localStorage.setItem(
      storeOf(personId),
      JSON.stringify([{ kind, id }, ...before].slice(0, MAX_RECENT)),
    )
  } catch {
    // Storage full or switched off: nothing is remembered.
  }
}

/** Notes the page or ticket a view shows, once it has it. */
export function useNoteOpened(kind: Opened['kind'], id: string | undefined): void {
  const personId = useMe()?.user.id
  useEffect(() => {
    if (!personId || !id) return
    noteOpened(personId, { kind, id })
    shown = id
    return () => {
      if (shown === id) shown = null
    }
  }, [personId, kind, id])
}
