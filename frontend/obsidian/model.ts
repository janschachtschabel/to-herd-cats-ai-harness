/** What the engine compares: a folder of the vault (`Local`), a space of the app
 *  (`Remote`) and what both held when they last agreed (`State`). Paths are relative to
 *  the synced folder, with `/`. */

export type Kind = 'note' | 'file'
export type Data = string | ArrayBuffer // a note's text, a file's bytes

export interface Entry {
  kind: Kind
  id: string
  path: string
  /** Rises with every change of the page or file, also with one that leaves its text. */
  version: number
  /** A file's; a note's only in the answer to a read or a write, never in the list. */
  sha256: string | null
  size: number | null
}

export interface VaultInfo {
  space: { id: string; name: string }
  can_write: boolean
  /** Changes with anything in the space's notes and files. */
  state: string
  /** The last backup put back, if any: versions may have begun again. */
  restored: string | null
  max_file_bytes: number
}

export interface Ref {
  id: string
  version: number
}

export interface Remote {
  vault(): Promise<VaultInfo>
  /** All of them, read at one `state`. */
  entries(): Promise<{ items: Entry[]; state: string }>
  read(entry: Entry): Promise<{ entry: Entry; data: Data }>
  /** New without `at`, else other content for the one that is there. */
  write(kind: Kind, path: string, data: Data, at?: Ref): Promise<Entry>
  /** Whether this text for the note differs from the app's only in how it is written. */
  same(at: Ref, text: string): Promise<boolean>
  move(kind: Kind, at: Ref, path: string): Promise<Entry>
  remove(kind: Kind, at: Ref): Promise<void>
}

export interface Stat {
  mtime: number
  size: number
}

export interface LocalFile extends Stat {
  path: string
}

export interface Local {
  /** Null: the synced folder itself is gone. */
  list(): Promise<LocalFile[] | null>
  read(path: string): Promise<Data>
  /** `expected`: the hash of what is there now, null for nothing. False, and nothing
   *  written, when somebody was faster. */
  write(path: string, data: Data, expected: string | null): Promise<Stat | false>
  /** The path with the folders that are there spelled as they are here: `plan` and
   *  `Plan` are one folder on many systems. */
  spelled(path: string): string
  rename(from: string, to: string): Promise<void>
  /** Into the trash Obsidian is set to. */
  trash(path: string): Promise<void>
}

/** One note or file both sides have. */
export interface Known {
  id: string
  kind: Kind
  version: number
  remotePath: string
  /** Of the app's content when both agreed (it writes a note a little differently). */
  remoteHash: string
  localPath: string
  /** Where it lies now: a rename in Obsidian moves this alone. With a `/` at the end: it
   *  is gone, and another file has its name (`follow.ts`). */
  at: string
  hash: string
  mtime: number
  size: number
}

export interface State {
  /** The app's state when nothing was left to do. */
  seen: string | null
  /** The app's `restored` when `known` was written. */
  restored?: string | null
  known: Known[]
  /** What the app does not take, by path, until the file changes; `move`: its content is
   *  there, only the new name is refused. */
  refused: Record<string, Stat & { code: string; move?: boolean }>
}

export const emptyState = (): State => ({ seen: null, known: [], refused: {} })

export type Side = 'here' | 'there'
/** What to do about many deletions at once. */
export type Answer = 'delete' | 'restore' | 'later'
export type Ask = (side: Side, count: number, of: number) => Promise<Answer>

export interface Report {
  uploaded: number
  downloaded: number
  moved: number
  deleted: number
  /** Copies of what was written here while the app had something else. */
  conflicts: string[]
  /** What stays out of the app, with the reason's code. */
  refused: { path: string; code: string }[]
  /** What this device could not write, rename or delete: tried again with every run. */
  failed: string[]
  /** Changed here, but the person may only read the space. */
  readOnly: string[]
  /** Stopped before many deletions; the next run asks again. */
  waiting: boolean
}

/** An answer of the app that is no success. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  constructor(status: number, code: string) {
    super(code)
    this.status = status
    this.code = code
  }
}
