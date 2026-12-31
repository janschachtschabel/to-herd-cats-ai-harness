import { describe, expect, it } from 'vitest'
import { makeItem } from '@/test/boards'
import { clearPlace, fontSize, freePlace, lineBetween } from './geometry'

const box = (x: number, y: number) => ({ x, y, w: 200, h: 200 })

describe('geometry', () => {
  it('draws a connection between the sides that face each other', () => {
    const { start, end, half } = lineBetween(box(0, 0), box(400, 0))
    expect([start, end, half]).toEqual([
      { x: 200, y: 100 },
      { x: 400, y: 100 },
      { x: 300, y: 100 },
    ])
  })

  it('two notes on one spot have a line of no length, not of none', () => {
    expect(lineBetween(box(0, 0), box(0, 0)).half).toEqual({ x: 100, y: 100 })
  })

  it('writes few words large and many small', () => {
    expect(fontSize('Musik', box(0, 0))).toBe(28)
    expect(fontSize('Donaudampfschifffahrt', box(0, 0))).toBeLessThan(18)
    expect(fontSize('wort '.repeat(200), box(0, 0))).toBe(12)
  })

  it('a second note at the same place does not hide the first', () => {
    const place = freePlace(box(0, 0), [makeItem(), makeItem({ id: 'b', x: 24, y: 24 })])
    expect(place).toMatchObject({ x: 48, y: 48 })
  })

  it('a note made from the toolbar lies beside the others, not on them', () => {
    const items = [makeItem({ kind: 'frame', w: 900, h: 900 }), makeItem({ id: 'b', x: 50 })]
    expect(clearPlace(box(0, 0), items.slice(0, 1))).toMatchObject({ x: 0, y: 0 })
    expect(clearPlace(box(0, 0), items)).toMatchObject({ x: -224, y: 0 })
  })
})
