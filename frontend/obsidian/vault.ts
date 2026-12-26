/** A folder of the open vault as the engine's `Local`, through Obsidian's own files, so
 *  open notes, links and the trash behave as when a person does it. */

import { normalizePath, TFile, TFolder, type App } from 'obsidian'
import { hashOf } from './hash'
import type { Data, Local, LocalFile, Stat } from './model'
import { folderOf, key, kindOf } from './paths'

export class VaultFolder implements Local {
  private readonly app: App
  private folder: string
  /** Paths (of the vault) a rename of ours comes from: the plugin does not take it for
   *  the person's. */
  readonly renaming = new Set<string>()

  constructor(app: App, folder: string) {
    this.app = app
    this.folder = normalizePath(folder)
  }

  /** A folder of the vault has another name now, maybe the synced one or one around it. */
  follow(from: string, to: string) {
    if (this.folder === from || this.folder.startsWith(`${from}/`))
      this.folder = to + this.folder.slice(from.length)
  }

  async list(): Promise<LocalFile[] | null> {
    const root = this.app.vault.getFolderByPath(this.folder)
    if (!root) return null
    const found: LocalFile[] = []
    const folders: TFolder[] = [root]
    for (let folder = folders.pop(); folder; folder = folders.pop()) {
      for (const child of folder.children) {
        if (child instanceof TFolder) folders.push(child)
        else if (child instanceof TFile) {
          const path = child.path.slice(this.folder.length + 1)
          found.push({ path, mtime: child.stat.mtime, size: child.stat.size })
        }
      }
    }
    return found
  }

  async read(path: string): Promise<Data> {
    const file = this.file(path)
    if (!file) throw new Error('gone') // the run ends, the next one sees it
    return kindOf(path) === 'note' ? this.app.vault.read(file) : this.app.vault.readBinary(file)
  }

  async write(path: string, data: Data, expected: string | null): Promise<Stat | false> {
    const { vault } = this.app
    const file = this.file(path)
    if (!file) {
      if (expected !== null || vault.getAbstractFileByPath(this.full(path))) return false
      await this.makeFolder(path)
      const made =
        typeof data === 'string'
          ? await vault.create(this.full(path), data)
          : await vault.createBinary(this.full(path), data)
      return { mtime: made.stat.mtime, size: made.stat.size }
    }
    if (expected === null) return false
    const before = await this.read(path)
    if ((await hashOf(before)) !== expected) return false
    if (typeof data === 'string') {
      let untouched = false
      await vault.process(file, (now) => {
        untouched = now === before
        return untouched ? data : now
      })
      if (!untouched) return false
    } else {
      await vault.modifyBinary(file, data)
    }
    return { mtime: file.stat.mtime, size: file.stat.size }
  }

  spelled(path: string): string {
    let folder = this.app.vault.getFolderByPath(this.folder)
    const parts = path.split('/')
    for (let n = 0; n < parts.length - 1 && folder; n += 1) {
      const named = (f: TFolder) => f.path.slice(f.path.lastIndexOf('/') + 1)
      const there = folder.children.filter(
        (f): f is TFolder => f instanceof TFolder && key(named(f)) === key(parts[n]!),
      )
      folder = there.find((f) => named(f) === parts[n]) ?? there[0] ?? null
      if (folder) parts[n] = named(folder)
    }
    return parts.join('/')
  }

  async rename(from: string, to: string): Promise<void> {
    const file = this.file(from)
    if (!file) throw new Error('gone')
    await this.makeFolder(to)
    this.renaming.add(file.path)
    try {
      // Links to it follow, as when a person renames it.
      await this.app.fileManager.renameFile(file, this.full(to))
    } finally {
      this.renaming.delete(this.full(from))
    }
    await this.tidy(from)
  }

  async trash(path: string): Promise<void> {
    const file = this.file(path)
    if (!file) return
    await this.app.fileManager.trashFile(file)
    await this.tidy(path)
  }

  private full(path: string): string {
    return `${this.folder}/${path}`
  }

  private file(path: string): TFile | null {
    return this.app.vault.getFileByPath(this.full(path))
  }

  private async makeFolder(path: string): Promise<void> {
    const parts = this.full(folderOf(path)).replace(/\/$/, '').split('/')
    for (let n = 1; n <= parts.length; n += 1) {
      const folder = parts.slice(0, n).join('/')
      if (!this.app.vault.getAbstractFileByPath(folder)) await this.app.vault.createFolder(folder)
    }
  }

  /** Folders that lost their last file go, never the synced one. */
  private async tidy(path: string): Promise<void> {
    let folder = folderOf(path).slice(0, -1)
    while (folder) {
      const there = this.app.vault.getFolderByPath(this.full(folder))
      if (!there || there.children.length) return
      try {
        await this.app.fileManager.trashFile(there)
      } catch {
        return // an empty folder that stays is no harm
      }
      folder = folderOf(folder).slice(0, -1)
    }
  }
}
