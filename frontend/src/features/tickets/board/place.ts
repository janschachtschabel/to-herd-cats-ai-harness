import type { DirectoryEntry, Me } from '@/lib/api'
import type { TicketAbilities } from '../abilities'
import type { Place } from '../newTicketPlace'
import type { BoardFilters } from './queries'

/** Where a ticket made on a filtered board starts: with the person, the sprint and the epic
 *  the board shows, as far as one may choose them. */
export function placeOf(
  filters: BoardFilters,
  people: DirectoryEntry[],
  me: Me | null,
  abilities: TicketAbilities,
): Place {
  const { assignee, sprint, epic } = filters
  const mine = me && (assignee === 'me' || assignee === me.user.id)
  return {
    assignee: mine
      ? { type: 'user', id: me.user.id, name: me.user.name }
      : (abilities.assign && people.find((person) => person.id === assignee)) || null,
    sprintId: sprint === 'none' || sprint === 'all' ? null : (sprint ?? null),
    parentId: epic ?? null,
  }
}
