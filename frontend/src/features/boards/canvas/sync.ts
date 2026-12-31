import { ApiError } from '@/lib/api'
import { personChanged, whileSignedIn } from '@/lib/signedIn'
import type { BoardApi, Changes, Snapshot } from './api'
import { nextBatch } from './batch'
import { fitting, type Item } from './items'
import { removal } from './removal'
import { conflictOf, merge, put, settle, under, view } from './store'
import type { Base, Conflict, Edit, Edits } from './store'

/** Others see a change about this long after it was made; dragging one note after another
 *  stays far below the 120 writes a minute (`core/write_limit.py`). */
const PAUSE_MS = 1_000
const LONGEST_WAIT_MS = 30_000
/** A refusal that reading the board anew does not settle. */
const MAX_REFUSALS = 5

/** A board's contents in this tab: what is stored, and what she did on top of it. One batch
 *  at a time goes out; nothing from outside ever takes an unsent edit away. */
export class BoardSync {
  private base: Base = new Map()
  private revision = 0
  private pending: Edits = new Map()
  private sent: Edits | null = null
  /** The request of `sent`, word for word the same until it has an answer. */
  private request: Changes = {}
  private conflicts: Conflict[] = []
  private loaded = false
  private problem: Snapshot['problem'] = null
  private shown: Snapshot | null = null

  private timer: ReturnType<typeof setTimeout> | undefined
  private lastSent = 0
  private sending: Promise<void> | null = null
  private failures = 0
  private pulling: Promise<void> | null = null
  private pullAgain: Promise<void> | null = null
  private readonly listeners = new Set<() => void>()
  private signedIn = whileSignedIn()

  /** Told of what the board alone does not explain. */
  tell: (what: 'connectionGone' | 'kept') => void = () => undefined

  private readonly api: BoardApi

  constructor(api: BoardApi) {
    this.api = api
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => void this.listeners.delete(listener)
  }

  snapshot = (): Snapshot => {
    this.shown ??= {
      loaded: this.loaded,
      items: view(this.base, this.sent ?? new Map(), this.pending),
      conflicts: this.conflicts,
      unsaved: this.sent !== null || this.pending.size > 0 || this.conflicts.length > 0,
      problem: this.problem,
    }
    return this.shown
  }

  private changed() {
    this.shown = null
    for (const listener of this.listeners) listener()
  }

  /** How many look at it now. */
  get watchers() {
    return this.listeners.size
  }

  /** Reads what is new. Asked again while it reads, it reads once more afterwards: the
   *  first may have begun before what the second was told of. */
  pull = (): Promise<void> => {
    if (!this.pulling) {
      this.pulling = this.read().finally(() => (this.pulling = null))
      return this.pulling
    }
    this.pullAgain ??= this.pulling
      .catch(() => undefined)
      .then(() => {
        this.pullAgain = null
        return this.pull()
      })
    return this.pullAgain
  }

  private async read() {
    if (!this.loaded) {
      // What is there now, in several looks; then what changed while it was read.
      let base: Base = new Map()
      let first: number | null = null
      for (let since = 0, more = true; more;) {
        const page = await this.api.items(since, true)
        first ??= page.revision
        base = merge(base, page.items)
        since = page.items.at(-1)?.revision ?? since
        more = page.more && page.items.length > 0
      }
      this.base = merge(base, [...this.base.values()])
      this.revision = first ?? 0
    }
    for (let more = true; more;) {
      const page = await this.api.items(this.revision, false)
      this.base = merge(this.base, page.items)
      more = page.more && page.items.length > 0
      this.revision = more ? page.items.at(-1)!.revision : Math.max(this.revision, page.revision)
    }
    this.loaded = true
    this.review()
    this.changed()
    this.schedule()
  }

  /** Puts edits on the board at once and sends them soon. */
  edit = (edits: Iterable<readonly [string, Edit]>) => {
    for (const [id, edit] of edits) this.pending = put(this.pending, id, edit)
    this.review()
    this.changed()
    this.schedule()
  }

  /** Words of hers for one item, written with `from` before her. */
  write = (item: Item, text: string, from: string) => {
    const mine = fitting(item.kind, text)
    if (mine === from) return
    if (this.snapshot().items.has(item.id))
      this.edit([[item.id, { op: 'change', patch: { text: mine }, from }]])
    else if (mine) {
      this.conflicts = [...this.conflicts, conflictOf(item, mine, null)]
      this.changed()
    }
  }

