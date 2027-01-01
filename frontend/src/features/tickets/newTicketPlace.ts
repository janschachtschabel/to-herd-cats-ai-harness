import type { DirectoryEntry, Schemas, Space } from '@/lib/api'
import { parentKinds, type TicketKind } from './display'
import { useParentCandidates } from './queries'
import { openSprints, useSprintChoices } from './sprints/queries'

/** Who has a new ticket, which sprint it is in and what it belongs to. */
export interface Place {
  assignee: DirectoryEntry | null
  sprintId: string | null
  parentId: string | null
}
export const NOWHERE: Place = { assignee: null, sprintId: null, parentId: null }

/** What of `place` holds in this space for this kind: a parent the kind cannot have and a
 *  sprint closed meanwhile are let go. Until the choices are read, what was set stays. */
export function usePlace(space: Space, kind: TicketKind, place: Place) {
  const kinds = parentKinds(kind)
  const sprints = useSprintChoices(space.id)
  const parents = useParentCandidates(space.id, kinds, true)
  const open = openSprints(sprints.data)
  const held = (id: string | null, known: { id: string }[] | undefined) =>
    !known || known.some((one) => one.id === id) ? id : null
  const sprintId = held(place.sprintId, sprints.data && open)
  const parentId = kinds.length === 0 ? null : held(place.parentId, parents.data)
  const body: Pick<Schemas['TicketCreate'], 'assignee' | 'sprint_id' | 'parent_id'> = {
    assignee:
      place.assignee && place.assignee.type !== 'group'
        ? { type: place.assignee.type, id: place.assignee.id }
        : null,
    sprint_id: sprintId,
    parent_id: parentId,
  }
  return { body, sprints: open, parents: kinds.length === 0 ? [] : (parents.data ?? []) }
}
