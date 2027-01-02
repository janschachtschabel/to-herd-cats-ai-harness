import {
  ENDS,
  fitting,
  MAX_CONNECTIONS,
  MAX_ELEMENTS,
  type Item,
  type NewItem,
  type Patch,
  type Stored,
} from './items'

/** What this person did to one item and the server has not confirmed. `from` is the text
 *  she had before her when she wrote hers: another one stored meanwhile is a conflict,
 *  while place, size and colour simply go onto whatever version there is. */
export type Edit =
  | { op: 'create'; item: NewItem }
  | { op: 'change'; patch: Patch; from?: string }
  | { op: 'delete'; seen: string; before?: Change }
  | { op: 'restore'; then?: Change }
export type Change = Extract<Edit, { op: 'change' }>
export type Edits = ReadonlyMap<string, Edit>

/** Words of hers that cannot be stored by themselves: somebody wrote others (`theirs`), or
 *  what they belong to is gone (`theirs` null). She decides. */
export interface Conflict {
  id: string
  kind: Item['kind']
  mine: string
  theirs: string | null
  /** Where a new note with her words would lie. */
  at: { x: number; y: number }
}

export type Base = ReadonlyMap<string, Stored>

/** Takes in what the server told, whatever order it came in: an item's newer revision
 *  stays. Deleted ones are kept, as an older answer may still name them. */
export function merge(base: Base, items: Stored[]): Base {
  const newer = items.filter((i) => (base.get(i.id)?.revision ?? -1) < i.revision)
  if (newer.length === 0) return base
  const next = new Map(base)
  for (const item of newer) next.set(item.id, item)
  return next
}

/** Two edits of one item as one, the older first. Only for an older one that surely was
 *  not stored. Null: nothing is left to do. */
export function stack(older: Edit | undefined, newer: Edit): Edit | null {
  if (!older) return newer
  if (newer.op === 'change') {
    if (older.op === 'create') return { op: 'create', item: { ...older.item, ...own(newer.patch) } }
    if (older.op === 'change') return both(older, newer)
    if (older.op === 'restore')
      return { op: 'restore', then: older.then ? both(older.then, newer) : newer }
    return older
  }
  if (newer.op === 'delete') {
    if (older.op === 'create' || older.op === 'restore') return null
    return older.op === 'change' ? { ...newer, before: older } : older
  }
  if (newer.op === 'restore' && older.op === 'delete') return newer.then ?? older.before ?? null
  return newer
}

function both(older: Change, newer: Change): Change {
  const from = older.patch.text === undefined ? newer.from : older.from
  return { op: 'change', patch: { ...older.patch, ...newer.patch }, from }
}

const own = ({ suggested: _, ...patch }: Patch) => patch

export function put(edits: Edits, id: string, edit: Edit): Edits {
  const next = new Map(edits)
  const stacked = stack(edits.get(id), edit)
  if (stacked) next.set(id, stacked)
  else next.delete(id)
  return next
}

/** `older` below `newer`: a refused batch goes back under what was done since. */
export function under(older: Edits, newer: Edits): Edits {
  let next: Edits = older
  for (const [id, edit] of newer) next = put(next, id, edit)
  return next
}

/** What she sees: the stored items with her edits on top; a connection only while both
 *  its ends are there. An unchanged item stays the same object. */
export function view(base: Base, ...layers: Edits[]): Map<string, Item> {
  const shown = new Map<string, Item>()
  for (const item of base.values()) if (!item.deleted) shown.set(item.id, item)
  for (const edits of layers)
    for (const [id, edit] of edits) {
      const item = shown.get(id)
      if (edit.op === 'create') {
        if (!base.has(id)) shown.set(id, unsaved(edit.item))
      } else if (edit.op === 'delete') shown.delete(id)
      else if (item) {
        const patch = edit.op === 'change' ? edit.patch : edit.then?.patch
        if (patch) shown.set(id, { ...item, ...patch })
      }
    }
  for (const item of shown.values())
    if (item.kind === 'connection' && !(shown.has(item.source_id!) && shown.has(item.target_id!)))
      shown.delete(item.id)
  return shown
}

function unsaved(item: NewItem): Item {
  return {
    text: '',
    color: 'yellow',
    x: 0,
    y: 0,
    w: 200,
    h: 200,
    z: 0,
    slide: 0,
    source_id: null,
    target_id: null,
    votes: [],
    ...item,
    author: null,
    deleted: false,
    suggested: false,
    revision: 0,
    version: 0,
    updated_at: '',
  }
}

