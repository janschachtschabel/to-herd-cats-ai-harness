import { describe, expect, it } from 'vitest'

import { summaryOf } from './summary'

describe('summaryOf', () => {
  it('words a restore by the version it brought back', () => {
    expect(summaryOf('restore', 'restore:1')).toEqual({ restored: 1 })
    expect(summaryOf('restore', 'restore:12')).toEqual({ restored: 12 })
  })

  it('keeps free text as it was written', () => {
    expect(summaryOf('human', 'Tippfehler behoben')).toEqual({ text: 'Tippfehler behoben' })
    expect(summaryOf('human', 'restore:3')).toEqual({ text: 'restore:3' })
    expect(summaryOf('restore', 'restore:x')).toEqual({ text: 'restore:x' })
  })

  it('shows nothing without a summary', () => {
    expect(summaryOf('human', null)).toBeNull()
    expect(summaryOf('restore', '')).toBeNull()
  })
})
