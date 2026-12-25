/** Obsidian in memory, as much of it as the plugin uses: for its tests and for the
 *  browser suite, which runs the built plugin against the real app (`e2e/tests`). */

const enc = new TextEncoder()
const dec = new TextDecoder()
const parentOf = (path) => (path.includes('/') ? path.slice(0, path.lastIndexOf('/')) : '')
const nameOf = (path) => path.slice(path.lastIndexOf('/') + 1)

class Events {
  handlers = {}
  on(name, call) {
    ;(this.handlers[name] ??= []).push(call)
    return { name, call }
  }
  trigger(name, ...args) {
    for (const call of this.handlers[name] ?? []) call(...args)
  }
}

export class TAbstractFile {
  constructor(vault, path) {
    this.vault = vault
    this.path = path
  }
  get name() {
    return nameOf(this.path)
  }
  get parent() {
    return this.path === '/' ? null : this.vault.getFolderByPath(parentOf(this.path) || '/')
  }
}
export class TFile extends TAbstractFile {
  bytes = new Uint8Array()
  stat = { ctime: 0, mtime: 0, size: 0 }
}
export class TFolder extends TAbstractFile {
  get children() {
    const mine = this.path === '/' ? '' : this.path
    return [...this.vault.all.values()].filter((f) => f !== this && parentOf(f.path) === mine)
  }
}

export class Vault extends Events {
  all = new Map([['/', new TFolder(this, '/')]])
  trashed = []
  now = 1
  getFileByPath(path) {
    const found = this.all.get(path)
    return found instanceof TFile ? found : null
  }
  getFolderByPath(path) {
    const found = this.all.get(path)
    return found instanceof TFolder ? found : null
  }
  getAbstractFileByPath(path) {
    return this.all.get(path) ?? null
  }
  async createFolder(path) {
    if (this.all.has(path)) throw new Error('Folder already exists.')
    if (parentOf(path) && !this.all.has(parentOf(path))) await this.createFolder(parentOf(path))
    const folder = new TFolder(this, path)
    this.all.set(path, folder)
    this.trigger('create', folder)
    return folder
  }
  async createBinary(path, data) {
    if (this.all.has(path)) throw new Error('File already exists.')
    if (parentOf(path) && !this.all.has(parentOf(path))) throw new Error('ENOENT')
    const file = new TFile(this, path)
    this.all.set(path, file)
    this.fill(file, data)
    this.trigger('create', file)
    return file
  }
  create(path, text) {
    return this.createBinary(path, enc.encode(text).buffer)
  }
  fill(file, data) {
    file.bytes = new Uint8Array(data.slice(0))
    file.stat = { ctime: 0, mtime: this.now++, size: file.bytes.length }
  }
  async modifyBinary(file, data) {
    this.fill(file, data)
    this.trigger('modify', file)
  }
  modify(file, text) {
    return this.modifyBinary(file, enc.encode(text).buffer)
  }
  async process(file, change) {
    const text = change(dec.decode(file.bytes))
    await this.modify(file, text)
    return text
  }
  async readBinary(file) {
    return file.bytes.slice().buffer
  }
  async read(file) {
    return dec.decode(file.bytes)
  }
  async delete(file) {
    const inside = [...this.all.values()].filter((f) => f.path.startsWith(`${file.path}/`))
    for (const gone of [...inside, file]) {
      this.all.delete(gone.path)
      this.trigger('delete', gone)
    }
  }
  async rename(file, path) {
    if (this.all.has(path)) throw new Error('Destination file already exists!')
    const from = file.path
    const moved = [...this.all.values()].filter((f) => f === file || f.path.startsWith(`${from}/`))
    for (const f of moved) {
      const old = f.path
      this.all.delete(old)
      f.path = path + old.slice(from.length)
      this.all.set(f.path, f)
    }
    for (const f of moved) this.trigger('rename', f, from + f.path.slice(path.length))
  }
}

export class App {
  vault = new Vault()
  store = new Map()
  workspace = { onLayoutReady: (call) => call() }
  fileManager = {
    renameFile: (file, path) => this.vault.rename(file, path),
    trashFile: async (file) => {
      this.vault.trashed.push(file.path)
      await this.vault.delete(file)
    },
  }
  loadLocalStorage(key) {
    return this.store.has(key) ? JSON.parse(this.store.get(key)) : null
  }
  saveLocalStorage(key, data) {
    if (data === null) this.store.delete(key)
    else this.store.set(key, JSON.stringify(data))
  }
}

export class Plugin {
  commands = []
  cleanups = []
  constructor(app, manifest) {
    this.app = app
    this.manifest = manifest
  }
  addCommand(command) {
    this.commands.push(command)
    return command
  }
  addRibbonIcon() {}
  addStatusBarItem() {
    return {
      text: '',
      setText(text) {
        this.text = text
      },
    }
  }
  addSettingTab(tab) {
    this.tab = tab
  }
  registerEvent() {}
  registerInterval(id) {
    this.cleanups.push(() => clearInterval(id))
    return id
  }
  register(call) {
    this.cleanups.push(call)
  }
  unload() {
    for (const call of this.cleanups) call()
    this.onunload?.()
  }
}
export class PluginSettingTab {
  constructor(app) {
    this.app = app
  }
}
export class Modal {
  constructor(app) {
    this.app = app
  }
  open() {}
  close() {
    this.onClose?.()
  }
}
export class Setting {}
export class Notice {
  static shown = []
  constructor(text) {
    Notice.shown.push(text)
  }
}
export const getLanguage = () => 'de'
export const normalizePath = (path) =>
  path
    .replace(/\\/g, '/')
    .replace(/\/+/g, '/')
    .replace(/^\/|\/$/g, '')
    .normalize('NFC') || '/'

/** As `requestUrl` with `throw: false`: any status is an answer. */
export async function requestUrl({ url, method, headers, body }) {
  const answer = await fetch(url, { method, headers, body })
  const arrayBuffer = await answer.arrayBuffer()
  return {
    status: answer.status,
    headers: Object.fromEntries(answer.headers),
    arrayBuffer,
    text: dec.decode(arrayBuffer),
  }
}
