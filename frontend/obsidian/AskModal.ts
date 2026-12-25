import { Modal, Setting, type App } from 'obsidian'
import type { Answer, Side } from './model'
import type { Connection } from './store'
import type { Texts } from './texts'

/** Before many deletions; closed without an answer nothing is deleted. */
export class AskModal extends Modal {
  private answer: Answer = 'later'
  private done: (answer: Answer) => void = () => {}

  constructor(app: App, t: Texts, connection: Connection, side: Side, count: number, of: number) {
    super(app)
    this.onOpen = () => {
      this.titleEl.setText(`${connection.name}: ${t.manyTitle}`)
      this.contentEl.createEl('p', { text: t.many(side, count, of) })
      const give = (answer: Answer) => () => {
        this.answer = answer
        this.close()
      }
      new Setting(this.contentEl)
        .addButton((b) => b.setButtonText(t.later).onClick(give('later')))
        .addButton((b) => b.setButtonText(t.restore).setCta().onClick(give('restore')))
        .addButton((b) => b.setButtonText(t.delete).setWarning().onClick(give('delete')))
    }
  }

  override onClose() {
    this.contentEl?.empty()
    this.done(this.answer)
  }

  ask(): Promise<Answer> {
    return new Promise((done) => {
      this.done = done
      this.open()
    })
  }
}
