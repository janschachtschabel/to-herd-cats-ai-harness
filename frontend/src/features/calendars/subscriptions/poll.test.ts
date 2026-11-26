import { describe, expect, test } from 'vitest'
import { makeSubscription } from '@/test/calendars'
import { pollDelay } from './queries'

const NOW = Date.parse('2026-11-19T10:00:00Z')
const at = (iso: string, paused: string | null = null) =>
  makeSubscription({ next_fetch_at: iso, paused_at: paused })

describe('pollDelay (R12b-6)', () => {
  test('every five seconds while one is due', () => {
    expect(pollDelay([at('2026-11-19T09:59:00Z'), at('2026-11-19T12:00:00Z')], NOW)).toBe(5_000)
  })

  test('one coming due later is asked for when it is due, so polling starts with it', () => {
    expect(pollDelay([at('2026-11-19T10:00:40Z')], NOW)).toBe(40_000)
    expect(pollDelay([at('2026-11-19T10:00:02Z')], NOW)).toBe(5_000)
  })

  test('at most an hour ahead; never for paused ones or none', () => {
    expect(pollDelay([at('2026-11-20T10:00:00Z')], NOW)).toBe(3_600_000)
    expect(pollDelay([at('2026-11-19T09:00:00Z', '2026-11-18T08:00:00Z')], NOW)).toBe(false)
    expect(pollDelay([], NOW)).toBe(false)
  })
})
