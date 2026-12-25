/** The app's vault API (`backend/app/modules/obsidian/vault_router.py`) with one
 *  connection's key. `send` is Obsidian's `requestUrl`, a stand-in in tests. */

import {
  ApiError,
  type Data,
  type Entry,
  type Kind,
  type Ref,
  type Remote,
  type VaultInfo,
} from './model'

export interface Request {
  url: string
  method: string
  headers: Record<string, string>
  body?: string | ArrayBuffer
}

export interface Answer {
  status: number
  headers: Record<string, string>
  text: string
  bytes: ArrayBuffer
}

export type Send = (request: Request) => Promise<Answer>

const PAGE = 100
const WAITS = 10
const LISTINGS = 5

const pathOf = (kind: Kind, id = '') => (kind === 'note' ? '/notes' : '/files') + (id && `/${id}`)

export class Api implements Remote {
  private readonly base: string
  private readonly key: string
  private readonly send: Send
  private readonly wait: (ms: number) => Promise<void>

  constructor(
    address: string,
    key: string,
    send: Send,
    wait = (ms: number) => new Promise<void>((done) => window.setTimeout(done, ms)),
  ) {
    this.base = `${address.replace(/\/+$/, '')}/api/obsidian/vault`
    this.key = key
    this.send = send
    this.wait = wait
  }

  async vault(): Promise<VaultInfo> {
    const found = await this.json<VaultInfo>('GET', '')
    if (typeof found.state !== 'string' || !found.space) throw new ApiError(0, 'not_the_app')
    return found
  }

  async entries(): Promise<{ items: Entry[]; state: string }> {
    for (let attempt = 0; attempt < LISTINGS; attempt += 1) {
      const found = await this.listing()
      if (found) return found
    }
    throw new ApiError(0, 'unsettled')
  }

  /** Null when somebody changed the space between two pages. */
  private async listing(): Promise<{ items: Entry[]; state: string } | null> {
    const items: Entry[] = []
    let state: string | null = null
    let cursor: string | null = null
    do {
      const query = new URLSearchParams({ limit: String(PAGE), ...(cursor && { cursor }) })
      const page: { items: Entry[]; next_cursor: string | null; state: string } = await this.json(
        'GET',
        `/entries?${query}`,
      )
      if (!Array.isArray(page.items) || typeof page.state !== 'string') {
        throw new ApiError(0, 'not_the_app')
      }
      if (state !== null && page.state !== state) return null
      state = page.state
      items.push(...page.items)
      cursor = page.next_cursor
    } while (cursor)
    return { items, state }
  }

  async read(entry: Entry): Promise<{ entry: Entry; data: Data }> {
    if (entry.kind === 'file') {
      return { entry, data: (await this.ask('GET', pathOf('file', entry.id))).bytes }
    }
    const read = await this.json<{ entry: Entry; text: string }>('GET', pathOf('note', entry.id))
    if (typeof read.text !== 'string') throw new ApiError(0, 'not_the_app')
    return { entry: read.entry, data: read.text }
  }

  write(kind: Kind, path: string, data: Data, at?: Ref): Promise<Entry> {
    if (typeof data === 'string') {
      return this.json('PUT', pathOf(kind), JSON.stringify({ path, text: data, ...at }))
    }
    const query = new URLSearchParams({ path })
    if (at) {
      query.set('id', at.id)
      query.set('version', String(at.version))
    }
    return this.json('PUT', `${pathOf(kind)}?${query}`, data)
  }

  async same(at: Ref, text: string): Promise<boolean> {
    const body = JSON.stringify({ text, version: at.version })
    const path = `${pathOf('note', at.id)}/compare`
    return (await this.json<{ same: boolean }>('POST', path, body)).same === true
  }

  move(kind: Kind, at: Ref, path: string): Promise<Entry> {
    const body = JSON.stringify({ path, version: at.version })
    return this.json('POST', `${pathOf(kind, at.id)}/move`, body)
  }

  async remove(kind: Kind, at: Ref): Promise<void> {
    await this.ask('DELETE', `${pathOf(kind, at.id)}?version=${at.version}`)
  }

  private async json<T>(method: string, path: string, body?: Data): Promise<T> {
    const answer = await this.ask(method, path, body)
    try {
      return JSON.parse(answer.text) as T
    } catch {
      throw new ApiError(0, 'not_the_app') // a sign-in page of the network, a proxy's note
    }
  }

  private async ask(method: string, path: string, body?: Data): Promise<Answer> {
    const type = typeof body === 'string' ? 'application/json' : 'application/octet-stream'
    const request: Request = {
      url: this.base + path,
      method,
      headers: {
        Authorization: `Bearer ${this.key}`,
        'X-Requested-With': 'herd',
        ...(body !== undefined && { 'Content-Type': type }),
      },
      ...(body !== undefined && { body }),
    }
    for (let attempt = 0; ; attempt += 1) {
      let answer: Answer
      try {
        answer = await this.send(request)
      } catch {
        throw new ApiError(0, 'offline')
      }
      if (answer.status >= 200 && answer.status < 300) return answer
      if (answer.status !== 429 || attempt >= WAITS) {
        throw new ApiError(answer.status, codeOf(answer))
      }
      const seconds = Number(headerOf(answer, 'retry-after')) || 5
      await this.wait(Math.min(seconds, 60) * 1000)
    }
  }
}

function headerOf(answer: Answer, name: string): string | undefined {
  return Object.entries(answer.headers).find(([key]) => key.toLowerCase() === name)?.[1]
}

function codeOf(answer: Answer): string {
  try {
    const { error } = JSON.parse(answer.text) as { error?: { code?: unknown } }
    if (typeof error?.code === 'string') return error.code
  } catch {
    // no answer of the app
  }
  return `http_${answer.status}`
}
