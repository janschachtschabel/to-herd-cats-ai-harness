import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/lib/api'
import { BoardServer, refusal } from '@/test/boardServer'
import type { Edit } from './store'
import { BoardSync } from './sync'

const lost = new TypeError('Failed to fetch')
const note = (id: string, text = ''): [string, Edit] => [
  id,
  { op: 'create', item: { id, kind: 'note', text } },
]
const line = (id: string, source_id: string, target_id: string): [string, Edit] => [
  id,
  { op: 'create', item: { id, kind: 'connection', source_id, target_id } },
]
const move = (id: string, x: number): [string, Edit] => [id, { op: 'change', patch: { x } }]

async function open(server: BoardServer) {
  const sync = new BoardSync(server)
  await sync.pull()
  return sync
}
const shown = (sync: BoardSync, id: string) => sync.snapshot().items.get(id)
const text = (sync: BoardSync, id: string, value: string) =>
  sync.write(shown(sync, id)!, value, shown(sync, id)!.text)
const quiet = () => vi.advanceTimersByTimeAsync(5_000)

beforeEach(() => void vi.useFakeTimers())
afterEach(() => void vi.useRealTimers())

describe('BoardSync', () => {
  it('reads a board of several pages, and what changed while it read', async () => {
    const server = new BoardServer(...Array.from({ length: 7 }, (_, i) => ({ id: `n${i}` })))
    server.page = 3
    const items = server.items
    let looks = 0
    server.items = async (since, live) => {
      const answer = await items(since, live)
      if (++looks === 1) server.other('n0', { text: 'neu' })
      return answer
    }
    const sync = await open(server)
    expect(sync.snapshot().items.size).toBe(7)
    expect(shown(sync, 'n0')?.text).toBe('neu')
  })

  it('shows an edit at once and sends several as one', async () => {
    const server = new BoardServer({ id: 'a' })
    const sync = await open(server)
    sync.edit([move('a', 10)])
    await vi.advanceTimersByTimeAsync(0)
    sync.edit([move('a', 20)])
    sync.edit([move('a', 30)])
    expect(shown(sync, 'a')?.x).toBe(30)
    await quiet()
    expect(server.requests.map((r) => r.update?.[0]?.x)).toEqual([10, 30])
    expect(sync.snapshot().unsaved).toBe(false)
  })

  it('two people move one note: one place in the end, no question', async () => {
    const server = new BoardServer({ id: 'a' })
    const [anna, ben] = [await open(server), await open(server)]
    anna.edit([move('a', 10)])
    ben.edit([move('a', 90)])
    await quiet()
    await Promise.all([anna.pull(), ben.pull()])
    expect(shown(anna, 'a')?.x).toBe(shown(ben, 'a')?.x)
    for (const sync of [anna, ben])
      expect(sync.snapshot()).toMatchObject({ conflicts: [], unsaved: false, problem: null })
  })

  it('two people write on one note: she decides, both texts at hand', async () => {
    const server = new BoardServer({ id: 'a', text: 'alt' })
    const sync = await open(server)
    text(sync, 'a', 'meine')
    server.other('a', { text: 'ihre' })
    await quiet()
    const [conflict] = sync.snapshot().conflicts
    expect(conflict).toMatchObject({ mine: 'meine', theirs: 'ihre' })
    expect(shown(sync, 'a')?.text).toBe('ihre')
    sync.decide(conflict!, conflict!.mine, 'new')
    await quiet()
    expect(server.rows.get('a')?.text).toBe('meine')
    expect(sync.snapshot().conflicts).toEqual([])
  })

  it('sees the other text also when it came by itself before hers', async () => {
    const server = new BoardServer({ id: 'a', text: 'alt' })
    const sync = await open(server)
    const opened = shown(sync, 'a')!
    server.other('a', { text: 'ihre' })
    await sync.pull()
    sync.write(opened, 'meine', opened.text)
    expect(sync.snapshot().conflicts).toHaveLength(1)
    expect(server.requests).toEqual([])
  })

  it('words for a note deleted meanwhile become a new one if she wants', async () => {
    const server = new BoardServer({ id: 'a', x: 40, text: 'alt' })
    const sync = await open(server)
    const opened = shown(sync, 'a')!
    server.other('a', { deleted: true })
    await sync.pull()
    sync.write(opened, 'meine', opened.text)
    const [conflict] = sync.snapshot().conflicts
    expect(conflict).toMatchObject({ mine: 'meine', theirs: null })
    sync.decide(conflict!, conflict!.mine, 'new')
    await quiet()
    expect(server.rows.get('new')).toMatchObject({ text: 'meine', x: 40, deleted: false })
  })

  it('a connection to a note deleted a moment ago: said, and the rest is stored', async () => {
    const server = new BoardServer({ id: 'a' }, { id: 'b' })
    const sync = await open(server)
    const told: string[] = []
    sync.tell = (what) => told.push(what)
    server.other('b', { deleted: true })
    sync.edit([line('c', 'a', 'b'), move('a', 5)])
    await quiet()
    expect(told).toEqual(['connectionGone'])
    expect(server.rows.get('a')?.x).toBe(5)
    expect(sync.snapshot()).toMatchObject({ unsaved: false, problem: null })
  })

  it('a lost answer doubles nothing and loses nothing typed since', async () => {
    const server = new BoardServer()
    const sync = await open(server)
    server.fail = [{ error: lost, after: true }, { error: new ApiError('x', 503) }]
    sync.edit([note('n')])
    await vi.advanceTimersByTimeAsync(0)
    text(sync, 'n', 'hallo')
    expect(sync.snapshot().problem?.waiting).toBe(true)
    await vi.advanceTimersByTimeAsync(20_000)
    expect([...server.rows.values()]).toMatchObject([{ id: 'n', text: 'hallo' }])
    expect(server.requests[1]).toEqual(server.requests[0])
    expect(sync.snapshot()).toMatchObject({ unsaved: false, problem: null, conflicts: [] })
  })

  it('a deletion comes back with its connection, sent or not', async () => {
    const server = new BoardServer(
      { id: 'a', text: 'eins' },
      { id: 'b' },
      { id: 'c', kind: 'connection', source_id: 'a', target_id: 'b' },
    )
    const sync = await open(server)
    text(sync, 'a', 'zwei')
    const atOnce = sync.remove(['a'])
    expect([...sync.snapshot().items.keys()]).toEqual(['b'])
    await atOnce()
    expect(shown(sync, 'a')?.text).toBe('zwei')
    const later = sync.remove(['a'])
    await quiet()
    expect(server.rows.get('c')?.deleted).toBe(true)
    await later()
    expect([...sync.snapshot().items.keys()].sort()).toEqual(['a', 'b', 'c'])
    expect(server.rows.get('a')).toMatchObject({ text: 'zwei', deleted: false })
  })

  it('a note made and taken back at once can still return', async () => {
    const server = new BoardServer({ id: 'a' })
    const sync = await open(server)
    sync.edit([move('a', 1)])
    await vi.advanceTimersByTimeAsync(0)
    sync.edit([note('n', 'da'), line('c', 'a', 'n')])
    const undo = sync.remove(['n'])
    await quiet()
    expect(server.rows.has('n')).toBe(false)
    await undo()
    expect([server.rows.get('n')?.text, server.rows.has('c')]).toEqual(['da', true])
  })

  it('does not delete what somebody just wrote on, and says so', async () => {
    const server = new BoardServer({ id: 'a', text: 'alt' })
    const sync = await open(server)
    const told: string[] = []
    sync.tell = (what) => told.push(what)
    server.other('a', { text: 'neu' })
    sync.remove(['a'])
    await quiet()
    expect(shown(sync, 'a')?.text).toBe('neu')
    expect(told).toEqual(['kept'])
  })

  it('sends more than one request takes in turns, connections after their ends', async () => {
    const server = new BoardServer()
    const sync = await open(server)
    const notes = Array.from({ length: 250 }, (_, i) => note(`n${i}`))
    sync.edit([line('c', 'n0', 'n249'), ...notes])
    await quiet()
    expect(server.requests.map((r) => r.create?.length)).toEqual([200, 51])
    expect(server.rows.size).toBe(251)
  })

  it('a refusal stays on her screen until she tries again', async () => {
    const server = new BoardServer({ id: 'a' })
    const sync = await open(server)
    server.fail = [{ error: refusal('board.full') }]
    sync.edit([note('n', 'zu viel')])
    await quiet()
    expect(sync.snapshot().problem).toMatchObject({ waiting: false, error: { code: 'board.full' } })
    expect(shown(sync, 'n')?.text).toBe('zu viel')
    expect(server.requests).toHaveLength(1)
    sync.remove(['a'])
    sync.retry()
    await quiet()
    expect(server.rows.get('n')?.text).toBe('zu viel')
    expect(sync.snapshot().problem).toBeNull()
  })
})
