import type { Area } from './queries'

/** Whether the chat can read files (they belong to the area of the wiki). `areas` is what
 *  the server says the chat can use for the person now. */
export function readsFiles(areas: readonly Area[]): boolean {
  return areas.includes('wiki')
}

/** Openers for an empty chat, each offered only where its area is usable. */
export const EXAMPLES: readonly { id: string; area: Area | null }[] = [
  { id: 'knowledge', area: 'wiki' },
  { id: 'tickets', area: 'tickets' },
  { id: 'calendar', area: 'calendar' },
  { id: 'mail', area: 'mail' },
  { id: 'agents', area: 'agents' },
  { id: 'file', area: 'wiki' },
  { id: 'text', area: null },
]
