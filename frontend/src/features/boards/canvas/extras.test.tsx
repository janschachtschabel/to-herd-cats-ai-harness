import { ReactFlowProvider } from '@xyflow/react'
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useSyncExternalStore } from 'react'
import { beforeEach, expect, it, vi } from 'vitest'
import { NotAPicture } from '@/features/profile/presentation/picture'
import { BoardServer, refusal } from '@/test/boardServer'
import type { Stored } from './items'
import { asBoardPicture } from './picture'
import { Surface } from './Surface'
import { BoardSync } from './sync'

vi.mock('./picture', () => ({ asBoardPicture: vi.fn() }))

// The canvas reads its zoom from a matrix, which jsdom lacks.
beforeEach(() => {
  vi.stubGlobal('DOMMatrixReadOnly', class { m22 = 1 }) // prettier-ignore
  vi.mocked(asBoardPicture)
    .mockReset()
    .mockResolvedValue({ jpeg: new Blob(['abc']), w: 320, h: 200 })
})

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
const choose = (id: string) => fireEvent.keyDown(thing(id), { key: ' ' })
const button = (name: string | RegExp, within_ = screen) => within_.getByRole('button', { name })
const photo = (name = 'katze.png') => new File(['x'], name, { type: 'image/png' })
const ofKind = (server: BoardServer, kind: string) =>
  [...server.rows.values()].filter((i) => i.kind === kind)

it('a reader votes, takes it back, and everybody sees the count', async () => {
  const { server, user } = await open(
    [{ id: 'a', text: 'Eis', votes: [{ symbol: 'up', count: 2, mine: false }] }],
    false,
  )
  choose('a')
  const bar = within(screen.getByRole('toolbar', { name: /Ausgewählt|Auswahl/ }))
  await user.click(bar.getByRole('button', { name: 'Daumen hoch' }))
  await waitFor(() => expect(bar.getByRole('button', { name: 'Daumen hoch' })).toHaveAttribute('aria-pressed', 'true')) // prettier-ignore
  expect(thing('a')).toHaveTextContent('3')
  expect(thing('a')).toHaveAccessibleName(/Daumen hoch: 3/)
  await user.click(bar.getByRole('button', { name: 'Daumen hoch' }))
  await waitFor(() => expect(thing('a')).toHaveTextContent('2'))
  expect(server.said).toEqual(['vote a up', 'unvote a up'])
  expect(server.requests).toEqual([])
})

it('a vote that is refused is said', async () => {
  const { server, user } = await open([{ id: 'a', text: 'Eis' }])
  server.refuse.push({ error: refusal('board.item_not_found', 404) })
  choose('a')
  await user.click(button('Stern'))
  expect(await screen.findByText('Das liegt nicht mehr auf dem Whiteboard.')).toBeVisible()
})

it('a vote for a note just made waits until it is stored', async () => {
  const { server, sync, user } = await open([])
  act(() => sync.edit([['n', { op: 'create', item: { id: 'n', kind: 'note', x: 0, y: 0, w: 200, h: 200, text: 'Neu' } }]])) // prettier-ignore
  choose('n')
  await user.click(button('Daumen runter'))
  await waitFor(() => expect(server.rows.get('n')?.votes).toHaveLength(1))
})

it('a sticker is put down, has no words to change, and is chosen', async () => {
  const { server, user } = await open([])
  await user.click(button('Aufkleber'))
  await user.click(await screen.findByRole('menuitem', { name: '🎉' }))
  await waitFor(() => expect(ofKind(server, 'sticker')).toHaveLength(1))
  const [sticker] = ofKind(server, 'sticker')
  expect(sticker!.text).toBe('🎉')
  await waitFor(() => expect(thing(sticker!.id)).toHaveFocus())
  expect(screen.queryByRole('button', { name: 'Text ändern' })).toBeNull()
  fireEvent.keyDown(thing(sticker!.id), { key: 'Enter' })
  expect(screen.queryByRole('textbox')).toBeNull()
})

