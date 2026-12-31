import { ApiError } from '@/lib/api'
import { confirmSignedIn, personChanged, samePerson, whileSignedIn } from '@/lib/signedIn'
import type { BoardApi, Changes, Snapshot } from './api'
import { nextBatch } from './batch'
import { fitting, type Item } from './items'
import { readLive } from './pages'
import { bringBack, removal } from './removal'
import { maySettle, nextChange, waitAfter } from './retries'
import { conflictOf, merge, put, settle, under, view, words } from './store'
import type { Base, Conflict, Edit, Edits } from './store'

/** Others see a change about this long after it was made; dragging one note after another
 *  stays far below the 120 writes a minute (`core/write_limit.py`). */
const PAUSE_MS = 1_000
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
  /** In a row: requests without an answer, and refusals. */
  private unreached = 0
  private refusals = 0
  /** Somebody else may have signed in since the last request went out. */
  private doubt = false
  private pulling: Promise<void> | null = null
  private pullAgain: Promise<void> | null = null
  private readonly listeners = new Set<() => void>()
  private signedIn = whileSignedIn()
  /** Whether the person it was opened for is still the one at this tab. */
  readonly hers = samePerson()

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
  watchers = () => this.listeners.size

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
      const { base, revision } = await readLive(this.api)
      this.base = merge(base, [...this.base.values()])
      this.revision = revision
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

  /** Words of hers for one item, written with `before` as she found it. */
  write = (item: Item, text: string, before: string) => {
    const [mine, from] = [fitting(item.kind, text), fitting(item.kind, before)]
    if (mine === from) return
    if (this.snapshot().items.has(item.id))
      this.edit([[item.id, { op: 'change', patch: { text: mine }, from }]])
    else if (mine) {
      this.conflicts = [...this.conflicts, conflictOf(item, mine, null, this.base)]
      this.changed()
    }
  }

  /** Takes items away; `undo` brings them back, with the connections that went along, and
   *  is refused where nothing can come back. */
  remove = (ids: string[]): (() => Promise<void>) => {
    const stored = view(this.base, this.sent ?? new Map())
    const { edits, back } = removal(ids, this.snapshot().items, stored, this.sent, this.pending)
    this.edit(edits)
    return async () => {
      this.edit(back.map((way) => bringBack(way, this.base, this.sent)))
      await this.settled()
      const { items } = this.snapshot()
      const missing = back.filter(({ id }) => !items.has(id)).length
      if (missing === 0) return
      if (missing === back.length) throw new ApiError('board.connection_invalid', 422)
      this.tell('connectionGone')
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
    // A session that ended by itself goes on once the same person is back, never in
    // anybody else's name.
    if (!this.hers()) return
    this.unreached = this.refusals = 0
    this.lastSent = 0
    this.problem = null
    this.signedIn = whileSignedIn()
    clearTimeout(this.timer)
    this.changed()
    this.schedule()
  }

  /** Once everything is stored, however long the server is out of reach, or refused. */
  async settled(): Promise<void> {
    while (this.sent || this.pending.size > 0) {
      if (this.problem?.waiting) await nextChange(this)
      else if (this.problem) throw this.problem.error
      else {
        clearTimeout(this.timer)
        await this.send()
      }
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
      if (this.doubt) await confirmSignedIn()
      if (this.signedIn.aborted) return this.stop(personChanged())
      this.doubt = false
      const answer = await this.api.change(this.request)
      // Never the answer's revision: others' changes before it have not been read.
      this.base = merge(this.base, answer.items)
      this.sent = null
      this.unreached = this.refusals = 0
      this.problem = null
    } catch (error) {
      await this.refused(error)
    }
  }

  private async refused(error: unknown): Promise<void> {
    this.doubt = true
    const wait = waitAfter(error, this.unreached + 1)
    if (wait !== null) {
      // Maybe it went through: the very same goes out again.
      this.unreached += 1
      this.problem = { error, waiting: true }
      this.timer = setTimeout(() => {
        this.problem = null
        void this.send()
      }, wait)
      return
    }
    this.unreached = 0
    this.refusals += 1
    if (this.refusals > MAX_REFUSALS || !maySettle(error)) {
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
    this.sent = null
    this.problem = null
    this.unreached = this.refusals = 0
    this.changed()
  }

  /** What she wrote here and nobody else has. */
  words = () => words(this.conflicts, this.sent ?? new Map(), this.pending)
}
