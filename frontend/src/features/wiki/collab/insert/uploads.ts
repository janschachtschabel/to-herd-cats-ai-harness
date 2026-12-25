/** The files on their way into one text, one after the other. The editor's "Fertig" and
 *  the question before leaving wait for them (review of the visual editor, I1): else the
 *  file is attached, the text never gets it, and nobody is told. */
export class Uploads {
  #open = 0
  #failed = false
  #queue: Promise<void> = Promise.resolve()

  /** Whether a file is still on its way. */
  get busy(): boolean {
    return this.#open > 0
  }

  /** Runs `work` once what was added before is through; it answers whether the file
   *  stands in the text now, and never throws. */
  add(work: () => Promise<boolean>): void {
    if (!this.busy) this.#failed = false
    this.#open += 1
    this.#queue = this.#queue.then(async () => {
      if (!(await work())) this.#failed = true
      this.#open -= 1
    })
  }

  /** Waits for the files on their way, at most `limit` ms: whether every one of them
   *  stands in the text. True where none was on its way (a refusal is told by then). */
  async settled(limit = Infinity): Promise<boolean> {
    if (!this.busy) return true
    let timer: ReturnType<typeof setTimeout> | undefined
    let over = false
    const late = new Promise<void>((resolve) => {
      if (limit === Infinity) return
      timer = setTimeout(() => {
        over = true
        resolve()
      }, limit)
    })
    // Another file may be added while waiting for these.
    while (this.busy && !over) await Promise.race([this.#queue, late])
    clearTimeout(timer)
    return !this.busy && !this.#failed
  }
}
