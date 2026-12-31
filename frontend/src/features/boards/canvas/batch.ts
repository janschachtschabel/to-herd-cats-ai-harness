import type { Schemas } from '@/lib/api'
import type { Base, Edit, Edits } from './store'

/** As `item_schemas.MAX_CHANGES`. */
const MOST = 200

/** The next request: as many edits as one takes, a connection never before its ends. One
 *  whose end is gone, or never came to be, is left out for good. */
export function nextBatch(
  base: Base,
  pending: Edits,
): { changes: Schemas['BoardChanges']; sent: Edits; left: Edits; dropped: number } {
  const sent = new Map<string, Edit>()
  const left = new Map<string, Edit>()
  const lines: [string, Extract<Edit, { op: 'create' }>][] = []
  for (const [id, edit] of pending) {
    if (edit.op === 'create' && edit.item.kind === 'connection') lines.push([id, edit])
    else if (sent.size < MOST) sent.set(id, edit)
    else left.set(id, edit)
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

const comes = (edit?: Edit) => edit?.op === 'create' || edit?.op === 'restore'
const lives = (base: Base, id: string) => base.get(id)?.deleted === false