/** Her edits against what is stored now (a batch whose answer was lost by itself, before
 *  what was done since goes on top): what others did already is left out, and words
 *  that would go over somebody else's become conflicts. */
export function settle(
  base: Base,
  edits: Edits,
): {
  edits: Edits
  conflicts: Conflict[]
  /** Not deleted, as somebody wrote on them meanwhile. */
  kept: number
} {
  const next = new Map<string, Edit>()
  const conflicts: Conflict[] = []
  let kept = 0
  for (const [id, edit] of edits) {
    const item = base.get(id)
    if (edit.op === 'create') {
      // There already: it went through, only its answer was lost.
      if (!item) next.set(id, edit)
    } else if (!item) continue
    else if (edit.op === 'change') {
      const change = settled(base, item, edit)
      if (change.edit) next.set(id, change.edit)
      if (change.conflict) conflicts.push(change.conflict)
    } else if (edit.op === 'delete') {
      // Not over words she has not seen: they stay, and so does the item.
      if (item.deleted) continue
      if (item.text === edit.seen) next.set(id, edit)
      else kept += 1
    } else if (item.deleted) next.set(id, edit)
    else if (edit.then) next.set(id, edit.then)
  }
  return { edits: next, conflicts, kept }
}

function settled(
  base: Base,
  item: Stored,
  { patch, from }: Change,
): { edit?: Change; conflict?: Conflict } {
  const { text } = patch
  if (item.deleted) {
    if (!text || text === from) return {}
    return { conflict: conflictOf(item, text, null, base) }
  }
  const left: Patch = {}
  for (const [name, value] of Object.entries(patch))
    if (name in FIELDS && item[name as keyof Stored] !== value)
      Object.assign(left, { [name]: value })
  // Led to something that is gone meanwhile it stays where it was.
  for (const end of ENDS) if (base.get(left[end] ?? '')?.deleted) delete left[end]
  let conflict: Conflict | undefined
  if (left.text !== undefined && item.text !== from) {
    conflict = conflictOf(item, left.text, item.text, base)
    delete left.text
  }
  const some = Object.keys(left).length > 0
  return { edit: some ? { op: 'change', patch: left, from } : undefined, conflict }
}

const FIELDS: Record<keyof Patch, true> = {
  text: true,
  color: true,
  x: true,
  y: true,
  w: true,
  h: true,
  z: true,
  slide: true,
  source_id: true,
  target_id: true,
  suggested: true,
}

export function conflictOf(
  item: Item | Stored,
  mine: string,
  theirs: string | null,
  base: Base,
): Conflict {
  return { id: item.id, kind: item.kind, mine, theirs, at: placeOf(item, base) }
}

/** Where an item lies; a connection has no place of its own, but between its ends. */
function placeOf(item: Item | Stored, base: Base) {
  const [a, b] = [base.get(item.source_id ?? ''), base.get(item.target_id ?? '')]
  if (!a || !b) return { x: item.x, y: item.y }
  return { x: Math.round((a.x + b.x) / 2), y: Math.round((a.y + b.y) / 2) }
}

/** The words in what is not stored, the newest of each item. */
export function words(conflicts: Conflict[], ...layers: Edits[]): string[] {
  const found = new Map<string, string>()
  for (const edits of layers)
    for (const [id, edit] of edits) {
      const text =
        edit.op === 'create'
          ? edit.item.text
          : edit.op === 'change'
            ? edit.patch.text
            : edit.op === 'restore'
              ? edit.then?.patch.text
              : undefined
      if (text) found.set(id, text)
    }
  return [...conflicts.map((c) => c.mine), ...found.values()].filter(Boolean)
}

/** Whether so many more fit on the board. */
export function hasRoom(items: Iterable<Item>, more: { elements: number; connections: number }) {
  let [elements, connections] = [more.elements, more.connections]
  for (const item of items) {
    if (item.kind === 'connection') connections += 1
    else elements += 1
  }
  return elements <= MAX_ELEMENTS && connections <= MAX_CONNECTIONS
}

export const textChange = (item: Item, text: string, from: string): Change => ({
  op: 'change',
  patch: { text: fitting(item.kind, text) },
  from,
})
