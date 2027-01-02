import type { Schemas } from '@/lib/api'
import { ENDS } from './items'
import type { Base, Change, Edit, Edits } from './store'

/** As `item_schemas.MAX_CHANGES`. */
const MOST = 200

/** The next request: as many edits as one takes, a connection never before its ends. One
 *  whose end is gone, or never came to be, is left out for good; one led to such a thing
 *  stays where it was. */
export function nextBatch(
  base: Base,
  pending: Edits,
): { changes: Schemas['BoardChanges']; sent: Edits; left: Edits; dropped: number } {
  const sent = new Map<string, Edit>()
  const left = new Map<string, Edit>()
  const lines: [string, Extract<Edit, { op: 'create' }>][] = []
  // What a connection still hangs on until it can be led away: taken now, it went along.
  const needed = new Set<string>()
  for (const [id, wanted] of pending) {
    const edit = wanted.op === 'change' ? led(base, pending, wanted) : wanted
    if (!edit) continue
    if (
      edit.op === 'change' &&
      ENDS.some((end) => edit.patch[end] && !lives(base, edit.patch[end]))
    ) {
      left.set(id, edit)
      for (const end of ENDS) needed.add(base.get(id)?.[end] ?? '')
    } else if (edit.op === 'create' && edit.item.kind === 'connection') lines.push([id, edit])
    else if (sent.size < MOST) sent.set(id, edit)
    else left.set(id, edit)
  }
  for (const id of needed)
    if (sent.get(id)?.op === 'delete') {
      left.set(id, sent.get(id)!)
      sent.delete(id)
    }
  let dropped = 0
  for (const [id, edit] of lines) {
    const ends = [edit.item.source_id!, edit.item.target_id!]
    const there = (end: string, edits: Edits) => comes(edits.get(end)) || lives(base, end)
    if (!ends.every((end) => there(end, sent) || there(end, left))) {
      dropped += 1
      continue
    }
    if (sent.size < MOST && ends.every((end) => there(end, sent))) sent.set(id, edit)
    else left.set(id, edit)
  }
  const changes: Required<Schemas['BoardChanges']> = {
    create: [],
    update: [],
    delete: [],
    restore: [],
  }
  for (const [id, edit] of sent) {
    const version = base.get(id)?.version ?? 0
    if (edit.op === 'create') changes.create.push(edit.item)
    else if (edit.op === 'change') changes.update.push({ id, version, ...edit.patch })
    else if (edit.op === 'delete') changes.delete.push({ id, version })
    else {
      changes.restore.push(id)
      // What was written on it before goes out once it is back.
      if (edit.then) left.set(id, edit.then)
    }
  }
  return { changes, sent, left, dropped }
}

/** A change without the ends that neither are there nor will be; null: nothing is left. */
function led(base: Base, pending: Edits, change: Change): Change | null {
  const astray = ENDS.filter((end) => {
    const to = change.patch[end]
    return to && !lives(base, to) && !comes(pending.get(to))
  })
  if (astray.length === 0) return change
  const patch = { ...change.patch }
  for (const end of astray) delete patch[end]
  return Object.keys(patch).length > 0 ? { ...change, patch } : null
}

const comes = (edit?: Edit) => edit?.op === 'create' || edit?.op === 'restore'
const lives = (base: Base, id: string) => base.get(id)?.deleted === false
