import { describe, expect, it } from 'vitest'
import { makeItem } from '@/test/boards'
import { accepting, dropped, newItem, nudge, reorder } from './actions'
import type { Item } from './items'

const board = (...items: Partial<Item>[]) =>
  new Map(items.map((i) => [i.id!, { ...makeItem(), ...i } as Item]))
const line = (id: string, source_id: string, target_id: string) =>
  ({ id, kind: 'connection', source_id, target_id, suggested: true }) as const
const patches = (lines: [string, unknown][]) =>
  Object.fromEntries(lines.map(([id, edit]) => [id, (edit as { patch: object }).patch]))

describe('what one does on a board', () => {
  it('a new note lies above the others, around the point asked for', () => {
    const items = board({ id: 'a', z: 7, x: 900 }, { id: 'f', kind: 'frame', z: 50 })
    expect(newItem(items, 'n', 'note', { x: 0, y: 0 })).toMatchObject({ x: -100, y: -100, z: 8 })
    expect(newItem(board(), 'n', 'frame', { x: 0, y: 0 })).toMatchObject({ color: 'grey', z: 0 })
  })

  it('a frame moves with what lies in it, each thing once', () => {
    const items = board(
      { id: 'f', kind: 'frame', w: 500, h: 500 },
      { id: 'a' },
      { id: 'b', x: 900 },
    )
    expect(patches(nudge(items, ['f', 'a'], 10, 0))).toEqual({
      f: { x: 10, y: 0 },
      a: { x: 10, y: 0 },
    })
  })

  it('a note let go of on others lies on top, one beside them keeps its height', () => {
    const items = board({ id: 'a' }, { id: 'b', x: 900, z: 4 })
    const to = (x: number) => new Map([['a', { x, y: 0.4, w: 200, h: 200 }]])
    expect(patches(dropped(items, to(800)))).toEqual({ a: { x: 800, z: 5 } })
    expect(patches(dropped(items, to(300)))).toEqual({ a: { x: 300 } })
  })

  it('a frame let go of leaves the heights of what it carries', () => {
    const items = board({ id: 'f', kind: 'frame' }, { id: 'a' }, { id: 'b', x: 900, z: 4 })
    const box = { x: 800, y: 0, w: 200, h: 200 }
    const lines = patches(
      dropped(
        items,
        new Map([
          ['f', box],
          ['a', box],
        ]),
      ),
    )
    expect(lines).toEqual({ f: { x: 800 }, a: { x: 800 } })
  })

  it('brings several to the front in the order they had', () => {
    const items = board({ id: 'a', z: 2 }, { id: 'b', z: 1 }, { id: 'c', z: 5 })
    expect(patches(reorder(items, ['a', 'b'], 'front'))).toEqual({ b: { z: 6 }, a: { z: 7 } })
    expect(patches(reorder(items, ['c'], 'back'))).toEqual({ c: { z: 0 } })
  })

  it('takes a suggested connection along once both its ends are taken', () => {
    const items = board(
      { id: 'a' },
      { id: 's', suggested: true },
      { id: 'u', suggested: true },
      line('as', 'a', 's'),
      line('su', 's', 'u'),
    )
    expect(Object.keys(patches(accepting(items, ['s'])))).toEqual(['s', 'as'])
    expect(Object.keys(patches(accepting(items, ['s', 'u'])))).toEqual(['s', 'u', 'as', 'su'])
  })
})
