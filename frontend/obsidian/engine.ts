/** One run of the sync: a folder of the vault and a space of the app, both ways.
 *
 *  Both sides are compared with what they held when they last agreed (`State`), so a
 *  change, a move and a deletion each have a side they came from. Changed on both, the
 *  app's text stays in place and ours lies beside it as a conflict copy. Nothing is
 *  deleted after a failure: whatever fails but for one file's own sake ends the run, and
 *  the next one compares anew. */

import { onePerPath } from './follow'
import { hashOf } from './hash'
import {
  ApiError,
  type Ask,
  type Data,
  type Entry,
  type Known,
  type Local,
  type LocalFile,
  type Remote,
  type Report,
  type Side,
  type State,
  type VaultInfo,
} from './model'
import {
  conflictCopy,
  depth,
  fitting,
  free,
  isConflictCopy,
  isHidden,
  isNumbered,
  key,
  kindOf,
} from './paths'

/** Fewer deletions than this go without a question. */
const MANY = 10
/** What a pass changes may concern another file: it is looked at again, at most so often. */
const PASSES = 4
/** Until then an empty note may be one somebody is about to name. */
const BLANK_REST_MS = 60_000

export interface Options {
  ask: Ask
  now: () => Date
  word: 'Konflikt' | 'conflict'
  /** Keeps `state` where a restart finds it; called after each change of it. */
  save?: () => void
  /** Called before the folder is read: puts renames seen meanwhile into `state`. */
  catchUp?: () => void
}

export async function sync(
  remote: Remote,
  local: Local,
  state: State,
  options: Options,
): Promise<Report> {
  return new Run(remote, local, state, options).all()
}

/** Of one step: she may write notes and not delete them. */
const NO_RIGHT = 'auth.permission_denied'
const TAKEN = 'vault.path_taken'

const isBlank = (data: Data) => typeof data === 'string' && data.trim() === ''

/** Refusals that concern the one file, not the connection or the person. */
const ownFault = (error: unknown): error is ApiError =>
  error instanceof ApiError &&
  [403, 413, 415, 422].includes(error.status) &&
  (error.code === NO_RIGHT || !/^(auth|obsidian)\./.test(error.code))
/** Somebody was faster: the next pass sees what it is now. */
const outrun = (error: unknown): boolean =>
  error instanceof ApiError && (error.status === 404 || error.status === 409)

/** This device could not write, rename or delete one file: a name its system refuses, a
 *  full disk. The others go on. */
class LocalFault extends Error {}

async function locally<T>(work: Promise<T>): Promise<T> {
  try {
    return await work
  } catch {
    throw new LocalFault()
  }
}

class Run {
  private readonly remote: Remote
  private readonly local: Local
  private readonly state: State
  private readonly options: Options
  private info!: VaultInfo
  private files = new Map<string, LocalFile>()
  /** Conflict copies that belong to this device alone, unless the app has one so named. */
  private copies: LocalFile[] = []
  /** How many files here have this key: two that differ in case may both exist. */
  private taken = new Map<string, number>()
  private entries = new Map<string, Entry>()
  /** Paths the app refused once as taken, by something this person may not even see. */
  private readonly collided = new Set<string>()
  /** Something was done or was outrun: the pass is not the last. */
  private busy = false
  private readonly report: Report = {
    uploaded: 0,
    downloaded: 0,
    moved: 0,
    deleted: 0,
    conflicts: [],
    refused: [],
    failed: [],
    readOnly: [],
    waiting: false,
  }

  constructor(remote: Remote, local: Local, state: State, options: Options) {
    this.remote = remote
    this.local = local
    this.state = state
    this.options = options
  }

