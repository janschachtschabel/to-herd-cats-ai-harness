import { describe, expect, test } from 'vitest'
import { makeAttachment } from '@/test/api'
import type { Attachment } from '@/lib/api'
import { failureKey, pollDelay, pollingInterval, stateLabel, titleFrom } from './conversion'

const at = '2026-12-18T10:00:00Z'

function conversion(
  state: 'queued' | 'done' | 'failed',
  extra: { error_code?: string | null; truncated?: boolean; switched_off?: boolean } = {},
) {
  return {
    state,
    error_code: extra.error_code ?? null,
    truncated: extra.truncated ?? false,
    converted_at: state === 'queued' ? null : at,
    switched_off: extra.switched_off ?? false,
    version: 2,
  }
}

describe('a conversion in words', () => {
  test('each state has its own key; no conversion has none', () => {
    expect(stateLabel(null)).toBeNull()
    expect(stateLabel(conversion('queued'))).toBe('wiki.attachments.conversion.queued')
    expect(stateLabel(conversion('queued', { switched_off: true }))).toBe(
      'wiki.attachments.conversion.switchedOff',
    )
    expect(stateLabel(conversion('done'))).toBe('wiki.attachments.conversion.done')
    expect(stateLabel(conversion('done', { truncated: true }))).toBe(
      'wiki.attachments.conversion.truncated',
    )
    expect(stateLabel(conversion('failed', { error_code: 'conversion.empty' }))).toBe(
      'wiki.attachments.conversion.failed',
    )
  })

  test('a failure is worded by its code, an unknown one in general', () => {
    expect(failureKey(conversion('failed', { error_code: 'conversion.too_large' }))).toBe(
      'errors.conversion.too_large',
    )
    expect(failureKey(conversion('failed', { error_code: 'conversion.unavailable' }))).toBe(
      'errors.conversion.unavailable',
    )
    expect(failureKey(conversion('failed', { error_code: 'conversion.something_new' }))).toBe(
      'errors.conversion.other',
    )
    expect(failureKey(conversion('failed'))).toBe('errors.conversion.other')
    expect(failureKey(conversion('done'))).toBeNull()
  })
})

describe('asking again while a file converts', () => {
  test('a file nobody converts while the conversion is off is not waited for', () => {
    const off = makeAttachment({ conversion: conversion('queued', { switched_off: true }) })
    expect(pollDelay([off], 0)).toBe(false)
    expect(pollDelay([off, makeAttachment({ conversion: conversion('queued') })], 0)).toBe(3_000)
  })

  test('3 s while one is queued, doubling each answer up to 60 s, else not', () => {
    expect(pollDelay([], 0)).toBe(false)
    expect(
      pollDelay([makeAttachment(), makeAttachment({ conversion: conversion('done') })], 0),
    ).toBe(false)
    const waiting = [
      makeAttachment({ conversion: conversion('failed') }),
      makeAttachment({ conversion: conversion('queued') }),
    ]
    expect([0, 1, 2, 3, 4, 5, 9].map((polls) => pollDelay(waiting, polls))).toEqual([
      3_000, 6_000, 12_000, 24_000, 48_000, 60_000, 60_000,
    ])
  })

  test('the interval counts answers while files wait, starts over, and stops on a failure', () => {
    const queued = [makeAttachment({ conversion: conversion('queued') })]
    const done = [makeAttachment({ conversion: conversion('done') })]
    const state = (items: Attachment[], count: number, status = 'success') => ({
      state: { status, dataUpdateCount: count, data: { pages: [{ items }] } },
    })
    const interval = pollingInterval()
    expect(interval(state(queued, 1))).toBe(3_000)
    expect(interval(state(queued, 2))).toBe(6_000)
    expect(interval(state(queued, 3))).toBe(12_000)
    // A failed request: no more asking until an answer comes (a reload, a retry).
    expect(interval(state(queued, 3, 'error'))).toBe(false)
    expect(interval(state(queued, 4))).toBe(24_000)
    expect(interval(state(done, 5))).toBe(false)
    expect(interval(state(queued, 6))).toBe(3_000)
  })
})

describe('the title a page takes from its file', () => {
  test('the name without its last extension', () => {
    expect(titleFrom('bericht 2026.final.csv')).toBe('bericht 2026.final')
    expect(titleFrom('Notizen.md')).toBe('Notizen')
    expect(titleFrom('LIESMICH')).toBe('LIESMICH')
  })

  test('a name that is only an extension stays whole; blanks are trimmed; at most 200', () => {
    expect(titleFrom('.csv')).toBe('.csv')
    expect(titleFrom('  Liste .txt')).toBe('Liste')
    expect(titleFrom(`${'a'.repeat(250)}.txt`)).toHaveLength(200)
  })
})
