import type { BoardApi, Changes } from '@/features/boards/canvas/api'
import type { Stored } from '@/features/boards/canvas/items'
import { ApiError } from '@/lib/api'
import { makeItem } from './boards'

/** A board's contents as the server keeps them (`backend/app/modules/boards/items.py`), for
 *  tests of what the browser makes of its answers. */
export class BoardServer implements BoardApi {
  rows = new Map<string, Stored>()
  revision = 0
  requests: Changes[] = []
  /** Thrown instead of an answer; `after`: only once the change is stored. */
  fail: { error: unknown; after?: boolean }[] = []
  page = 100

  constructor(...items: Partial<Stored>[]) {
    for (const item of items) this.write({ ...makeItem(), ...item })
  }

  private write(item: Stored) {
    this.revision += 1
    this.rows.set(item.id, { ...item, revision: this.revision })
  }

  /** What somebody else does. */
  other(id: string, patch: Partial<Stored>) {
    const item = this.rows.get(id)!
    this.write({ ...item, ...patch, version: item.version + 1 })
  }

  items = async (since: number, live: boolean) => {
    const rows = [...this.rows.values()]
      .filter((i) => i.revision > since && !(live && i.deleted))
      .sort((a, b) => a.revision - b.revision)
    return {
      items: rows.slice(0, this.page).map((i) => (i.deleted ? { ...i, text: '' } : i)),
      revision: this.revision,
      more: rows.length > this.page,
    }
  }

  change = async (changes: Changes) => {
    this.requests.push(structuredClone(changes))
    const failure = this.fail.shift()
    if (failure && !failure.after) throw failure.error
    const before = this.revision
    this.apply(changes)
    if (failure) throw failure.error
    const items = [...this.rows.values()].filter((i) => i.revision > before)
    return { items, revision: this.revision, more: false }
  }

  private apply({ create = [], update = [], delete: remove = [], restore = [] }: Changes) {
    const stale = [...update, ...remove].filter(({ id, version }) => {
      const row = this.rows.get(id)
      return !row || (row.deleted ? !remove.some((r) => r.id === id) : row.version !== version)
    })
    if (stale.length > 0) throw refusal('board.item_conflict')
    if (create.some((i) => this.rows.has(i.id))) throw refusal('board.item_exists')
    const lives = (id?: string | null) =>
      create.some((i) => i.id === id) ||
      restore.includes(id ?? '') ||
      (this.rows.get(id ?? '')?.deleted === false && !remove.some((r) => r.id === id))
    if (create.some((i) => i.kind === 'connection' && !(lives(i.source_id) && lives(i.target_id))))
      throw refusal('board.connection_invalid', 422)
    for (const { id, version: _, ...patch } of update) this.other(id, patch as Partial<Stored>)
    const gone = new Set(remove.map((r) => r.id))
    for (const row of [...this.rows.values()])
      if (!row.deleted && [row.id, row.source_id, row.target_id].some((id) => gone.has(id!)))
        this.other(row.id, { deleted: true })
    const back = [...this.rows.values()].filter(
      (row) =>
        row.deleted && [row.id, row.source_id, row.target_id].some((id) => restore.includes(id!)),
    )
    const there = (id: string | null) => !this.rows.get(id!)?.deleted || restore.includes(id!)
    for (const row of back)
      // One whose other end is gone meanwhile stays away, without a word.
      if (row.kind !== 'connection' || (there(row.source_id) && there(row.target_id)))
        this.other(row.id, { deleted: false })
    for (const item of create) this.write({ ...makeItem(), ...item, version: 1 })
  }
}

export const refusal = (code: string, status = 409) => new ApiError(code, status)
