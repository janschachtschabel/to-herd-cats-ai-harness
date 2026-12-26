import { Notice, PluginSettingTab, Setting } from 'obsidian'
import { connect } from './connect'
import type HerdSync from './main'
import { ApiError } from './model'
import { apiFor } from './request'
import type { Connection } from './store'
import { wordError } from './texts'

export class SettingsTab extends PluginSettingTab {
  private readonly plugin: HerdSync
  private typed = { address: '', key: '', folder: '' }

  constructor(plugin: HerdSync) {
    super(plugin.app, plugin)
    this.plugin = plugin
  }

  override display() {
    const { t, store } = this.plugin
    const list = this.containerEl
    list.empty()
    list.createEl('p', { text: t.intro })
    if (store.connections.length) {
      new Setting(list)
        .setName(t.connected)
        .setHeading()
        .addButton((b) => b.setButtonText(t.syncNow).onClick(() => void this.plugin.now()))
      const rows = list.createDiv()
      const draw = () => {
        rows.empty()
        for (const connection of store.connections) this.row(rows, connection)
      }
      this.plugin.onStanding = draw // the form below keeps what is typed
      draw()
    }
    this.form(list)
  }

  override hide() {
    this.plugin.onStanding = () => {}
    this.typed.key = ''
  }

  private row(list: HTMLElement, connection: Connection) {
    const { t, store, standing } = this.plugin
    const now = standing.get(connection.space)
    const row = new Setting(list).setName(`${connection.name} · ${connection.folder}`)
    const lines = [connection.address]
    if (now?.error) lines.push(wordError(t, now.error))
    if (now?.report) {
      const { report } = now
      lines.push(report.waiting ? t.waiting : t.summary(report))
      if (report.failed.length) lines.push(t.failed(report.failed))
      if (report.readOnly.length) lines.push(t.readOnly(report.readOnly.length))
      if (report.refused.length) lines.push(`${t.refused(report.refused.length)}:`)
      for (const { path, code } of report.refused) lines.push(`${path}: ${wordError(t, code)}`)
    }
    for (const line of lines) row.descEl.createDiv({ text: line })
    row.addButton((b) =>
      b
        .setButtonText(t.disconnect)
        .setTooltip(t.disconnectHint)
        .onClick(() => {
          store.drop(connection.space)
          standing.delete(connection.space)
          this.display()
        }),
    )
  }

  private form(list: HTMLElement) {
    const { t } = this.plugin
    const typed = this.typed
    new Setting(list).setName(t.add).setHeading()
    new Setting(list)
      .setName(t.address)
      .setDesc(t.addressHint)
      .addText((text) => text.setValue(typed.address).onChange((v) => (typed.address = v)))
    new Setting(list)
      .setName(t.key)
      .setDesc(t.keyHint)
      .addText((text) => {
        text.inputEl.type = 'password'
        text.inputEl.autocomplete = 'off'
        text.setValue(typed.key).onChange((v) => (typed.key = v))
      })
    new Setting(list)
      .setName(t.folder)
      .setDesc(t.folderHint)
      .addText((text) => text.setValue(typed.folder).onChange((v) => (typed.folder = v)))
    new Setting(list).addButton((b) =>
      b
        .setButtonText(t.connect)
        .setCta()
        .onClick(async () => {
          b.setDisabled(true)
          await this.connect()
          b.setDisabled(false)
        }),
    )
  }

  private async connect() {
    const { t, store } = this.plugin
    try {
      const made = await connect(store, apiFor, this.typed)
      if (typeof made === 'string') {
        new Notice(t[made])
        return
      }
      if (made.connection.address.startsWith('http:')) new Notice(t.insecure, 10_000)
      if (!made.canWrite) new Notice(t.readOnlySpace, 10_000)
      this.plugin.standing.delete(made.connection.space)
      this.typed = { address: made.connection.address, key: '', folder: '' }
      this.display()
      void this.plugin.now()
    } catch (error) {
      new Notice(wordError(t, error instanceof ApiError ? error.code : 'local'))
    }
  }
}
