// What the final review of the whiteboards found (RC-1 to RC-8), each held by a test.
import { ReactFlowProvider } from '@xyflow/react'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { useSyncExternalStore } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Toaster } from '@/components/ui/toaster'
import { isLogoutHeld, runBeforeLogout } from '@/lib/beforeLogout'
import { noteSignedIn } from '@/lib/signedIn'
import { mockApi } from '@/test/api'
import { makeItem } from '@/test/boards'
import { BoardServer } from '@/test/boardServer'
import type { Stored } from './items'
import { Surface } from './Surface'
import { BoardSync } from './sync'
import { enter, syncFor } from './syncs'

const shown = (sync: BoardSync, id: string) => sync.snapshot().items.get(id)
function Board({ server, sync }: { server: BoardServer; sync: BoardSync }) {
  const snapshot = useSyncExternalStore(sync.subscribe, sync.snapshot)
  return (
    <ReactFlowProvider>
      <Surface sync={sync} extras={server} snapshot={snapshot} title="Ideen" canEdit />
      <Toaster />
    </ReactFlowProvider>
  )
}
async function open(items: Partial<Stored>[]) {
  const server = new BoardServer(...items)
  const sync = new BoardSync(server)
  await sync.pull()
  render(<Board server={server} sync={sync} />)
  return { server, sync }
}
const thing = (id: string) =>
  document.querySelector<HTMLElement>(`.react-flow__node[data-id="${id}"]`)!
const wait = (ms = 60) => act(() => new Promise<void>((done) => setTimeout(done, ms)))

describe('on the board', () => {
  beforeEach(() => vi.stubGlobal('DOMMatrixReadOnly', class { m22 = 1 })) // prettier-ignore

  it('A looking at another tab in the middle of a word is no conflict with herself', async () => {
    const { sync } = await open([{ id: 'n', text: '' }])
    act(() => thing('n').focus())
    fireEvent.keyDown(thing('n'), { key: 'Enter' })
    await wait()
    const field = screen.getByRole('textbox')
    fireEvent.change(field, { target: { value: 'Hallo ' } })
    act(() => {
      vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden')
      document.dispatchEvent(new Event('visibilitychange'))
    })
    vi.restoreAllMocks()
    await wait(1500)
    expect(shown(sync, 'n')?.text).toBe('Hallo')
    fireEvent.change(field, { target: { value: 'Hallo Welt' } })
    act(() => field.blur())
    await wait()
    expect(sync.snapshot().conflicts).toEqual([])
    expect(shown(sync, 'n')?.text).toBe('Hallo Welt')
  })

  it('G moving a frame takes the frame that lies in it along with its notes', async () => {
    const { sync } = await open([
      { id: 'outer', kind: 'frame', x: 0, y: 0, w: 1000, h: 1000 },
      { id: 'inner', kind: 'frame', x: 100, y: 100, w: 400, h: 400 },
      { id: 'n', x: 150, y: 150 },
    ])
    act(() => thing('outer').focus())
    fireEvent.keyDown(thing('outer'), { key: 'ArrowRight' })
    await wait()
    const dx = shown(sync, 'outer')!.x
    expect(dx).toBeGreaterThan(0)
    expect(shown(sync, 'n')!.x).toBe(150 + dx)
    expect(shown(sync, 'inner')!.x).toBe(100 + dx)
  })
})

describe('after she left the board', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    noteSignedIn(null)
    noteSignedIn('anna')
  })
  afterEach(() => vi.useRealTimers())
  const quiet = (ms = 5_000) => vi.advanceTimersByTimeAsync(ms)

  const conflictAfterLeaving = async (id: string) => {
    let row = makeItem({ id: 'a', text: 'Alt' })
    mockApi({
      [`GET /api/boards/${id}/items`]: () => ({
        items: [row],
        revision: row.revision,
        more: false,
      }),
      [`POST /api/boards/${id}/changes`]: {
        status: 409,
        body: { error: { code: 'board.item_conflict', message: '', trace_id: '0' } },
      },
    })
    const sync = syncFor(id)
    await sync.pull()
    const stuck = vi.fn()
    const leave = enter(id, sync, stuck)
    row = { ...row, text: 'Bens Worte', version: 2, revision: 2 } // not heard of yet
    const mine = sync.snapshot().items.get('a')!
    sync.write(mine, 'Annas lange Idee', 'Alt') // the blur of leaving
    leave()
    await quiet()
    return { sync, stuck }
  }

  it('B words that met another change after she left are told of', async () => {
    const { sync, stuck } = await conflictAfterLeaving('left')
    expect(sync.snapshot().conflicts).toHaveLength(1)
    expect(shown(sync, 'a')?.text).toBe('Bens Worte')
    expect(stuck).toHaveBeenCalled()
  })

  it('C a session that ended by itself: the same person back is told what is unsent', async () => {
    let status = 401
    mockApi({
      'GET /api/boards/ended/items': { items: [makeItem({ id: 'a' })], revision: 1, more: false },
      'POST /api/boards/ended/changes': () => {
        if (status === 401)
          return new Response('{"error":{"code":"auth.required","message":"","trace_id":"0"}}', {
            status: 401,
            headers: { 'Content-Type': 'application/json' },
          })
        return { items: [], revision: 2, more: false }
      },
    })
    const sync = syncFor('ended')
    await sync.pull()
    const stuck = vi.fn()
    const leave = enter('ended', sync, stuck)
    sync.edit([['a', { op: 'change', patch: { text: 'Idee' }, from: '' }]])
    await quiet(10)
    leave()
    noteSignedIn(null)
    status = 200
    noteSignedIn('anna')
    await quiet(60_000)
    const again = syncFor('ended')
    expect({
      told: stuck.mock.calls.length > 0,
      again: again === sync,
      text: again.snapshot().items.get('a')?.text,
    }).toEqual({ told: true, again: true, text: 'Idee' })
  })

  it('B2 signing out with such a conflict open is held once', async () => {
    const { sync, stuck } = await conflictAfterLeaving('out2')
    const closing = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(closing)
    const held = closing.defaultPrevented
    expect(held).toBe(true)
    await Promise.all([runBeforeLogout(), quiet()])
    stuck.mockClear()
    expect(isLogoutHeld()).toBe(true) // told once more where her words are
    expect(stuck).toHaveBeenCalledTimes(1)
    expect(sync.snapshot().conflicts).toHaveLength(1)
    expect(isLogoutHeld()).toBe(false) // the second time she means it
  })
})
