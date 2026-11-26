import type { Draft } from '../attendees/draft'
import type { Person } from './PersonRow'

/** Whose availability the dialog shows: `lead` first (the organiser), then each
 *  person or agent invited once who has not declined (she does not come); addresses
 *  outside the system apart (they have no calendar here to ask). */
export function peopleOf(
  drafts: readonly (Pick<Draft, 'type' | 'id' | 'email' | 'name'> &
    Partial<Pick<Draft, 'response'>>)[],
  lead: Person | null,
): { people: Person[]; addresses: string[] } {
  const people: Person[] = lead ? [lead] : []
  const addresses: string[] = []
  for (const draft of drafts) {
    if (draft.response === 'declined') continue
    if (draft.type === 'email') {
      addresses.push(draft.name ? `${draft.name} <${draft.email}>` : (draft.email ?? ''))
    } else if (draft.id && !people.some((p) => p.id === draft.id)) {
      people.push({ id: draft.id, name: draft.name, kind: draft.type })
    }
  }
  return { people, addresses }
}