  async all(): Promise<Report> {
    this.info = await this.remote.vault()
    if (this.info.restored !== (this.state.restored ?? null)) {
      // The app went back to a backup: what both sides had says nothing any more, not even
      // by its versions. They meet anew, by content, and nothing is deleted.
      Object.assign(this.state, { known: [], seen: null, restored: this.info.restored })
    }
    const ids = new Set<string>() // an earlier plugin might note two files for one entry
    this.state.known = this.state.known.filter((k) => !ids.has(k.id) && ids.add(k.id))
    if (this.info.state !== this.state.seen) this.forgive(TAKEN)
    const there = await this.look()
    if (this.info.state === this.state.seen && there && !(await this.changedHere())) {
      return this.told()
    }
    for (let pass = 0; pass < PASSES; pass += 1) {
      const listed = await this.remote.entries()
      this.entries = new Map(listed.items.map((entry) => [entry.id, entry]))
      this.busy = false
      const folder = pass === 0 ? there : await this.look()
      if (!(await this.pass(folder))) {
        this.report.waiting = true
        break
      }
      if (!this.busy) {
        // What failed here is looked at again, though nothing changes.
        this.state.seen = this.report.failed.length ? null : listed.state
        break
      }
    }
    this.save()
    return this.told()
  }

  private told(): Report {
    const { refused } = this.state
    for (const path of Object.keys(refused)) {
      if (this.files.has(path)) this.report.refused.push({ path, code: refused[path]!.code })
      else delete refused[path]
    }
    this.report.readOnly.sort()
    return this.report
  }

  /** What was refused for this reason is tried again. */
  private forgive(code: string) {
    const { refused } = this.state
    for (const path of Object.keys(refused)) if (refused[path]!.code === code) delete refused[path]
  }

  private save() {
    this.options.save?.()
  }

  // --- what is there -----------------------------------------------------------------

  /** Reads the folder; false when it is gone. */
  private async look(): Promise<boolean> {
    this.options.catchUp?.()
    this.state.known = onePerPath(this.state.known)
    const found = await this.local.list()
    const known = new Set(this.state.known.map((k) => k.at))
    const mine = (found ?? []).filter((f) => !isHidden(f.path))
    const isCopy = (f: LocalFile) => isConflictCopy(f.path) && !known.has(f.path)
    this.copies = mine.filter(isCopy)
    this.files = new Map(mine.filter((f) => !isCopy(f)).map((file) => [file.path, file]))
    this.taken = new Map()
    for (const file of found ?? []) this.occupies(file.path)
    return found !== null
  }

  private async changedHere(): Promise<boolean> {
    const at = new Set(this.state.known.map((known) => known.at))
    for (const known of this.state.known) {
      const file = this.files.get(known.at)
      if (!file || (known.at !== known.localPath && !this.isRefused(file, true))) return true
      if (await this.differs(known)) return true
    }
    for (const file of this.files.values()) {
      if (!at.has(file.path) && !this.isRefused(file, false)) return true
    }
    return false
  }

  /** Whether the file has other content than both sides had; reads it only when its
   *  time or size says it might. */
  private async differs(known: Known): Promise<boolean> {
    const file = this.files.get(known.at)!
    if (file.mtime === known.mtime && file.size === known.size) return false
    if ((await hashOf(await this.local.read(known.at))) !== known.hash) return true
    known.mtime = file.mtime
    known.size = file.size
    return false
  }

  /** Whether the app refused this very file, or (`move`) its new name. */
  private isRefused(file: LocalFile, move: boolean): boolean {
    const refused = this.state.refused[file.path]
    if (!refused || Boolean(refused.move) !== move) return false
    if (refused.mtime === file.mtime && refused.size === file.size) return true
    delete this.state.refused[file.path]
    return false
  }

  // --- one pass ----------------------------------------------------------------------

