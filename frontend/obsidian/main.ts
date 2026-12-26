/** The plugin: which spaces are connected, and when they are synced. A run follows a
 *  change here after a short rest, and otherwise asks once a minute. */

import { Notice, Plugin, type TAbstractFile } from 'obsidian'
import { AskModal } from './AskModal'
import { apiFor } from './request'
import { sync } from './engine'
import { ApiError, type Report } from './model'
import { SettingsTab } from './settings'
import { Store, type Connection } from './store'
import { texts, wordError, type Texts } from './texts'
import { VaultFolder } from './vault'

const EVERY_MS = 60_000
const REST_MS = 4_000
const SAVE_MS = 3_000

/** How a connection stands, for the settings; `held`: only a person starts it again. */
export interface Standing {
  report?: Report
  error?: string
  held?: boolean
}

export default class HerdSync extends Plugin {
  store!: Store
  t!: Texts
  readonly standing = new Map<string, Standing>()
  /** The settings redraw themselves with it. */
  onStanding: () => void = () => {}
  private bar?: HTMLElement
  private running: Promise<void> | null = null
  private rest?: number
  private local?: VaultFolder
  private renames: [from: string, to: string][] = []
  private stopped = false

  override onload() {
    this.store = new Store(this.app)
    this.t = texts()
    this.bar = this.addStatusBarItem()
    this.addCommand({ id: 'sync-now', name: this.t.command, callback: () => void this.now() })
    this.addRibbonIcon('refresh-cw', this.t.command, () => void this.now())
    this.addSettingTab(new SettingsTab(this))
    // Before the layout is ready Obsidian reports every file it finds as new.
    this.app.workspace.onLayoutReady(() => {
      const { vault } = this.app
      this.registerEvent(vault.on('create', (file) => this.changed(file)))
      this.registerEvent(vault.on('modify', (file) => this.changed(file)))
      this.registerEvent(vault.on('delete', (file) => this.changed(file)))
      this.registerEvent(vault.on('rename', (file, from) => this.renamed(file, from)))
      this.registerInterval(window.setInterval(() => void this.run(false), EVERY_MS))
      void this.run(false)
    })
  }

  override onunload() {
    this.stopped = true
    window.clearTimeout(this.rest)
  }

  /** A person asked: also what waits for a decision or a new key is tried. */
  async now() {
    if (!this.store.connections.length) new Notice(this.t.notConnected)
    await this.run(true)
  }

  /** One run at a time; one asked for meanwhile follows it. */
  async run(asked: boolean): Promise<void> {
    if (this.running) {
      if (!asked) return
      await this.running
    }
    this.running ??= this.all(asked).finally(() => {
      this.running = null
    })
    await this.running
  }

  private async all(asked: boolean) {
    this.bar?.setText(this.t.running)
    for (const connection of this.store.connections) {
      if (this.stopped) return
      const before = this.standing.get(connection.space)
      if (before?.held && !asked) continue
      const standing = await this.one(connection)
      this.standing.set(connection.space, standing)
      this.tell(connection, standing, before, asked)
      this.onStanding()
    }
    const wrong = [...this.standing.values()].find((s) => s.error)?.error
    this.bar?.setText(
      wrong ? wordError(this.t, wrong) : this.store.connections.length ? this.t.done : '',
    )
  }

  private async one(connection: Connection): Promise<Standing> {
    const local = new VaultFolder(this.app, connection.folder)
    this.local = local
    let saved = Date.now()
    try {
      const report = await sync(
        apiFor(connection.address, connection.key),
        local,
        this.store.state(connection.space),
        {
          ask: (side, count, of) =>
            new AskModal(this.app, this.t, connection, side, count, of).ask(),
          now: () => new Date(),
          word: this.t.word,
          catchUp: () => this.catchUp(),
          save: () => {
            if (Date.now() - saved < SAVE_MS) return
            saved = Date.now()
            this.store.saveState(connection.space)
          },
        },
      )
      return { report, held: report.waiting }
    } catch (error) {
      const code = error instanceof ApiError ? error.code : 'local'
      return {
        error: code,
        held: code === 'obsidian.key_invalid' || code === 'obsidian.space_closed',
      }
    } finally {
      this.local = undefined
      this.catchUp()
      this.store.saveState(connection.space)
    }
  }

  private tell(
    connection: Connection,
    now: Standing,
    before: Standing | undefined,
    asked: boolean,
  ) {
    const say = (text: string) => new Notice(`${connection.name}: ${text}`, 10_000)
    if (now.report?.conflicts.length) say(this.t.conflicts(now.report.conflicts))
    if (now.error && (asked || (now.held && now.error !== before?.error)))
      say(wordError(this.t, now.error))
    if (now.report?.waiting) say(this.t.waiting)
    else if (now.report && asked) say(this.t.summary(now.report))
  }

  // --- what happens in the vault -------------------------------------------------------

  private inside(path: string): boolean {
    return this.store.connections.some((c) => path === c.folder || path.startsWith(`${c.folder}/`))
  }

  private changed(file: TAbstractFile) {
    if (this.running || !this.inside(file.path)) return // a run's own writes, or looked at next
    this.soon()
  }

  private soon() {
    window.clearTimeout(this.rest)
    this.rest = window.setTimeout(() => void this.run(false), REST_MS)
  }

  private renamed(file: TAbstractFile, from: string) {
    if (this.local?.renaming.has(from)) return
    if (this.running) {
      this.renames.push([from, file.path])
      this.local?.follow(from, file.path)
    } else this.follow(from, file.path)
    if (this.inside(file.path) || this.inside(from)) this.soon()
  }

  /** Renames made while a run looked elsewhere. */
  private catchUp() {
    for (const [from, to] of this.renames.splice(0)) this.follow(from, to)
  }

  /** What both sides know as `from` lies at `to` now: moved, not deleted and new. */
  private follow(from: string, to: string) {
    const moved = (path: string) =>
      path === from ? to : path.startsWith(`${from}/`) ? to + path.slice(from.length) : path
    for (const connection of this.store.connections) {
      const folder = moved(connection.folder)
      if (folder !== connection.folder) {
        connection.folder = folder
        this.store.save()
        continue
      }
      const root = `${folder}/`
      const state = this.store.state(connection.space)
      let any = false
      for (const known of state.known) {
        const path = moved(root + known.at)
        if (path === root + known.at || !path.startsWith(root)) continue
        known.at = path.slice(root.length)
        any = true
      }
      if (any) this.store.saveState(connection.space)
    }
  }
}
