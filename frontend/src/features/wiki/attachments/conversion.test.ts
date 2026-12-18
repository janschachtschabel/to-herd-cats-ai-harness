import { describe, expect, test } from 'vitest'
import { makeAttachment } from '@/test/api'
import { failureKey, pollDelay, stateLabel, titleFrom } from './conversion'

const at = '2026-12-18T10:00:00Z'

function conversion(
  state: 'queued' | 'done' | 'failed',
  extra: { error_code?: string | null; truncated?: boolean } = {},
) {
  return {
    state,
    error_code: extra.error_code ?? null,
    truncated: extra.truncated ?? false,
    converted_at: state === 'queued' ? null : at,
    version: 2,
  }
}

describe('a conversion in words', () => {
  test('each state has its own key; no conversion has none', () => {
    expect(stateLabel(null)).toBeNull()
    expect(stateLabel(conversion('queued'))).toBe('wiki.attachments.conversion.queued')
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
  test('every 3 s while one is queued, else not', () => {
    expect(pollDelay([])).toBe(false)
    expect(pollDelay([makeAttachment(), makeAttachment({ conversion: conversion('done') })])).toBe(
      false,
    )
    expect(
      pollDelay([
        makeAttachment({ conversion: conversion('failed') }),
        makeAttachment({ conversion: conversion('queued') }),
      ]),
    ).toBe(3_000)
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
