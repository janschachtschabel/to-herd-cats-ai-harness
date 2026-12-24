import { expect, test } from 'vitest'
import { changedKeys, changesOf, typedVersion, withTicks } from './opened'

test('only what differs from the opened row goes, at the version named', () => {
  const opened = { name: 'A', tags: ['x'], note: null as string | null, version: 1 }
  expect(changedKeys(opened, { ...opened, tags: ['x'], version: 9 })).toEqual([])
  expect(changesOf(opened, { ...opened, tags: ['y'] }, 4)).toEqual({ tags: ['y'], version: 4 })
  expect(changesOf(opened, { ...opened, note: '' }, 4)).toEqual({ note: '', version: 4 })
})

test('fields that only make sense together go together', () => {
  const opened = { name: 'A', kind: 'bearer', header: null as string | null, version: 1 }
  const typed = { ...opened, kind: 'header', header: 'X-Key' }
  const pair = [['kind', 'header']] as const
  expect(changesOf(opened, { ...typed, kind: 'bearer' }, 1, pair)).toEqual({
    kind: 'bearer',
    header: 'X-Key',
    version: 1,
  })
  expect(changesOf(opened, { ...opened, name: 'B' }, 1, pair)).toEqual({ name: 'B', version: 1 })
})

test('a single value goes at the current version unless it changed elsewhere unseen', () => {
  const opened = { value: 'A', version: 1 }
  expect(typedVersion(opened, { value: 'A', version: 3 })).toBe(3)
  expect(typedVersion(opened, { value: 'B', version: 3 })).toBe(1)
})

test('ticks made here leave what somebody else ticked meanwhile', () => {
  const ticks = new Map([
    ['mine', true],
    ['gone', false],
  ])
  expect(withTicks(['gone', 'theirs'], ticks)).toEqual(['theirs', 'mine'])
})
