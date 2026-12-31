import type { Item } from './items'
import type { Edit, Edits } from './store'

type Line = [string, Edit]

/** What taking `ids` away means, and what brings them back: the server takes and brings
 *  their connections itself, but those that never reached it are made anew. `stored`: as
 *  they are without the edits that wait. */
export function removal(
  ids: string[],
  items: ReadonlyMap<string, Item>,
  stored: ReadonlyMap<string, Item>,
  pending: Edits,
): { edits: Line[]; back: Line[] } {
  const gone = new Set(ids)
  for (const item of items.values())
    if (item.kind === 'connection' && (gone.has(item.source_id!) || gone.has(item.target_id!)))
      gone.add(item.id)
  const [edits, back]: [Line[], Line[]] = [[], []]
  for (const id of gone) {
    const waiting = pending.get(id)
    const named = ids.includes(id)
    if (waiting?.op === 'create') back.push([id, waiting])
    else if (named)
      back.push([id, { op: 'restore', then: waiting?.op === 'change' ? waiting : undefined }])
    if (named || waiting?.op === 'create')
      edits.push([id, { op: 'delete', seen: stored.get(id)?.text ?? '' }])
  }
  return { edits, back }
}
