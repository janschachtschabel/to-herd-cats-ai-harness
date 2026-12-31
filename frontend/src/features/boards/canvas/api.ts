import type { Schemas } from '@/lib/api'
import type { Item } from './items'
import type { Conflict } from './store'

export type Changes = Schemas['BoardChanges']

/** The two requests of a board's contents. */
export interface BoardApi {
  items: (since: number, live: boolean) => Promise<Schemas['BoardItemsOut']>
  change: (changes: Changes) => Promise<Schemas['BoardItemsOut']>
}

export interface Snapshot {
  /** Read to its end once. */
  loaded: boolean
  items: ReadonlyMap<string, Item>
  conflicts: Conflict[]
  /** Something is not stored yet. */
  unsaved: boolean
  /** Why it is not: tried again by itself while the server cannot be reached
   *  (`waiting`), else only when she says so. */
  problem: { error: unknown; waiting: boolean } | null
}
