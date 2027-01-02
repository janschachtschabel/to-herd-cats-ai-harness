import { expect, it } from 'vitest'
import { makeItem } from '@/test/boards'
import { board } from '@/test/boardItems'
import { stretch } from './actions'
import { boxOf } from './picture'
import { asTheyLie, numbers, placeAt, scene, slides } from './slides'
import { ranking, usedSymbols } from './votes'

const frame = (id: string, x: number, y: number, w = 600, h = 400) =>
  ({ id, kind: 'frame', x, y, w, h }) as const

it('ranks what was voted for, equal ones as they lie', () => {
  const votes = (up: number, star = 0) => [
    { symbol: 'up' as const, count: up, mine: false },
    ...(star ? [{ symbol: 'star' as const, count: star, mine: true }] : []),
  ]
  const items = [
    makeItem({ id: 'low', y: 500, votes: votes(2) }),
    makeItem({ id: 'most', votes: votes(3) }),
    makeItem({ id: 'high', votes: votes(2, 9) }),
    makeItem({ id: 'none' }),
  ]
  expect(ranking(items, 'up').map((l) => l.item.id)).toEqual(['most', 'high', 'low'])
  expect(usedSymbols(items)).toEqual(['star', 'up'])
})

it('plays frames row by row, one within another only with it', () => {
  const items = board(
    frame('c', 0, 900),
    frame('b', 700, -30),
    frame('a', 0, 20),
    frame('in', 50, 60, 100, 100),
    { id: 'n' },
  )
  expect(slides(items, [])).toEqual({ ids: ['a', 'b', 'c'], start: 0 })
  expect(slides(items, ['b', 'n'])).toEqual({ ids: ['a', 'b', 'c'], start: 1 })
  expect(slides(items, ['c', 'a'])).toEqual({ ids: ['a', 'c'], start: 0 })
  expect(slides(items, ['in'])).toMatchObject({ ids: expect.arrayContaining(['in']) })
})

it('plays the frames in the order given to them, the others after as they lie', () => {
  const items = board(
    frame('a', 0, 0),
    { ...frame('b', 700, 0), slide: 2 },
    frame('c', 0, 900),
    { ...frame('d', 700, 900), slide: 1 },
    // One within another is not played, whatever place it has.
    { ...frame('in', 50, 60, 100, 100), slide: 1 },
  )
  expect(slides(items, []).ids).toEqual(['d', 'b', 'a', 'c'])
  expect(slides(items, ['a', 'b']).ids).toEqual(['b', 'a'])
  expect([...numbers(items)]).toEqual([
    ['d', 1],
    ['b', 2],
    ['a', 3],
    ['c', 4],
  ])
  expect(numbers(board(frame('a', 0, 0), { id: 'n' })).size).toBe(0)
})

it('puts a frame at another place, and all back to how they lie', () => {
  const items = board(frame('a', 0, 0), frame('b', 700, 0), frame('c', 1_400, 0))
  const placed = (all: typeof items, lines: ReturnType<typeof placeAt>) =>
    new Map([...all].map(([id, i]) => [id, { ...i, ...lines.find((l) => l[0] === id)?.[1].patch }]))
  const first = placed(items, placeAt(items, 'c', 1))
  expect(slides(first, []).ids).toEqual(['c', 'a', 'b'])
  const last = placed(first, placeAt(first, 'c', 3))
  expect(slides(last, []).ids).toEqual(['a', 'b', 'c'])
  // Only what changes is written.
  expect(placeAt(last, 'a', 2).map((l) => l[0])).toEqual(['b', 'a'])
  expect(slides(placed(last, asTheyLie(last)), []).ids).toEqual(['a', 'b', 'c'])
  expect(asTheyLie(items)).toEqual([])
})

it('of two frames exactly upon each other one is played', () => {
  const items = board(frame('a', 0, 0), frame('b', 0, 0), frame('c', 900, 0))
  expect(slides(items, []).ids).toEqual(['a', 'c'])
})

it('shows a frame with what lies in it and the lines within', () => {
  const line = (id: string, source_id: string, target_id: string) =>
    ({ id, kind: 'connection', source_id, target_id }) as const
  const items = board(
    frame('f', 0, 0),
    { id: 'a' },
    { id: 'b', x: 300 },
    { id: 'out', x: 900 },
    line('ab', 'a', 'b'),
    line('ao', 'a', 'out'),
  )
  expect([...scene(items, 'f').keys()]).toEqual(['f', 'a', 'b', 'ab'])
  expect(scene(items, 'gone').size).toBe(0)
})

it('pictures and stickers keep their proportions under the keys', () => {
  const items = board({ id: 'p', kind: 'image', w: 400, h: 200 }, { id: 'n', w: 400, h: 200 })
  const to = (id: string, dw: number, dh: number) =>
    (stretch(items, [id], dw, dh)[0]![1] as { patch: object }).patch
  expect(to('p', 10, 0)).toEqual({ w: 410, h: 205 })
  expect(to('p', 0, -50)).toEqual({ w: 300, h: 150 })
  expect(to('p', 0, -190)).toEqual({ w: 80, h: 40 })
  expect(to('n', 10, 0)).toEqual({ w: 410, h: 200 })
})

it('a picture lies on the board no larger than it is', () => {
  expect(boxOf(3_000, 1_500)).toEqual({ w: 480, h: 240 })
  expect(boxOf(120, 90)).toEqual({ w: 120, h: 90 })
  expect(boxOf(4_000, 20)).toEqual({ w: 480, h: 40 })
})
