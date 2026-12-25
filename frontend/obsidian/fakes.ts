/** The app and a vault in memory, for the engine's tests. */

import { hashOf } from './hash'
import {
  ApiError,
  type Data,
  type Entry,
  type Kind,
  type Local,
  type Ref,
  type Remote,
} from './model'
import { key } from './paths'

interface Stored extends Entry {
  data: Data
}

export class FakeRemote implements Remote {
  items = new Map<string, Stored>()
  canWrite = true
  maxBytes = 1000
  log: string[] = []
  restored: string | null = null
  sameText = (mine: string, theirs: string) => mine === theirs
  /** Called before every call; what it throws is the answer. */
  before: (call: string) => void = () => {}
  private next = 1
  private changes = 0

  private called(call: string) {
    this.log.push(call)
    this.before(call)
  }

  private state() {
    return `s${this.changes}`
  }

  at(path: string) {
    return [...this.items.values()].find((e) => key(e.path) === key(path))
  }

  /** A person changes something in the app. */
  async put(path: string, data: Data, kind: Kind = path.endsWith('.md') ? 'note' : 'file') {
    const there = this.at(path)
    const id = there?.id ?? `id${this.next++}`
    this.changes += 1
    const size = typeof data === 'string' ? null : data.byteLength
    const version = (there?.version ?? 0) + 1
    this.items.set(id, { kind, id, path, version, data, size, sha256: await hashOf(data) })
    return id
  }

  /** The version rises, the text stays (a page moved, a lock). */
  touch(path: string) {
    this.at(path)!.version += 1
    this.changes += 1
  }

  relocate(path: string, to: string) {
    const there = this.at(path)!
    there.path = to
    there.version += 1
    this.changes += 1
  }

  drop(path: string) {
    this.items.delete(this.at(path)!.id)
    this.changes += 1
  }

  paths() {
    return [...this.items.values()].map((e) => e.path).sort()
  }

  async vault() {
    this.called('vault')
    return {
      space: { id: 'space', name: 'Team' },
      can_write: this.canWrite,
      state: this.state(),
      restored: this.restored,
      max_file_bytes: this.maxBytes,
    }
  }

  async entries() {
    this.called('entries')
    const items = [...this.items.values()].map(({ data: _, ...entry }) => ({
      ...entry,
      sha256: entry.kind === 'note' ? null : entry.sha256,
    }))
    return { items, state: this.state() }
  }

  async read(entry: Entry) {
    this.called(`read ${entry.path}`)
    const found = this.items.get(entry.id)
    if (!found) throw new ApiError(404, 'page.not_found')
    return { entry: { ...found }, data: found.data }
  }

  private held(at: Ref): Stored {
    const found = this.items.get(at.id)
    if (!found) throw new ApiError(404, 'page.not_found')
    if (found.version !== at.version) throw new ApiError(409, 'page.version_conflict')
    return found
  }

  async write(kind: Kind, path: string, data: Data, at?: Ref) {
    this.called(`write ${path}`)
    if (at) this.held(at)
    else if (this.at(path)) throw new ApiError(409, 'vault.path_taken')
    return { ...this.items.get(await this.put(path, data, kind))! }
  }

  async same(at: Ref, text: string) {
    this.called('same')
    return this.sameText(text, this.held(at).data as string)
  }

  async move(_kind: Kind, at: Ref, path: string) {
    this.called(`move ${path}`)
    const found = this.held(at)
    const there = this.at(path)
    if (there && there !== found) throw new ApiError(409, 'vault.path_taken')
    this.relocate(found.path, path)
    return { ...found }
  }

  async remove(_kind: Kind, at: Ref) {
    const found = this.held(at)
    this.called(`remove ${found.path}`)
    this.drop(found.path)
  }
}

export class FakeLocal implements Local {
  files = new Map<string, { data: Data; mtime: number }>()
  trashed: string[] = []
  gone = false
  reads = 0
  /** Called before a write, as an editor that is faster. */
  beforeWrite: (path: string) => void = () => {}
  private clock = 1

  put(path: string, data: Data) {
    this.files.set(path, { data, mtime: this.clock++ })
  }

  text(path: string) {
    return this.files.get(path)?.data
  }

  paths() {
    return [...this.files.keys()].sort()
  }

  private size(data: Data) {
    return typeof data === 'string' ? new TextEncoder().encode(data).length : data.byteLength
  }

  async list() {
    if (this.gone) return null
    return [...this.files].map(([path, f]) => ({ path, mtime: f.mtime, size: this.size(f.data) }))
  }

  async read(path: string) {
    this.reads += 1
    return this.files.get(path)!.data
  }

  async write(path: string, data: Data, expected: string | null) {
    this.beforeWrite(path)
    const there = this.files.get(path)
    if ((there ? await hashOf(there.data) : null) !== expected) return false
    this.put(path, data)
    return { mtime: this.files.get(path)!.mtime, size: this.size(data) }
  }

  spelled(path: string) {
    const parts = path.split('/')
    for (let n = 1; n < parts.length; n += 1) {
      const folder = `${parts.slice(0, n).join('/')}/`
      const there = [...this.files.keys()].filter((p) => key(p).startsWith(key(folder)))
      if (there.length && !there.some((p) => p.startsWith(folder))) {
        parts.splice(0, n, ...there[0]!.split('/').slice(0, n))
      }
    }
    return parts.join('/')
  }

  async rename(from: string, to: string) {
    if (this.files.has(to)) throw new Error('exists')
    this.files.set(to, this.files.get(from)!)
    this.files.delete(from)
  }

  async trash(path: string) {
    this.files.delete(path)
    this.trashed.push(path)
  }
}
