// What the review of the whiteboard's interface found (RB-1 to RB-23), each held by a test.
import { ReactFlowProvider } from '@xyflow/react'
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useSyncExternalStore } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { Toaster } from '@/components/ui/toaster'
import { ApiError } from '@/lib/api'
import { currentNotices } from '@/lib/notify'
import { BoardServer } from '@/test/boardServer'
import * as geometry from './geometry'
import type { Stored } from './items'
import { Surface } from './Surface'
import { BoardSync } from './sync'

const lost = new TypeError('Failed to fetch')
const IDA = { type: 'agent', id: 'ida', name: 'Ida' }
const shown = (sync: BoardSync, id: string) => sync.snapshot().items.get(id)

function Board({
  server,
  sync,
  canEdit,
}: {
  server: BoardServer
  sync: BoardSync
  canEdit: boolean
}) {
  const snapshot = useSyncExternalStore(sync.subscribe, sync.snapshot)
  return (
    <ReactFlowProvider>
      <Surface sync={sync} extras={server} snapshot={snapshot} title="Ideen" canEdit={canEdit} />
      <Toaster />
    </ReactFlowProvider>
  )
}
async function open(items: Partial<Stored>[], canEdit = true) {
  const server = new BoardServer(...items)
  const sync = new BoardSync(server)
  await sync.pull()
  render(<Board server={server} sync={sync} canEdit={canEdit} />)
  return { server, sync, user: userEvent.setup() }
}
const thing = (id: string) =>
  document.querySelector<HTMLElement>(`.react-flow__node[data-id="${id}"]`)!
const press = (id: string, key: string) => {
  act(() => thing(id).focus())
  fireEvent.keyDown(thing(id), { key })
}
const frames = () => act(() => new Promise<void>((done) => setTimeout(done, 60)))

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

  it('S10 a wait for the write limit is not called a lost connection', async () => {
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
