import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { inTurn } from './turns'

beforeEach(() => void vi.useFakeTimers())
afterEach(() => {
  vi.runAllTimers()
  vi.useRealTimers()
})

test('work goes on at once until the turn is over, then in turns of its own, in order', () => {
  const done: number[] = []
  const job = (id: number, milliseconds: number) => () => {
    vi.setSystemTime(Date.now() + milliseconds)
    done.push(id)
  }
  vi.spyOn(performance, 'now').mockImplementation(() => Date.now())
  expect(inTurn(job(1, 40))).toBe(true)
  expect(inTurn(job(2, 40))).toBe(true)
  expect(inTurn(job(3, 60))).toBe(false)
  expect(inTurn(job(4, 0))).toBe(false)
  expect(done).toEqual([1, 2])
  vi.advanceTimersToNextTimer()
  expect(done).toEqual([1, 2, 3])
  vi.advanceTimersToNextTimer()
  expect(done).toEqual([1, 2, 3, 4])
  expect(inTurn(job(5, 0))).toBe(true)
})