  /** False: stopped before many deletions. */
  private async pass(folder: boolean): Promise<boolean> {
    await this.findRenamed()
    const named = new Set([...this.entries.values()].map((entry) => key(entry.path)))
    for (const copy of this.copies) if (named.has(key(copy.path))) this.files.set(copy.path, copy)
    const known = this.state.known.filter((k) => this.entries.has(k.id) || this.files.has(k.at))
    this.state.known = known
    if (!(await this.deletions(known, folder))) return false
    const both = () =>
      this.state.known.filter((k) => this.entries.has(k.id) && this.files.has(k.at))
    for (const k of both().sort((a, b) => depth(a.at) - depth(b.at))) await this.move(k)
    for (const k of both()) await this.unnumber(k)
    // Files before notes: a note finds what it shows.
    const files = [...this.files.values()].sort(
      (a, b) =>
        Number(kindOf(a.path) === 'note') - Number(kindOf(b.path) === 'note') ||
        a.path.localeCompare(b.path),
    )
    const byPath = new Map(both().map((k) => [k.at, k]))
    const met = new Set(this.state.known.map((k) => k.id))
    const free = new Map(
      [...this.entries.values()].filter((e) => !met.has(e.id)).map((e) => [key(e.path), e]),
    )
    for (const file of files) {
      const k = byPath.get(file.path)
      if (k) {
        await this.content(k)
        continue
      }
      let entry = free.get(key(file.path))
      // Of two files that differ in case alone, the entry is the one written so.
      if (entry && entry.path !== file.path && this.files.has(entry.path)) entry = undefined
      entry ??= await this.unanswered(file, free)
      if (entry) {
        free.delete(key(entry.path))
        await this.meet(file, entry)
      } else await this.create(file)
    }
    const now = new Set(this.state.known.map((k) => k.id))
    for (const entry of this.entries.values()) if (!now.has(entry.id)) await this.fetch(entry)
    return true
  }

  /** One step of one file: its own refusal is noted, an outrun one looked at again. */
  private async step(path: string, work: () => Promise<void>, move = false): Promise<void> {
    try {
      await work()
    } catch (error) {
      if (error instanceof LocalFault) {
        if (!this.report.failed.includes(path)) this.report.failed.push(path)
      } else if (error instanceof ApiError && error.code === TAKEN && this.collided.has(path)) {
        this.refuse(path, TAKEN, move) // the list was read again since, and shows nothing there
      } else if (outrun(error)) {
        if ((error as ApiError).code === TAKEN) this.collided.add(path)
        this.busy = true
      } else if (ownFault(error)) this.refuse(path, error.code, move)
      else {
        this.save()
        throw error
      }
    }
  }

  private refuse(path: string, code: string, move = false) {
    const file = this.files.get(path)
    // A right may come back; what the file is stays until it changes.
    if (file && code !== NO_RIGHT)
      this.state.refused[path] = { mtime: file.mtime, size: file.size, code, ...(move && { move }) }
    else this.report.refused.push({ path: path.replace(/\/+$/, ''), code }) // `follow.ts`
  }

  /** A file that is gone and a new one with its content: renamed while nobody watched. */
  private async findRenamed(): Promise<void> {
    const lost = this.state.known.filter((k) => !this.files.has(k.at))
    if (!lost.length) return
    const at = new Set(this.state.known.map((k) => k.at))
    for (const file of this.files.values()) {
      if (at.has(file.path)) continue
      const alike = lost.filter(
        (k) => !this.files.has(k.at) && k.kind === kindOf(file.path) && k.size === file.size,
      )
      if (!alike.length) continue
      const hash = await hashOf(await this.local.read(file.path))
      const found = alike.find((k) => k.hash === hash)
      if (found) found.at = file.path
    }
  }

  // --- deletions ---------------------------------------------------------------------

