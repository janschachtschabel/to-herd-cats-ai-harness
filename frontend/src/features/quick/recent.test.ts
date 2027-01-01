import { beforeEach, describe, expect, test } from 'vitest'
import { MAX_RECENT, noteOpened, recentOf } from './recent'

const id = (n: number) => `00000000-0000-7000-8000-${String(n).padStart(12, '0')}`

describe('recently opened', () => {
  beforeEach(() => localStorage.clear())

  test('the latest comes first, each once, and only so many', () => {
    for (let n = 1; n <= MAX_RECENT + 2; n++) noteOpened('lea', { kind: 'page', id: id(n) })
    noteOpened('lea', { kind: 'page', id: id(5) })
    const kept = recentOf('lea')
    expect(kept).toHaveLength(MAX_RECENT)
    expect(kept[0]).toEqual({ kind: 'page', id: id(5) })
    expect(kept.filter((one) => one.id === id(5))).toHaveLength(1)
    expect(kept.some((one) => one.id === id(1))).toBe(false)
  })

  test('each person has her own, ids only', () => {
    noteOpened('lea', { kind: 'ticket', id: id(1) })
    expect(recentOf('max')).toEqual([])
    expect(JSON.parse(localStorage.getItem('herd.recent:lea')!)).toEqual([
      { kind: 'ticket', id: id(1) },
    ])
  })

  test('what does not read counts as nothing', () => {
    localStorage.setItem('herd.recent:lea', 'no json')
    expect(recentOf('lea')).toEqual([])
    localStorage.setItem('herd.recent:lea', JSON.stringify([{ kind: 'page', id: '../x' }, 3]))
    expect(recentOf('lea')).toEqual([])
  })
})