it('pictures are put down one after another; one that is none is named', async () => {
  const { server, user } = await open([])
  vi.mocked(asBoardPicture).mockRejectedValueOnce(new NotAPicture())
  await user.upload(screen.getByLabelText('Bild', { selector: 'input' }), [
    photo('kaputt.png'),
    photo(),
  ])
  await waitFor(() => expect(ofKind(server, 'image')).toHaveLength(1))
  expect(await screen.findByText(/„kaputt.png“ wurde nicht eingefügt/)).toBeVisible()
  const { id } = ofKind(server, 'image')[0]!
  await waitFor(() => expect(thing(id).querySelector('img')).toHaveAttribute('src', `/picture/${id}`)) // prettier-ignore
})

it('a picture that arrives while she writes leaves her there', async () => {
  const { server, user } = await open([{ id: 'n', text: 'Hallo' }])
  let done!: (made: Awaited<ReturnType<typeof asBoardPicture>>) => void
  vi.mocked(asBoardPicture).mockReturnValueOnce(new Promise((resolve) => (done = resolve)))
  await user.upload(screen.getByLabelText('Bild', { selector: 'input' }), photo())
  expect(screen.getByText(/„katze.png“ wird eingefügt/)).toBeVisible()
  fireEvent.keyDown(thing('n'), { key: 'Enter' })
  const field = await screen.findByRole('textbox')
  await waitFor(() => expect(field).toHaveFocus())
  done({ jpeg: new Blob(['abc']), w: 320, h: 200 })
  await waitFor(() => expect(ofKind(server, 'image')).toHaveLength(1))
  await waitFor(() => expect(screen.queryByText(/wird eingefügt/)).toBeNull())
  await new Promise((resolve) => requestAnimationFrame(resolve))
  expect(field).toHaveFocus()
  expect(thing('n')).toHaveClass('selected')
})

it('a dropped file that is no picture is named', async () => {
  await open([])
  vi.mocked(asBoardPicture).mockRejectedValueOnce(new NotAPicture())
  const files = [new File(['x'], 'plan.pdf', { type: 'application/pdf' })]
  fireEvent.drop(screen.getByRole('region', { name: /Ideen/ }), { dataTransfer: { types: ['Files'], files } }) // prettier-ignore
  expect(await screen.findByText(/„plan.pdf“ wurde nicht eingefügt/)).toBeVisible()
})

it('Escape in the stickers leaves the choice on the board', async () => {
  const { user } = await open([{ id: 'n', text: 'Hallo' }])
  choose('n')
  await user.click(button('Aufkleber'))
  await user.keyboard('{Escape}')
  expect(screen.queryByRole('menu')).toBeNull()
  expect(thing('n')).toHaveClass('selected')
})

it('a lost answer makes no second picture', async () => {
  const { server, user } = await open([])
  server.refuse.push({ error: new TypeError('Failed to fetch'), after: true })
  await user.upload(screen.getByLabelText('Bild', { selector: 'input' }), photo())
  await waitFor(() => expect(server.said).toHaveLength(2))
  const { id } = ofKind(server, 'image')[0]!
  await waitFor(() => expect(thing(id)).toBeInTheDocument())
  expect(ofKind(server, 'image')).toHaveLength(1)
  expect(screen.queryByText(/nicht eingefügt/)).toBeNull()
})

it('a reader can paste no picture', async () => {
  const { server } = await open([], false)
  fireEvent.paste(document.body, { clipboardData: { files: [photo()] } })
  expect(asBoardPicture).not.toHaveBeenCalled()
  expect(server.said).toEqual([])
  expect(screen.queryByRole('button', { name: 'Bild' })).toBeNull()
})

it('a pasted picture lands on the board', async () => {
  const { server } = await open([])
  fireEvent.paste(document.body, { clipboardData: { files: [photo()] } })
  await waitFor(() => expect(ofKind(server, 'image')).toHaveLength(1))
})

it('the result is ranked, leads to a thing, and can be reset', async () => {
  const star = (count: number) => [{ symbol: 'star' as const, count, mine: false }]
  const { server, user } = await open([
    { id: 'a', text: 'Eis', votes: star(1) },
    { id: 'b', text: 'Waffeln', x: 300, votes: star(4) },
  ])
  await user.click(button('Ergebnis der Abstimmung'))
  const dialog = within(screen.getByRole('dialog'))
  expect(dialog.getAllByRole('listitem').map((li) => li.textContent)).toEqual([
    'Waffeln4 Stimmen',
    'Eis1 Stimme',
  ])
  await user.click(dialog.getByRole('button', { name: /Waffeln/ }))
  await waitFor(() => expect(thing('b')).toHaveFocus())
  await user.click(button('Ergebnis der Abstimmung'))
  await user.click(button('Stimmen zurücksetzen …'))
  await user.click(button('Stimmen löschen'))
  await waitFor(() => expect(server.rows.get('b')?.votes).toEqual([]))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(screen.queryByRole('button', { name: 'Ergebnis der Abstimmung' })).toBeNull()
})

