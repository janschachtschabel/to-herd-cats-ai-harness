import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { act } from 'react'
import { useDayLabel } from './dayLabel'
import { When } from './When'

beforeEach(() => {
  vi.useFakeTimers()
  vi.setSystemTime(new Date('2026-12-26T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

test('a moment is said as one speaks of it, moves on by itself, and keeps its full time', () => {
  render(<When at="2026-12-26T11:59:40Z" />)
  const time = screen.getByText('gerade eben')
  expect(time.tagName).toBe('TIME')
  expect(time).toHaveAttribute('dateTime', '2026-12-26T11:59:40Z')
  expect(time.title).toMatch(/2026/)
  act(() => vi.advanceTimersByTime(3 * 60_000))
  expect(time).toHaveTextContent('vor 3 Minuten')
})

test('a list left open overnight calls the day before „Gestern“', () => {
  vi.setSystemTime(new Date(2026, 11, 26, 23, 59))
  const at = new Date(2026, 11, 26, 14, 5).toISOString()
  const Day = () => <p>{useDayLabel()(at)}</p>
  render(<Day />)
  expect(screen.getByText('Heute')).toBeVisible()
  act(() => vi.advanceTimersByTime(2 * 60_000))
  expect(screen.getByText('Gestern')).toBeVisible()
})
