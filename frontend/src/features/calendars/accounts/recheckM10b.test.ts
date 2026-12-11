import { describe, expect, it } from 'vitest'
import { emptiesOnChange } from './modes'

// Re-check of the M10b fix wave, RC-M10b-3: since M10b-A-2 the server empties the
// calendar and reads it anew for every change away from `two_way` (`links.set_mode`),
// so changes not yet sent are given up and colleagues invited here lose the event.
// The UI asks first only to or from `busy_only`: `two_way` → `read_only` goes without
// a word.
describe('a mode change that empties the calendar asks first (RC-M10b-3)', () => {
  it('asks when a link leaves two_way for read_only', () => {
    expect(emptiesOnChange('two_way', 'read_only')).toBe(true)
  })

  it('still does not ask from read_only to two_way', () => {
    expect(emptiesOnChange('read_only', 'two_way')).toBe(false)
  })
})
