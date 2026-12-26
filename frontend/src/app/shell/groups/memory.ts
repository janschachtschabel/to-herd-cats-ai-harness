import type { SectionId } from '../nav'

/** The groups that fold (the search, the activity and the administration do not). */
export type GroupId = Extract<SectionId, 'work' | 'spaces' | 'channels' | 'direct' | 'agents'>

/** What this browser remembers of one person's sidebar: ids only, never a name. */
export interface Memory {
  /** The groups she opened or closed herself: these stay as she left them. */
  choices: Partial<Record<GroupId, boolean>>
  /** The groups by last use, the latest first. */
  groups: GroupId[]
  /** The entries of each group by last use, the latest first. */
  items: Partial<Record<GroupId, string[]>>
}

/** How many groups are open at the start, unless she chose otherwise. */
export const OPEN_AT_START = 3
/** How many entries a group shows before "Show more". */
export const SHORT = 7
/** How many used entries a group remembers. */
const REMEMBERED = 12

const IDS: readonly GroupId[] = ['work', 'spaces', 'channels', 'direct', 'agents']
/** Open for someone who has used nothing yet; also what fills up a short history. */
const FIRST: readonly GroupId[] = ['work', 'spaces', 'channels']

const strings = (value: unknown): string[] =>
  Array.isArray(value) ? value.filter((v) => typeof v === 'string') : []

/** What was stored, or nothing where it does not read. */
export function parse(stored: string | null): Memory {
  let raw: Record<string, unknown> = {}
  try {
    const value: unknown = JSON.parse(stored ?? '{}')
    if (value && typeof value === 'object') raw = value as Record<string, unknown>
  } catch {
    // Not ours: as if nothing was stored.
  }
  const choices = (raw.choices ?? {}) as Record<string, unknown>
  const items = (raw.items ?? {}) as Record<string, unknown>
  const memory: Memory = { choices: {}, groups: [], items: {} }
  memory.groups = strings(raw.groups).filter((id): id is GroupId => IDS.includes(id as GroupId))
  for (const id of IDS) {
    if (typeof choices[id] === 'boolean') memory.choices[id] = choices[id]
    const used = strings(items[id])
    if (used.length > 0) memory.items[id] = used
  }
  return memory
}

/** The groups open when the app opens: the ones used last. */
export function openAtStart(memory: Memory): GroupId[] {
  return [...new Set([...memory.groups, ...FIRST])].slice(0, OPEN_AT_START)
}

function latestFirst<T>(id: T, before: readonly T[] = []): T[] {
  return [id, ...before.filter((other) => other !== id)]
}

/** After an entry of a group was opened. */
export function used(memory: Memory, group: GroupId, item: string): Memory {
  return {
    ...memory,
    groups: latestFirst(group, memory.groups),
    items: {
      ...memory.items,
      [group]: latestFirst(item, memory.items[group]).slice(0, REMEMBERED),
    },
  }
}

export interface Weighed {
  key: string
  /** The page shown now is this entry's. */
  current: boolean
  /** Something waits here for her: unread messages, a release. */
  waiting: boolean
  /** Shows before the others while the group is short, wherever it stands. */
  early?: boolean
}

/** The keys a long group shows while short: the open entry, those with something
 *  waiting, those used last, the early ones, then the first ones, up to `SHORT` in all (more only
 *  where more wait: what waits is never cut). */
export function shortKeys(items: readonly Weighed[], recent: readonly string[] = []): Set<string> {
  const known = new Set(items.map((item) => item.key))
  const wanted = [
    ...items.filter((item) => item.current).map((item) => item.key),
    ...items.filter((item) => item.waiting).map((item) => item.key),
    ...recent.filter((key) => known.has(key)),
    ...items.filter((item) => item.early).map((item) => item.key),
    ...items.map((item) => item.key),
  ]
  return new Set([...new Set(wanted)].slice(0, Math.max(SHORT, closedKeys(items).size)))
}

/** The keys a closed group still shows: where she is, and what waits for her. */
export function closedKeys(items: readonly Weighed[]): Set<string> {
  return new Set(items.filter((item) => item.current || item.waiting).map((item) => item.key))
}
