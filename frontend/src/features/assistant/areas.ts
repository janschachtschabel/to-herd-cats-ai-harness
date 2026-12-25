import type { Area, AreaState } from './queries'

/** What the chat may do now, in the order the server lists the areas. An area whose
 *  tools were set one by one counts as usable: what exactly holds is the server's. */
export function usableAreas(areas: readonly AreaState[]): Area[] {
  return areas.filter((area) => area.mode !== 'off').map((area) => area.area)
}

/** Whether the chat can read files (they belong to the area of the wiki). */
export function readsFiles(areas: readonly AreaState[]): boolean {
  return usableAreas(areas).includes('wiki')
}

/** Openers for an empty chat, each offered only where its area is usable. */
export const EXAMPLES: readonly { id: string; area: Area | null }[] = [
  { id: 'knowledge', area: 'wiki' },
  { id: 'tickets', area: 'tickets' },
  { id: 'calendar', area: 'calendar' },
  { id: 'mail', area: 'mail' },
  { id: 'agents', area: 'agents' },
  { id: 'text', area: null },
]