  /** Takes items away; `undo` brings them back, with the connections that went along. */
  remove = (ids: string[]): (() => Promise<void>) => {
    const stored = view(this.base, this.sent ?? new Map())
    const { edits, back } = removal(ids, this.snapshot().items, stored, this.pending)
    this.edit(edits)
    return () => {
      this.edit(back)
      return this.settled()
    }
  }

  /** She chose: `text` over what is stored now, or as a new note where the item is gone;
   *  null leaves what is there. */
  decide = ({ id, theirs, at, ...rest }: Conflict, text: string | null, newId: string) => {
    this.conflicts = this.conflicts.filter((c) => c.id !== id || c.mine !== rest.mine)
    if (text === null) this.changed()
    else if (theirs !== null) this.edit([[id, { op: 'change', patch: { text }, from: theirs }]])
    else this.edit([[newId, { op: 'create', item: { id: newId, kind: 'note', text, ...at } }]])
  }

  /** Tries again after a problem. */
  retry = () => {
    this.failures = 0
    this.lastSent = 0
    this.problem = null
    // A session that ended by itself goes on once the same person is back; anybody else
    // never meets this board (`syncs.ts`).
    this.signedIn = whileSignedIn()
    clearTimeout(this.timer)
    this.changed()
    this.schedule()
  }

  /** Once everything is stored, or refused. */
  async settled(): Promise<void> {
    while (this.sent || this.pending.size > 0) {
      if (this.problem) throw this.problem.error
      clearTimeout(this.timer)
      await this.send()
    }
  }

  /** Sends at once, for a tab that is being left. */
  flush = () => {
    if (!this.problem) void this.send()
  }

  private schedule() {
    if (this.sending || this.problem || !this.loaded) return
    if (!this.sent && this.pending.size === 0) return
    clearTimeout(this.timer)
    const wait = Math.max(0, this.lastSent + PAUSE_MS - Date.now())
    this.timer = setTimeout(() => void this.send(), wait)
  }

  private send(): Promise<void> {
    this.sending ??= this.sendOnce().finally(() => {
      this.sending = null
      this.changed()
      this.schedule()
    })
    return this.sending
  }

  private async sendOnce() {
    if (this.signedIn.aborted) return this.stop(personChanged())
    if (!this.sent) {
      this.review()
      const batch = nextBatch(this.base, this.pending)
      this.pending = batch.left
      if (batch.dropped > 0) this.tell('connectionGone')
      if (batch.sent.size === 0) return
      this.sent = batch.sent
      this.request = batch.changes
    }
    this.lastSent = Date.now()
    try {
      const answer = await this.api.change(this.request)
      // Never the answer's revision: others' changes before it have not been read.
      this.base = merge(this.base, answer.items)
      this.sent = null
      this.failures = 0
      this.problem = null
    } catch (error) {
      await this.refused(error)
    }
  }

  private async refused(error: unknown): Promise<void> {
    this.failures += 1
    const status = error instanceof ApiError ? error.status : 0
    if (status === 0 || status === 429 || status >= 500) {
      // Maybe it went through: the very same goes out again.
      const told = error instanceof ApiError ? (error.retryAfter ?? 0) * 1_000 : 0
      const wait = Math.max(told, Math.min(LONGEST_WAIT_MS, 1_000 * 2 ** this.failures))
      this.problem = { error, waiting: true }
      this.timer = setTimeout(() => {
        this.problem = null
        void this.send()
      }, wait)
      return
    }
    const code = error instanceof ApiError ? error.code : ''
    const settles = code === 'board.item_conflict' || code === 'board.item_exists'
    if (this.failures > MAX_REFUSALS || !(settles || code === 'board.connection_invalid')) {
      // Nothing of it is stored; it stays on her screen until she decides.
      this.giveBack()
      return this.stop(error)
    }
    try {
      await this.pull()
    } catch (failure) {
      return this.refused(failure)
    }
    this.giveBack()
  }

  /** A refused batch goes back under what was done since, against what is stored now. */
  private giveBack() {
    if (!this.sent) return
    this.pending = under(this.settle(this.sent), this.pending)
    this.sent = null
    this.review()
  }

  private settle(wanted: Edits): Edits {
    const { edits, conflicts, kept } = settle(this.base, wanted)
    if (conflicts.length > 0) this.conflicts = [...this.conflicts, ...conflicts]
    if (kept > 0) this.tell('kept')
    return edits
  }

  /** Her unsent edits against what was just read. */
  private review() {
    if (this.sent) return
    this.pending = this.settle(this.pending)
  }

  private stop(error: unknown) {
    this.problem = { error, waiting: false }
  }

  /** Lets go of what cannot be stored. */
  discard = () => {
    this.pending = new Map()
    this.problem = null
    this.failures = 0
    this.changed()
  }
}
