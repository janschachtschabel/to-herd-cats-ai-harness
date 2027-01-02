import { expect, it } from 'vitest'
import { board } from '@/test/boardItems'
import { nextBatch } from './batch'
import type { Edit, Edits } from './store'

const line = { id: 'l', kind: 'connection', source_id: 'a', target_id: 'b' } as const
const base = board({ id: 'a' }, { id: 'b' }, { id: 'c' }, { id: 'gone', deleted: true }, line)
const edits = (entries: Record<string, Edit>): Edits => new Map(Object.entries(entries))
const lead = (target_id: string, more = {}): Edit => ({
  op: 'change',
  patch: { target_id, ...more },
})
const made: Edit = { op: 'create', item: { id: 'n', kind: 'note' } }

it('leads an arrow to what is stored at once', () => {
  const { changes, left } = nextBatch(base, edits({ l: lead('c') }))
  expect(changes.update).toEqual([{ id: 'l', version: 1, target_id: 'c' }])
  expect(left.size).toBe(0)
})

it('leads an arrow to a new note only once the note is there, and its old end stays so long', () => {
  const pending = edits({ n: made, l: lead('n'), b: { op: 'delete', seen: '' } })
  const first = nextBatch(base, pending)
  expect(first.changes).toMatchObject({ create: [{ id: 'n' }], update: [], delete: [] })
  expect([...first.left.keys()].sort()).toEqual(['b', 'l'])
  const stored = new Map([...base, ...board({ id: 'n' })])
  const second = nextBatch(stored, first.left)
  expect(second.changes).toMatchObject({
    update: [{ id: 'l', target_id: 'n' }],
    delete: [{ id: 'b' }],
  })
  expect(second.left.size).toBe(0)
})

it('an arrow led to what is gone stays where it was, the words it got are kept', () => {
  const words = nextBatch(base, edits({ l: lead('gone', { text: 'ja' }) }))
  expect(words.changes.update).toEqual([{ id: 'l', version: 1, text: 'ja' }])
  const nothing = nextBatch(base, edits({ l: lead('never') }))
  expect(nothing.changes.update).toEqual([])
  expect([nothing.sent.size, nothing.left.size]).toEqual([0, 0])
})
