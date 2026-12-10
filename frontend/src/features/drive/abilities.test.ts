import { describe, expect, test } from 'vitest'
import { makeMe } from '@/test/api'
import { driveAbilities, makesPages } from './abilities'

describe('Drive abilities', () => {
  test('rights come from /auth/me, the space’s from its role alone', () => {
    expect(driveAbilities(makeMe(['drive.connect']), 'viewer')).toEqual({
      connect: true,
      manage: false,
      read: true,
      moderate: false,
    })
    expect(driveAbilities(makeMe(['drive.manage']), 'moderator')).toEqual({
      connect: false,
      manage: true,
      read: true,
      moderate: true,
    })
    expect(driveAbilities(null, null)).toEqual({
      connect: false,
      manage: false,
      read: false,
      moderate: false,
    })
  })

  test('pages are made from an editor up', () => {
    expect(makesPages('viewer')).toBe(false)
    expect(makesPages('editor')).toBe(true)
    expect(makesPages(undefined)).toBe(false)
  })
})
