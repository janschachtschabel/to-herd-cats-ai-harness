import type { Space } from '@/lib/api'

const storeOf = (personId: string) => `herd.tickets.space:${personId}`

/** Remembers in this browser where a person last made a ticket: the space's id only. */
export function rememberSpace(personId: string, spaceId: string): void {
  try {
    localStorage.setItem(storeOf(personId), spaceId)
  } catch {
    // Storage full or switched off: the next ticket starts in the first shared space.
  }
}

/** The space a new ticket starts in: the one asked for (a filter), the one last used, the
 *  first one shared with others, else the first. */
export function startingSpace(
  spaces: Space[],
  personId: string | undefined,
  asked?: string,
): Space | undefined {
  let last: string | null = null
  try {
    last = localStorage.getItem(storeOf(personId ?? ''))
  } catch {
    // As if none was used yet.
  }
  return (
    spaces.find((space) => space.id === asked) ??
    spaces.find((space) => space.id === last) ??
    spaces.find((space) => space.kind !== 'personal') ??
    spaces[0]
  )
}
