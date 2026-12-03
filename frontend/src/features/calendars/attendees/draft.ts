import type { DirectoryEntry, Schemas } from '@/lib/api'
import type { Attendee } from './queries'

export type AttendeeRole = Schemas['AttendeeRole']
export type AttendeeIn = Schemas['AttendeeIn']

/** How an address is reached: `pending` (module review M10b, C-2) while Google will
 *  deliver it but the round has not sent the event yet; named beside the generated
 *  type until it carries the value. */
export type Delivery = Attendee['delivery'] | 'pending'

/** An attendee as the list being edited holds it: a person or agent of the system by
 *  id, or an address; `response` and `delivery` only for rows already stored. */
export interface Draft {
  type: 'user' | 'agent' | 'email'
  id: string | null
  email: string | null
  name: string
  role: AttendeeRole
  response?: Attendee['response']
  delivery?: Delivery
}

/** One key per principal and per lower-cased address (the server's uniqueness). */
export const draftKey = (draft: Pick<Draft, 'type' | 'id' | 'email'>) =>
  draft.type === 'email'
    ? `email:${(draft.email ?? '').toLowerCase()}`
    : `${draft.type}:${draft.id}`

export function draftOf(attendee: Attendee): Draft {
  return {
    type: attendee.type,
    id: attendee.principal_id,
    email: attendee.email,
    name: attendee.name,
    role: attendee.role,
    response: attendee.response,
    delivery: attendee.delivery,
  }
}

export function draftOfEntry(entry: DirectoryEntry): Draft {
  return {
    type: entry.type === 'agent' ? 'agent' : 'user',
    id: entry.id,
    email: null,
    name: entry.name,
    role: 'required',
  }
}

/** What `PUT /api/events/{id}/attendees` takes for a draft. */
export function attendeeIn(draft: Draft): AttendeeIn {
  if (draft.type === 'email')
    return { type: 'email', email: draft.email ?? '', name: draft.name, role: draft.role }
  return { type: draft.type, id: draft.id ?? '', role: draft.role }
}