const frames = [
  { id: 'f1', kind: 'frame', text: 'Anfang', x: 0, y: 0, w: 400, h: 300 },
  { id: 'f2', kind: 'frame', text: 'Mitte', x: 500, y: 0, w: 400, h: 300 },
  { id: 'f3', kind: 'frame', text: 'Ende', x: 1000, y: 0, w: 400, h: 300 },
  { id: 'n', text: 'Idee', x: 550, y: 50, w: 100, h: 100 },
] as Partial<Stored>[]

it('frames are played one after another by keys and buttons, and end', async () => {
  const { user } = await open(frames, false)
  await user.click(button('Rahmen abspielen'))
  const show = screen.getByRole('dialog')
  const at = (words: string) => expect(within(show).getByText(/von 3/).closest('p')).toHaveTextContent(words) // prettier-ignore
  at('1 von 3 Anfang')
  expect(within(show).queryByText('Idee')).toBeNull()
  await user.keyboard('{ArrowRight}')
  at('2 von 3 Mitte')
  expect(within(show).getByText('Idee')).toBeInTheDocument()
  await user.keyboard('{End}{ArrowRight}')
  at('3 von 3 Ende')
  await user.click(within(show).getByRole('button', { name: 'Zurück' }))
  at('2 von 3 Mitte')
  await user.keyboard('{Home}')
  at('1 von 3 Anfang')
  await user.keyboard('{Escape}')
  expect(screen.queryByRole('dialog')).toBeNull()
})

it('begun by the keyboard, one Escape ends the playing', async () => {
  const { user } = await open(frames, false)
  button('Rahmen abspielen').focus()
  await user.keyboard('{Enter}')
  expect(screen.getByRole('dialog')).toHaveFocus()
  await user.keyboard('{Escape}')
  expect(screen.queryByRole('dialog')).toBeNull()
})

it('gives the screen back also when the browser was late', async () => {
  let enter!: () => void
  const exit = vi.fn(() => Promise.resolve())
  const root = document.documentElement
  Object.assign(root, {
    requestFullscreen: () => new Promise<void>((resolve) => (enter = resolve)),
  })
  Object.assign(document, { exitFullscreen: exit })
  try {
    const { user } = await open(frames, false)
    await user.click(button('Rahmen abspielen'))
    await user.click(button('Beenden'))
    expect(exit).not.toHaveBeenCalled()
    Object.defineProperty(document, 'fullscreenElement', { value: root, configurable: true })
    enter()
    await waitFor(() => expect(exit).toHaveBeenCalled())
  } finally {
    Reflect.deleteProperty(root, 'requestFullscreen')
    Reflect.deleteProperty(document, 'exitFullscreen')
    Reflect.deleteProperty(document, 'fullscreenElement')
  }
})

it('one votes while the frames are played', async () => {
  const { server, user } = await open(frames, false)
  await user.click(button('Rahmen abspielen'))
  await user.keyboard('{ArrowRight}')
  const show = within(screen.getByRole('dialog'))
  const note = show.getByText('Idee').closest<HTMLElement>('.react-flow__node')!
  fireEvent.keyDown(note, { key: 'Enter' })
  await user.click(await show.findByRole('button', { name: 'Stern' }))
  await waitFor(() => expect(server.said).toEqual(['vote n star']))
})

it('a frame deleted meanwhile is passed over; with none left the playing ends', async () => {
  const { server, sync, user } = await open(frames)
  await user.click(button('Rahmen abspielen'))
  await user.keyboard('{ArrowRight}')
  server.other('f2', { deleted: true })
  await act(() => sync.pull())
  expect(screen.getByText(/von 2/).closest('p')).toHaveTextContent('2 von 2 Ende')
  server.other('f1', { deleted: true })
  server.other('f3', { deleted: true })
  await act(() => sync.pull())
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
})
