// What the review of the whiteboard's interface found (RB-1 to RB-23), each held by a test.
import { ReactFlowProvider } from '@xyflow/react'
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useSyncExternalStore } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Toaster } from '@/components/ui/toaster'
import { ApiError } from '@/lib/api'
import { currentNotices } from '@/lib/notify'
import { noteSignedIn } from '@/lib/signedIn'
import { LostWords } from '../LostWords'
import { mockApi, makeMe } from '@/test/api'
import { makeItem } from '@/test/boards'
import { runBeforeLogout } from '@/lib/beforeLogout'
import { BoardServer } from '@/test/boardServer'
import * as geometry from './geometry'
import type { Stored } from './items'
import type { Edit } from './store'
import { Surface } from './Surface'
import { BoardSync } from './sync'
import { enter, syncFor } from './syncs'

const lost = new TypeError('Failed to fetch')
const IDA = { type: 'agent', id: 'ida', name: 'Ida' }
const move = (id: string, x: number): [string, Edit] => [id, { op: 'change', patch: { x } }]
const note = (id: string, text = ''): [string, Edit] => [
  id,
  { op: 'create', item: { id, kind: 'note', text } },
]
const shown = (sync: BoardSync, id: string) => sync.snapshot().items.get(id)
const text = (sync: BoardSync, id: string, value: string) =>
  sync.write(shown(sync, id)!, value, shown(sync, id)!.text)

function Board({ sync, canEdit }: { sync: BoardSync; canEdit: boolean }) {
  const snapshot = useSyncExternalStore(sync.subscribe, sync.snapshot)
  return (
    <ReactFlowProvider>
      <Surface sync={sync} snapshot={snapshot} title="Ideen" canEdit={canEdit} />
      <Toaster />
    </ReactFlowProvider>
  )
}
async function open(items: Partial<Stored>[], canEdit = true) {
  const server = new BoardServer(...items)
  const sync = new BoardSync(server)
  await sync.pull()
  render(<Board sync={sync} canEdit={canEdit} />)
  return { server, sync, user: userEvent.setup() }
}
const thing = (id: string) =>
  document.querySelector<HTMLElement>(`.react-flow__node[data-id="${id}"]`)!
const press = (id: string, key: string) => {
  act(() => thing(id).focus())
  fireEvent.keyDown(thing(id), { key })
}
const frames = () => act(() => new Promise<void>((done) => setTimeout(done, 60)))

afterEach(() => vi.useRealTimers())

