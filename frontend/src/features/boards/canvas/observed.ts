/** Something several parts of the page look at, told of each change. */
export class Observed {
  private readonly listeners = new Set<() => void>()

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => void this.listeners.delete(listener)
  }

  /** How many look at it now. */
  watchers = () => this.listeners.size

  protected told() {
    for (const listener of this.listeners) listener()
  }
}