  private async deletions(known: Known[], folder: boolean): Promise<boolean> {
    const here: Known[] = []
    const there: Known[] = []
    for (const k of known) {
      const entry = this.entries.get(k.id)
      if (!this.files.has(k.at)) {
        // Changed in the app since: it comes back (as everything does to a reader).
        if (this.info.can_write && entry && (await this.sameThere(k, entry))) there.push(k)
        else this.forget(k)
      } else if (!entry) {
        if ((await this.differs(k)) || (await this.isFolderNote(k.at))) this.forget(k)
        else here.push(k)
      }
    }
    const all = known.length
    if (!(await this.agree('there', there, all, !folder))) return false
    if (!(await this.agree('here', here, all, this.entries.size === 0))) return false
    // Files before notes: the app hands the files of a deleted note on, as new versions.
    const deepest = (a: Known, b: Known) =>
      Number(a.kind === 'note') - Number(b.kind === 'note') || depth(b.at) - depth(a.at)
    for (const k of there.sort(deepest)) {
      await this.step(k.at, async () => {
        const at = { id: k.id, version: this.entries.get(k.id)!.version }
        try {
          await this.remote.remove(k.kind, at)
        } catch (error) {
          // Refused: it comes back. Outrun: the next pass looks whether its content changed.
          if (ownFault(error)) this.forget(k)
          throw error
        }
        this.forget(k)
        this.entries.delete(k.id)
        this.done('deleted')
      })
    }
    for (const k of here.sort(deepest)) {
      const read = await hashOf(await this.local.read(k.at))
      if (read !== k.hash) {
        this.forget(k)
        continue
      }
      await this.step(k.at, async () => {
        await locally(this.local.trash(k.at))
        this.forget(k)
        this.leaves(k.at)
        this.done('deleted')
      })
    }
    return true
  }

  /** Whether these deletions may go on: asked when they are many, or everything. */
  private async agree(side: Side, which: Known[], all: number, everything: boolean) {
    if (!which.length || !(everything || (which.length > MANY && which.length > all / 2))) {
      return true
    }
    const answer = await this.options.ask(side, which.length, all)
    if (answer === 'later') return false
    if (answer === 'restore') {
      for (const k of which.splice(0)) this.forget(k)
    }
    return true
  }

  /** An empty note beside its folder: in the app the page is the folder alone. */
  private async isFolderNote(path: string): Promise<boolean> {
    if (kindOf(path) !== 'note') return false
    const inside = key(path.slice(0, -'.md'.length) + '/')
    const holds = (other: string) => key(other).startsWith(inside)
    const folder =
      [...this.files.keys()].some(holds) || [...this.entries.values()].some((e) => holds(e.path))
    return folder && isBlank(await this.local.read(path))
  }

  private forget(known: Known) {
    this.state.known = this.state.known.filter((k) => k !== known)
    this.busy = true
  }

  // --- one file ----------------------------------------------------------------------

  private async move(k: Known): Promise<void> {
    const entry = this.entries.get(k.id)!
    if (entry.path !== k.remotePath) {
      await this.step(entry.path, async () => {
        const target = await this.place(entry.path, k.at)
        if (target !== k.at) await this.rename(k, target)
        k.remotePath = entry.path
        k.localPath = k.at
      })
    } else if (k.at !== k.localPath) {
      if (!this.info.can_write) {
        k.localPath = k.at
        return
      }
      if (this.isRefused(this.files.get(k.at)!, true)) return
      const work = async () => {
        const to = k.at
        const same = await this.sameThere(k, entry)
        const moved = await this.remote.move(k.kind, { id: k.id, version: entry.version }, to)
        // With another text there the hash stays the old one: the content comes next.
        this.agreed(k, moved, same)
        k.localPath = to
        delete this.state.refused[to]
        this.done('moved')
      }
      await this.step(k.at, work, true)
    }
  }

  private async rename(k: Known, to: string): Promise<void> {
    const from = k.at
    await locally(this.local.rename(from, to))
    this.moves(k, from, to)
    this.done('moved')
  }

  /** `Plan 2` here, `Plan` in the app: a number that was needed for a moment (two notes
   *  changed names) goes once the name is free. */
  private async unnumber(k: Known): Promise<void> {
    const { path } = this.entries.get(k.id)!
    if (k.at === path || k.at !== k.localPath || k.remotePath !== path) return
    const name = this.local.spelled(path)
    if (!isNumbered(k.at, name) || this.taken.has(key(name))) return
    await this.step(path, async () => {
      await this.rename(k, name)
      k.localPath = k.at
    })
  }