describe('on the board', () => {
  beforeEach(() => vi.stubGlobal('DOMMatrixReadOnly', class { m22 = 1 })) // prettier-ignore

  it('B1 leaving an empty free text never deletes what somebody wrote in it meanwhile', async () => {
    const { server, sync } = await open([{ id: 'a', kind: 'text', text: '' }])
    press('a', 'Enter')
    server.other('a', { text: 'Bens Absatz' })
    await act(() => sync.pull())
    fireEvent.keyDown(screen.getByRole('textbox'), { key: 'Escape' })
    await act(() => new Promise((done) => setTimeout(done, 1200)))
    expect(server.rows.get('a')).toMatchObject({ text: 'Bens Absatz', deleted: false })
  })

  it('B1b clearing a free text somebody else rewrote: asked, and theirs is still there', async () => {
    const { server, sync, user } = await open([{ id: 'a', kind: 'text', text: 'alt' }])
    press('a', 'Enter')
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '' } })
    server.other('a', { text: 'Bens Absatz' })
    await act(() => sync.pull())
    fireEvent.keyDown(screen.getByRole('textbox'), { key: 'Escape' })
    await user.click(await screen.findByRole('button', { name: 'Den anderen behalten' }))
    await act(() => new Promise((done) => setTimeout(done, 1200)))
    expect(server.rows.get('a')).toMatchObject({ text: 'Bens Absatz', deleted: false })
  })

  it('B2 a conflict that opens under her typing is not answered by the next space', async () => {
    const { server, sync, user } = await open([
      { id: 'a', text: 'alt' },
      { id: 'b', x: 400 },
    ])
    server.other('a', { text: 'ihre' })
    press('b', 'Enter')
    act(() => sync.write(shown(sync, 'a')!, 'Meine lange Idee', 'alt'))
    await user.keyboard('zwei')
    expect(screen.queryByRole('dialog')).toBeNull() // not over what she is writing
    await user.keyboard(' drei{Escape}')
    await screen.findByRole('dialog')
    await user.keyboard(' {Enter}')
    expect(sync.snapshot().conflicts).toHaveLength(1)
  })

  it('B3 the board stays usable when the note she is writing on is deleted', async () => {
    const { server, sync } = await open([
      { id: 'a', text: 'x' },
      { id: 'b', x: 400, text: 'y' },
    ])
    press('a', 'Enter')
    server.other('a', { deleted: true })
    await act(() => sync.pull())
    press('b', ' ')
    expect(screen.queryByRole('toolbar', { name: 'Auswahl' })).not.toBeNull()
    expect(thing('b')).toHaveClass('draggable')
  })

  it('B4 undo brings back only what she deleted, not what somebody else did before', async () => {
    const { server, sync, user } = await open([{ id: 'a' }, { id: 'b', x: 300 }])
    press('a', ' ')
    press('b', ' ')
    server.other('b', { deleted: true })
    await act(() => sync.pull())
    press('a', 'Delete')
    await waitFor(() => expect(server.rows.get('a')?.deleted).toBe(true))
    await user.click(await screen.findByRole('button', { name: 'Rückgängig' }))
    await waitFor(() => expect(server.rows.get('a')?.deleted).toBe(false))
    expect(server.rows.get('b')?.deleted).toBe(true)
  })

  it('B5 the focus stays on the board after taking a suggestion by keyboard', async () => {
    const { user } = await open([{ id: 's', text: 'Eis', suggested: true, author: IDA }])
    act(() => within(thing('s')).getByRole('button', { name: 'Übernehmen' }).focus())
    await user.keyboard('{Enter}')
    await frames()
    expect(document.activeElement).not.toBe(document.body)
  })

  it('B5b the focus stays on the board when somebody deletes the focused note', async () => {
    const { server, sync } = await open([{ id: 'a' }, { id: 'b', x: 300 }])
    act(() => thing('a').focus())
    server.other('a', { deleted: true })
    await act(() => sync.pull())
    await frames()
    expect(document.activeElement).not.toBe(document.body)
  })

  it('B6 one changed note does not draw the others anew', async () => {
    const drawn = vi.spyOn(geometry, 'fontSize')
    const { server, sync } = await open(
      Array.from({ length: 50 }, (_, i) => ({ id: `n${i}`, x: i * 220, text: `t${i}` })),
    )
    await frames()
    drawn.mockClear()
    server.other('n0', { text: 'neu' })
    await act(() => sync.pull())
    expect(new Set(drawn.mock.calls.map(([t]) => t)).size).toBeLessThan(5)
  })

  it('B7 what is selected is told to a screen reader', async () => {
    await open([{ id: 'a', text: 'Eis' }])
    const told = () =>
      ['aria-label', 'aria-selected', 'aria-pressed', 'aria-current', 'aria-description']
        .map((name) => thing('a').getAttribute(name))
        .join('|')
    const before = told()
    press('a', ' ')
    expect(told()).not.toBe(before)
  })

  it('B8 an undo while offline is not said to be refused though it will happen', async () => {
    const { server, sync, user } = await open([{ id: 'a', text: 'Eis' }])
    server.fail = [{ error: lost }]
    press('a', 'Delete')
    await waitFor(() => expect(sync.snapshot().problem?.waiting).toBe(true))
    await user.click(await screen.findByRole('button', { name: 'Rückgängig' }))
    await frames()
    const tones = currentNotices().map((n) => `${n.tone}: ${n.text}`)
    expect(tones.filter((n) => n.startsWith('error'))).toEqual([])
  })
})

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

  it('S10 a wait for the write limit is not called a lost connection', async () => {
    vi.useRealTimers()
    vi.stubGlobal('DOMMatrixReadOnly', class { m22 = 1 }) // prettier-ignore
    const { server } = await open([{ id: 'a' }])
    server.fail = [{ error: new ApiError('rate.limited', 429) }]
    press('a', 'ArrowDown')
    expect(await screen.findByRole('status')).not.toHaveTextContent('Keine Verbindung')
  })
})

describe('sizes by the keyboard', () => {
  beforeEach(() => vi.stubGlobal('DOMMatrixReadOnly', class { m22 = 1 })) // prettier-ignore

  it('Ctrl and an arrow make a thing larger or smaller, never too small to hold', async () => {
    const { sync } = await open([{ id: 'a', w: 200, h: 60 }])
    act(() => thing('a').focus())
    fireEvent.keyDown(thing('a'), { key: 'ArrowRight', ctrlKey: true })
    expect(shown(sync, 'a')).toMatchObject({ x: 0, w: 210, h: 60 })
    fireEvent.keyDown(thing('a'), { key: 'ArrowUp', ctrlKey: true, shiftKey: true })
    expect(shown(sync, 'a')).toMatchObject({ y: 0, w: 210, h: 40 })
  })
})
