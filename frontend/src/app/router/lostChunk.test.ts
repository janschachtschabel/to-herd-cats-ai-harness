import { describe, expect, it } from 'vitest'
import { isLostChunk } from './lostChunk'

describe('isLostChunk', () => {
  it('knows the browsers’ words for a module that cannot be fetched', () => {
    expect(isLostChunk(new TypeError('Failed to fetch dynamically imported module: /a.js'))).toBe(
      true,
    )
    expect(isLostChunk(new TypeError('error loading dynamically imported module: /a.js'))).toBe(
      true,
    )
    expect(isLostChunk(new TypeError('Importing a module script failed.'))).toBe(true)
  })

  it('takes anything else as an ordinary failure', () => {
    expect(isLostChunk(new TypeError('Failed to fetch'))).toBe(false)
    expect(isLostChunk('Failed to fetch dynamically imported module')).toBe(false)
    expect(isLostChunk(undefined)).toBe(false)
  })
})
