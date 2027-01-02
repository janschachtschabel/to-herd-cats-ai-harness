import { describe, expect, it } from 'vitest'
import { makeItem as item } from '@/test/boards'
import { fitting } from './items'
import { merge, put, settle, stack, under, view, type Edit, type Edits } from './store'

const base = (...items: ReturnType<typeof item>[]) => merge(new Map(), items)
const edits = (entries: Record<string, Edit>): Edits => new Map(Object.entries(entries))
const words = (text: string, from: string): Edit => ({ op: 'change', patch: { text }, from })

describe('what is stored', () => {
  it('keeps the newer revision whatever order answers come in', () => {
    const newer = item({ id: 'a', x: 50, revision: 9 })
    const held = merge(base(newer), [item({ id: 'a', x: 1, revision: 3 })])
    expect(held.get('a')).toBe(newer)
    const gone = merge(held, [item({ id: 'a', revision: 10, deleted: true, text: '' })])
    expect(view(gone).size).toBe(0)
    expect(merge(gone, [newer])).toBe(gone)
  })

  it('takes words as the server will store them', () => {
    expect(fitting('note', '  a  \r\n\r\n\r\n\r\nb\u0000 ')).toBe('a\n\nb')
    expect(fitting('frame', ' a \n b ')).toBe('a b')
  })
})

describe('what is shown', () => {
  it('lies under her own edits, unchanged items the same object', () => {
    const [a, b] = [item({ id: 'a' }), item({ id: 'b' })]
    const shown = view(base(a, b), edits({ a: { op: 'change', patch: { x: 70 } } }))
    expect(shown.get('a')?.x).toBe(70)
    expect(shown.get('b')).toBe(b)
  })

  it('has a connection only while both ends are there', () => {
    const line = item({ id: 'c', kind: 'connection', source_id: 'a', target_id: 'b' })
    const held = base(item({ id: 'a' }), item({ id: 'b' }), line)
    expect(view(held).has('c')).toBe(true)
    expect([...view(held, edits({ a: { op: 'delete', seen: '' } })).keys()]).toEqual(['b'])
  })
})

describe('edits of one item', () => {
  it('become one', () => {
    const made = put(new Map(), 'n', { op: 'create', item: { id: 'n', kind: 'note' } })
    expect(put(made, 'n', words('hallo', '')).get('n')).toEqual({
      op: 'create',
      item: { id: 'n', kind: 'note', text: 'hallo' },
    })
    expect(put(made, 'n', { op: 'delete', seen: '' }).size).toBe(0)
    // The text she started from stays the first one.
    expect(stack(words('b', 'a'), words('c', 'b'))).toEqual(words('c', 'a'))
    // Taken back before it was sent: the words written before are there again.
    const deleted = stack(words('b', 'a'), { op: 'delete', seen: 'b' })!
    expect(stack(deleted, { op: 'restore' })).toEqual(words('b', 'a'))
  })

  it('a refused batch goes back under what was done since', () => {
    const refused = edits({ a: { op: 'change', patch: { x: 1, y: 1 } } })
    const since = edits({ a: { op: 'change', patch: { x: 5 } } })
    expect(under(refused, since).get('a')).toMatchObject({ patch: { x: 5, y: 1 } })
  })
})

describe('against what others did meanwhile', () => {
  it('place and colour go onto the new version', () => {
    const { edits: left, conflicts } = settle(
      base(item({ id: 'a', x: 99, version: 4 })),
      edits({ a: { op: 'change', patch: { x: 5, color: 'yellow' } } }),
    )
    expect(left.get('a')).toMatchObject({ patch: { x: 5 } })
    expect(conflicts).toEqual([])
  })

  it('other words are a conflict, the place beside them still counts', () => {
    const { edits: left, conflicts } = settle(
      base(item({ id: 'a', text: 'ihre' })),
      edits({ a: { op: 'change', patch: { text: 'meine', x: 5 }, from: 'alt' } }),
    )
    expect(conflicts).toMatchObject([{ id: 'a', mine: 'meine', theirs: 'ihre' }])
    expect(left.get('a')).toMatchObject({ patch: { x: 5 } })
    expect(
      settle(base(item({ id: 'a', text: 'gleich' })), edits({ a: words('gleich', 'alt') })),
    ).toMatchObject({ conflicts: [] })
  })

  it('words for something deleted are offered, a move of it is not', () => {
    const gone = base(item({ id: 'a', deleted: true, text: '' }))
    expect(settle(gone, edits({ a: words('meine', 'alt') })).conflicts).toMatchObject([
      { mine: 'meine', theirs: null },
    ])
    expect(settle(gone, edits({ a: { op: 'change', patch: { x: 1 } } }))).toEqual({
      edits: new Map(),
      conflicts: [],
      kept: 0,
    })
  })

  it('an arrow led to something that is gone stays where it was', () => {
    const line = item({ id: 'c', kind: 'connection', source_id: 'a', target_id: 'b' })
    const held = base(item({ id: 'a' }), item({ id: 'b' }), item({ id: 'x', deleted: true }), line)
    const led: Edit = { op: 'change', patch: { target_id: 'x' } }
    expect(settle(held, edits({ c: led })).edits.size).toBe(0)
    const turned: Edit = { op: 'change', patch: { source_id: 'b', target_id: 'a' } }
    expect(settle(held, edits({ c: turned })).edits.get('c')).toMatchObject(turned)
  })

  it('a creation whose answer was lost is done', () => {
    const made: Edit = { op: 'create', item: { id: 'a', kind: 'note', text: 'neu', x: 10 } }
    const stored = base(item({ id: 'a', text: 'neu', x: 10 }))
    expect(settle(stored, edits({ a: made })).edits.size).toBe(0)
    // Somebody deleted it since: it does not come back.
    const gone = base(item({ id: 'a', deleted: true, text: '' }))
    expect(settle(gone, edits({ a: made })).edits.size).toBe(0)
  })

  it('does not delete words she has not seen', () => {
    const held = base(item({ id: 'a', text: 'neu geschrieben' }))
    expect(settle(held, edits({ a: { op: 'delete', seen: 'alt' } })).edits.size).toBe(0)
    expect(settle(held, edits({ a: { op: 'delete', seen: 'neu geschrieben' } })).edits.size).toBe(1)
  })
})
