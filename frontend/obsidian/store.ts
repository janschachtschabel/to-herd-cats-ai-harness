/** What the plugin keeps: in the storage of this device alone, never in a file of the
 *  vault, which other devices or a cloud may copy (the key opens a space of the app). */

import type { App } from 'obsidian'
import { emptyState, type State } from './model'

export interface Connection {
  space: string // its id
  name: string
  address: string
  key: string
  folder: string
}

const CONNECTIONS = 'to-herd-cats-sync:connections'
const stateKey = (space: string) => `to-herd-cats-sync:state:${space}`

export class Store {
  private readonly app: App
  connections: Connection[]
  private readonly states = new Map<string, State>()

  constructor(app: App) {
    this.app = app
    this.connections = (app.loadLocalStorage(CONNECTIONS) as Connection[] | null) ?? []
  }

  state(space: string): State {
    let found = this.states.get(space)
    if (!found) {
      found = (this.app.loadLocalStorage(stateKey(space)) as State | null) ?? emptyState()
      this.states.set(space, found)
    }
    return found
  }

  saveState(space: string) {
    const state = this.states.get(space)
    if (!state || !this.connections.some((c) => c.space === space)) return
    try {
      this.app.saveLocalStorage(stateKey(space), state)
    } catch {
      // Full: after a restart both sides are compared by content, nothing is lost.
    }
  }

  save() {
    this.app.saveLocalStorage(CONNECTIONS, this.connections)
  }

  /** One connection per space: another key for the same space takes its place and goes on
   *  from what both sides held, unless the folder is another one. */
  put(connection: Connection) {
    const before = this.connections.find((c) => c.space === connection.space)
    if (before && before.folder !== connection.folder) this.forgetState(connection.space)
    this.connections = [...this.connections.filter((c) => c.space !== connection.space), connection]
    this.save()
  }

  drop(space: string) {
    this.connections = this.connections.filter((c) => c.space !== space)
    this.save()
    this.forgetState(space)
  }

  private forgetState(space: string) {
    this.states.delete(space)
    this.app.saveLocalStorage(stateKey(space), null)
  }
}
