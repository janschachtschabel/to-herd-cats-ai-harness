import type { Item } from './items'
import { put, type Base, type Edit, type Edits } from './store'

type Line = [string, Edit]
/** The way back for one item: `made` is how to make it anew if it never was stored. */
export interface Way {
  id: string
  edit: Edit
  made?: Edit
}

/** What taking `ids` away means, and what brings them back: the server takes and brings
 *  their connections itself, but those that never reached it are made anew. `stored`: as
 *  they are without the edits that wait; `sent`: what is on its way just now. */
export function removal(
  ids: string[],
  items: ReadonlyMap<string, Item>,
  stored: ReadonlyMap<string, Item>,
  sent: Edits | null,
  pending: Edits,
): { edits: Line[]; back: Way[] } {
  const gone = new Set(ids.filter((id) => items.has(id)))
  const named = new Set(gone)
  for (const item of items.values())
    if (item.kind === 'connection' && (gone.has(item.source_id!) || gone.has(item.target_id!)))
      gone.add(item.id)
  const [edits, back]: [Line[], Way[]] = [[], []]
  for (const id of gone) {
    const waiting = pending.get(id)
    const made = sent?.get(id)?.op === 'create' ? sent.get(id) : undefined
    if (waiting?.op === 'create') back.push({ id, edit: waiting })
    else if (named.has(id) || made) {
      const then = waiting?.op === 'change' ? waiting : undefined
      const anew = made && (then ? put(new Map([[id, made]]), id, then).get(id) : made)
      back.push({ id, edit: { op: 'restore', then }, made: anew })
    } else continue
    edits.push([id, { op: 'delete', seen: stored.get(id)?.text ?? '' }])
  }
  return { edits, back }
}

/** The edit that brings one item back now: its request may have been refused meanwhile. */
export function bringBack({ id, edit, made }: Way, base: Base, sent: Edits | null): Line {
  return [id, made && !base.has(id) && !sent?.has(id) ? made : edit]
}
