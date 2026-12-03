import type { Schemas } from '@/lib/api'

/** Why an event of a linked calendar takes only „busy“, her answer and her reminders
 *  here (I12, R14-3): organised by someone else at the provider, or read there only in
 *  part. `EventOut.held` (module review M10b, C-1), filled only for full sight. */
export type Held = NonNullable<Schemas['EventOut']['held']>

export function heldOf(event: Pick<Schemas['EventOut'], 'held'>): Held | null {
  return event.held ?? null
}