  private async content(k: Known): Promise<void> {
    await this.step(k.at, async () => {
      const entry = this.entries.get(k.id)!
      const here = await this.differs(k)
      const there = !(await this.sameThere(k, entry))
      if (here && there) await this.settle(k, entry)
      else if (here) await this.send(k, entry)
      else if (there) await this.take(k, entry)
    })
  }

  /** Whether the app still has the content both sides had. A note's version may have
   *  risen alone; then its text is read once, and the new version noted. */
  private async sameThere(k: Known, entry: Entry): Promise<boolean> {
    if (entry.version === k.version) return true
    const hash = entry.sha256 ?? (await this.read(entry)).entry.sha256
    if (hash !== k.remoteHash) return false
    k.version = entry.version
    return true
  }

  private async read(entry: Entry): Promise<{ entry: Entry; data: Data }> {
    const read = await this.remote.read(entry)
    this.entries.set(entry.id, read.entry)
    return read
  }

  private async send(k: Known, entry: Entry): Promise<void> {
    const file = this.files.get(k.at)!
    if (!this.info.can_write) {
      if (!this.report.readOnly.includes(k.at)) this.report.readOnly.push(k.at)
      return
    }
    if (this.isRefused(file, false) || this.isTooLarge(file)) return
    const data = await this.local.read(k.at)
    const at = { id: k.id, version: entry.version }
    const written = await this.remote.write(k.kind, entry.path, data, at)
    this.agreed(k, written)
    Object.assign(k, { hash: await hashOf(data), mtime: file.mtime, size: file.size })
    this.done('uploaded')
  }

  private async take(k: Known, entry: Entry): Promise<void> {
    const read = await this.remote.read(entry)
    const stat = await locally(this.local.write(k.at, read.data, k.hash))
    this.busy = true
    if (!stat) return
    this.agreed(k, read.entry)
    Object.assign(k, { hash: await hashOf(read.data), ...stat })
    this.done('downloaded')
  }

  /** Changed on both sides. */
  private async settle(k: Known, entry: Entry): Promise<void> {
    const read = await this.remote.read(entry)
    const kept = await this.beside(k.at, read)
    if (!kept) return
    this.agreed(k, read.entry)
    Object.assign(k, { hash: await hashOf(kept.data), ...kept.stat })
  }

  /** The app's entry made of this file, under the name the app gave it, by a run that
   *  never heard the answer: only with the same content. */
  private async unanswered(file: LocalFile, free: Map<string, Entry>): Promise<Entry | undefined> {
    const name = fitting(file.path)
    const entry = name === file.path ? undefined : free.get(key(name))
    if (!entry || entry.kind !== kindOf(file.path) || this.files.has(entry.path)) return undefined
    const ours = await this.local.read(file.path)
    let same = false
    await this.step(file.path, async () => {
      if (typeof ours === 'string') same = await this.remote.same(entry, ours)
      else same = (await hashOf(ours)) === entry.sha256
    })
    return same ? entry : undefined
  }

  /** A file here and one there with the same name that never met. */
  private async meet(file: LocalFile, entry: Entry): Promise<void> {
    await this.step(file.path, async () => {
      const read = await this.remote.read(entry)
      const kept = await this.beside(file.path, read)
      if (kept) await this.add(read.entry, file.path, kept.data, kept.stat)
    })
  }

