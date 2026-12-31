// What the review of the whiteboard found where edits are kept and sent (RB-1 to RB-23).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { noteSignedIn } from '@/lib/signedIn'
import { runBeforeLogout } from '@/lib/beforeLogout'
import { mockApi, makeMe } from '@/test/api'
import { makeItem } from '@/test/boards'
import { BoardServer } from '@/test/boardServer'
import { LostWords } from '../LostWords'
import type { Edit } from './store'
import { BoardSync } from './sync'
import { enter, syncFor } from './syncs'

const lost = new TypeError('Failed to fetch')
const move = (id: string, x: number): [string, Edit] => [id, { op: 'change', patch: { x } }]
const note = (id: string, text = ''): [string, Edit] => [
  id,
  { op: 'create', item: { id, kind: 'note', text } },
]
const shown = (sync: BoardSync, id: string) => sync.snapshot().items.get(id)
const text = (sync: BoardSync, id: string, value: string) =>
  sync.write(shown(sync, id)!, value, shown(sync, id)!.text)

afterEach(() => vi.useRealTimers())

describe('what is sent', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    noteSignedIn(null)
  })
  const start = async (server: BoardServer) => {
    const sync = new BoardSync(server)
    await sync.pull()
    return sync
  }
  const quiet = (ms = 5_000) => vi.advanceTimersByTimeAsync(ms)

  it('S1 after a long time offline a conflict is still settled by itself', async () => {
    const server = new BoardServer({ id: 'a' })
    const sync = await start(server)
    server.fail = Array.from({ length: 6 }, () => ({ error: lost }))
    sync.edit([move('a', 10)])
    await quiet(1_000)
    server.other('a', { color: 'green' })
    await quiet(200_000)
    expect(sync.snapshot().problem).toBeNull()
    expect(server.rows.get('a')?.x).toBe(10)
  })

  it('S2 discarded changes are never sent afterwards', async () => {
    noteSignedIn('anna')
    const server = new BoardServer({ id: 'a' }, { id: 'b' })
    const sync = await start(server)
    server.fail = [{ error: lost }]
    sync.edit([move('a', 99)])
    await quiet(100)
    noteSignedIn(null) // her session ended
    await quiet(10_000)
    noteSignedIn('anna')
    expect(sync.snapshot().problem?.waiting).toBe(false)
    sync.discard()
    expect.soft(sync.snapshot().unsaved).toBe(false)
    expect.soft(shown(sync, 'a')?.x).toBe(0)
    sync.retry()
    sync.edit([move('b', 1)])
    await quiet()
    expect(server.rows.get('a')?.x).toBe(0)
  })

  it('S3 a note made, deleted while its request is refused, comes back by undo', async () => {
    const server = new BoardServer({ id: 'a' })
    const sync = await start(server)
    server.other('a', { x: 7 })
    sync.edit([move('a', 1), note('n', 'Lange Idee')])
    const change = server.change
    let go = () => {}
    server.change = async (c) => {
      await new Promise<void>((done) => (go = done))
      return change(c)
    }
    await quiet(1)
    const undo = sync.remove(['n'])
    server.change = change
    go()
    await quiet()
    await undo()
    await quiet()
    expect(server.rows.get('n')?.text).toBe('Lange Idee')
  })

  it('S4 words with an invisible direction mark are known as her own while she writes on', async () => {
    const server = new BoardServer({ id: 'a' })
    const change = server.change
    let go = () => {}
    server.change = async (c) => {
      await new Promise<void>((done) => (go = done))
      for (const i of c.update ?? []) if (i.text) i.text = i.text.replace(/[\u202a-\u202e]/g, '')
      return change(c)
    }
    const sync = await start(server)
    text(sync, 'a', '\u202a+49 30 1234\u202c')
    await quiet(1)
    text(sync, 'a', '\u202a+49 30 1234\u202c Anna')
    go()
    await quiet()
    go()
    await quiet()
    expect(sync.snapshot().conflicts).toEqual([])
  })

  it('S5 what is tried again by itself asks first who is signed in', async () => {
    vi.useRealTimers()
    noteSignedIn(null)
    noteSignedIn('anna')
    const ben = makeMe([])
    ben.user.id = 'ben'
    mockApi({ 'GET /api/auth/me': ben }) // Ben signed in in another tab
    const server = new BoardServer({ id: 'a' })
    const sync = new BoardSync(server)
    await sync.pull()
    server.fail = [{ error: lost }]
    sync.edit([move('a', 10)])
    await new Promise((done) => setTimeout(done, 3_000))
    expect(server.requests).toHaveLength(1)
  })

  it('S6 "try again" never sends the edits of the person before', async () => {
    noteSignedIn(null)
    noteSignedIn('anna')
    const server = new BoardServer({ id: 'a' })
    const sync = await start(server)
    server.fail = [{ error: lost }]
    sync.edit([move('a', 10)])
    await quiet(100)
    noteSignedIn('ben')
    await quiet(10_000)
    sync.retry()
    await quiet()
    expect(server.requests).toHaveLength(1)
  })

  it('S7 words for a board that is gone do not hold the tab for good', async () => {
    noteSignedIn(null)
    noteSignedIn('anna')
    mockApi({
      'GET /api/boards/gone/items': { items: [], revision: 0, more: false },
      'POST /api/boards/gone/changes': {
        status: 404,
        body: { error: { code: 'board.not_found', message: '', trace_id: '0' } },
      },
    })
    const sync = syncFor('gone')
    await sync.pull()
    const stuck = vi.fn()
    const leave = enter('gone', sync, stuck)
    sync.edit([note('n', 'Meine Idee')])
    await quiet()
    expect(sync.snapshot().problem?.error).toMatchObject({ code: 'board.not_found' })
    // Nobody else would see it: she is told, once.
    leave()
    await quiet()
    expect(stuck).toHaveBeenCalledTimes(1)
    // The page in the board's place shows her words; having seen them she leaves.
    const { unmount } = render(<LostWords boardId="gone" />)
    expect(screen.getByRole('textbox')).toHaveValue('Meine Idee')
    unmount()
    await quiet()
    const closing = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(closing)
    expect(closing.defaultPrevented).toBe(false)
  })

  it('S11 signing out waits for a move of a second ago, as for the live editor', async () => {
    noteSignedIn(null)
    noteSignedIn('anna')
    const api = mockApi({
      'GET /api/boards/out/items': { items: [makeItem({ id: 'a' })], revision: 1, more: false },
      'POST /api/boards/out/changes': { items: [], revision: 2, more: false },
    })
    const sync = syncFor('out')
    await sync.pull()
    const leave = enter('out', sync, () => undefined)
    sync.edit([move('a', 10)])
    await quiet(1)
    sync.edit([move('a', 20)]) // waits for its second
    await runBeforeLogout() // what `useLogout` does before it ends the session
    const sent = api.find('POST', '/api/boards/out/changes').length
    leave()
    expect(sent).toBe(2)
  })

  it('S8 a refused connection label becomes a note near the connection', async () => {
    const server = new BoardServer(
      { id: 'a', x: 5000, y: 5000 },
      { id: 'b', x: 5600, y: 5000 },
      { id: 'c', kind: 'connection', source_id: 'a', target_id: 'b' },
    )
    const sync = await start(server)
    const line = shown(sync, 'c')!
    server.other('c', { deleted: true })
    await sync.pull()
    sync.write(line, 'führt zu', '')
    expect(sync.snapshot().conflicts[0]?.at.x).toBeGreaterThan(1000)
  })

  it('S9 undoing a deleted connection whose end is gone meanwhile is not said to have worked', async () => {
    const server = new BoardServer(
      { id: 'a' },
      { id: 'b' },
      { id: 'c', kind: 'connection', source_id: 'a', target_id: 'b' },
    )
    const sync = await start(server)
    const told: string[] = []
    sync.tell = (what) => told.push(what)
    const undo = sync.remove(['c'])
    await quiet()
    server.other('b', { deleted: true })
    const change = server.change
    // `items.py` restore: "one whose other end is gone meanwhile stays away", no refusal.
    server.change = async (c) =>
      c.restore?.includes('c') ? { items: [], revision: server.revision, more: false } : change(c)
    const said = await undo().then(
      () => 'back',
      () => 'refused',
    )
    expect(said === 'back' && told.length === 0 && !shown(sync, 'c')).toBe(false)
  })
})
