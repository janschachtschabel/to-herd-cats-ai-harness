import { ReactFlowProvider } from '@xyflow/react'
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useSyncExternalStore } from 'react'
import { beforeEach, expect, it, vi } from 'vitest'
import { Toaster } from '@/components/ui/toaster'
import { ApiError } from '@/lib/api'
import { BoardServer } from '@/test/boardServer'
import type { Stored } from './items'
import { Surface } from './Surface'
import { BoardSync } from './sync'

// The canvas reads its zoom from a matrix, which jsdom lacks.
beforeEach(() => vi.stubGlobal('DOMMatrixReadOnly', class { m22 = 1 })) // prettier-ignore

const IDA = { type: 'agent', id: 'ida', name: 'Ida' }
const line = { id: 'l', kind: 'connection', source_id: 'a', target_id: 's' } as const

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
const thing = (id: string) => document.querySelector<HTMLElement>(`.react-flow__node[data-id="${id}"]`)! // prettier-ignore
const press = (id: string, key: string) => {
  act(() => thing(id).focus())
  fireEvent.keyDown(thing(id), { key })
}

it('a taken suggestion takes its connection along', async () => {
  const { server, user } = await open([
    { id: 'a', text: 'Eis' },
    { id: 's', text: 'Waffeln', x: 300, suggested: true, author: IDA },
    { ...line, suggested: true, author: IDA },
  ])
  expect(thing('s')).toHaveTextContent('Vorschlag von Ida')
  await user.click(within(thing('s')).getByRole('button', { name: 'Übernehmen' }))
  await waitFor(() => expect(server.rows.get('l')?.suggested).toBe(false))
  expect(server.rows.get('s')?.suggested).toBe(false)
  expect(thing('s')).not.toHaveTextContent('Vorschlag')
})

it('a declined suggestion comes back by the notice', async () => {
  const { server, user } = await open([{ id: 's', text: 'Waffeln', suggested: true, author: IDA }])
  await user.click(within(thing('s')).getByRole('button', { name: 'Ablehnen' }))
  await waitFor(() => expect(server.rows.get('s')?.deleted).toBe(true))
  await user.click(await screen.findByRole('button', { name: 'Rückgängig' }))
  await waitFor(() => expect(server.rows.get('s')?.deleted).toBe(false))
})

it('the keys on one of several selected things apply to all of them', async () => {
  const { server } = await open([{ id: 'a' }, { id: 'b', x: 300 }, { id: 'c', x: 600 }])
  press('a', ' ')
  press('b', ' ')
  press('b', 'ArrowDown')
  await waitFor(() => expect(server.rows.get('a')?.y).toBe(10))
  expect(['a', 'b', 'c'].map((id) => server.rows.get(id)!.y)).toEqual([10, 10, 0])
  press('b', 'Delete')
  await waitFor(() => expect(server.rows.get('a')?.deleted).toBe(true))
  expect(server.rows.get('c')?.deleted).toBe(false)
  press('c', 'Delete')
  // It waits its second after the request before.
  await waitFor(() => expect(server.rows.get('c')?.deleted).toBe(true), { timeout: 3_000 })
})

it('a reader selects, and no key or double click changes anything', async () => {
  const { server } = await open([{ id: 'a', text: 'Eis', suggested: true, author: IDA }], false)
  press('a', ' ')
  expect(screen.getByText('von Ida')).toBeVisible()
  for (const key of ['Enter', 'F2', 'Delete', 'ArrowDown']) press('a', key)
  fireEvent.doubleClick(thing('a'))
  expect(screen.queryByRole('textbox')).toBeNull()
  expect(screen.queryByRole('button', { name: /Notiz|Übernehmen|Löschen|Grün/ })).toBeNull()
  expect(server.requests).toEqual([])
})

it('refused changes are said, and can be given up', async () => {
  const { server, sync, user } = await open([{ id: 'a', text: 'Eis' }])
  server.fail.push({ error: new ApiError('permission.denied', 403) })
  press('a', 'ArrowRight')
  expect(await screen.findByRole('alert')).toHaveTextContent('nicht gespeichert')
  await user.click(screen.getByRole('button', { name: 'Änderungen verwerfen' }))
  await waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
  expect(sync.snapshot().items.get('a')?.x).toBe(0)
})

it('says what was suggested out of view, and goes there', async () => {
  const sizes = (['offsetWidth', 'offsetHeight'] as const).map((side) =>
    vi.spyOn(HTMLElement.prototype, side, 'get').mockReturnValue(600),
  )
  const suggested = { suggested: true, author: IDA }
  const { server, sync, user } = await open(
    [{ id: 'a' }, { id: 's', x: 300, ...suggested }, { id: 'u', ...suggested }, { id: 'p' }],
    false,
  )
  const button = () => screen.queryByRole('button', { name: /Vorschl/ })
  await waitFor(() => expect(thing('s')).toBeVisible())
  // jsdom measures nothing, so the first view is laid out with the first change only.
  server.other('a', { text: 'Eis' })
  await act(() => sync.pull())
  expect(button()).toBeNull()
  for (const id of ['s', 'u', 'p']) server.other(id, { x: 9_000 })
  await act(() => sync.pull())
  expect(button()).toHaveTextContent('2 Vorschläge ansehen')
  await user.click(button()!)
  await waitFor(() => expect(button()).toBeNull())
  await waitFor(() => expect(thing('s')).toHaveFocus())
  sizes.forEach((size) => size.mockRestore())
})