  /** Puts the app's content in place; ours goes into a copy beside it if it differs. Ours
   *  stays when the app would only write it another way. Answers what lies there now. */
  private async beside(path: string, read: { entry: Entry; data: Data }) {
    const theirs = read.data
    const ours = await this.local.read(path)
    const hash = await hashOf(ours)
    const { mtime, size } = this.files.get(path)!
    if (hash === (await hashOf(theirs))) return { data: ours, stat: { mtime, size } }
    if (typeof ours === 'string' && (await this.remote.same(read.entry, ours))) {
      return { data: ours, stat: { mtime, size } }
    }
    this.busy = true
    const { now, word } = this.options
    const copy = free(conflictCopy(path, now(), word), (p) => this.taken.has(key(p)))
    if (!(await locally(this.local.write(copy, ours, null)))) return false
    this.occupies(copy)
    let stat: Awaited<ReturnType<Local['write']>> = false
    try {
      stat = await locally(this.local.write(path, theirs, hash))
    } finally {
      if (stat) this.report.conflicts.push(copy)
      else await locally(this.local.trash(copy)) // typed on meanwhile: the next pass copies that
    }
    return stat && { data: theirs, stat }
  }

  private async create(file: LocalFile): Promise<void> {
    if (this.state.known.some((k) => k.at === file.path)) return
    if (!this.info.can_write) {
      if (!this.report.readOnly.includes(file.path)) this.report.readOnly.push(file.path)
      return
    }
    if (this.isRefused(file, false) || this.isTooLarge(file)) return
    const data = await this.local.read(file.path)
    if (isBlank(data)) {
      const rested = this.options.now().getTime() - file.mtime >= BLANK_REST_MS
      if (!rested || (await this.isFolderNote(file.path))) return
    }
    await this.step(file.path, async () => {
      const entry = await this.remote.write(kindOf(file.path), file.path, data)
      this.entries.set(entry.id, entry)
      await this.add(entry, file.path, data, file)
      this.done('uploaded')
    })
  }

  private async fetch(entry: Entry): Promise<void> {
    await this.step(entry.path, async () => {
      const { entry: read, data } = await this.remote.read(entry)
      const path = await this.place(entry.path)
      const stat = await locally(this.local.write(path, data, null))
      this.busy = true
      if (!stat) return
      this.occupies(path)
      await this.add(read, path, data, stat)
      this.done('downloaded')
    })
  }

  // --- keeping count -----------------------------------------------------------------

  private isTooLarge(file: LocalFile): boolean {
    if (kindOf(file.path) === 'note' || file.size <= this.info.max_file_bytes) return false
    this.refuse(file.path, 'attachment.too_large')
    return true
  }

  /** Where the app's path fits here; `own` is the file's own place now. */
  private async place(path: string, own?: string): Promise<string> {
    return free(
      this.local.spelled(path),
      (p) => this.taken.has(key(p)) && (own === undefined || key(p) !== key(own)),
    )
  }

  private async add(entry: Entry, path: string, data: Data, stat: { mtime: number; size: number }) {
    const hash = await hashOf(data)
    this.state.known.push({
      id: entry.id,
      kind: entry.kind,
      version: entry.version,
      remotePath: entry.path,
      remoteHash: entry.sha256 ?? hash,
      localPath: path,
      at: path,
      hash,
      mtime: stat.mtime,
      size: stat.size,
    })
  }

  private agreed(k: Known, entry: Entry, content = true) {
    this.entries.set(entry.id, entry)
    k.remotePath = entry.path
    if (!content) return
    k.version = entry.version
    k.remoteHash = entry.sha256 ?? k.remoteHash
  }

  private moves(k: Known, from: string, to: string) {
    const file = this.files.get(from)!
    this.leaves(from)
    this.files.set(to, { ...file, path: to })
    this.occupies(to)
    k.at = to
  }

  private leaves(path: string) {
    this.files.delete(path)
    const left = (this.taken.get(key(path)) ?? 1) - 1
    if (left) this.taken.set(key(path), left)
    else this.taken.delete(key(path))
  }

  private occupies(path: string) {
    this.taken.set(key(path), (this.taken.get(key(path)) ?? 0) + 1)
  }

  private done(what: 'uploaded' | 'downloaded' | 'moved' | 'deleted') {
    this.report[what] += 1
    this.busy = true
    this.save()
  }
}
