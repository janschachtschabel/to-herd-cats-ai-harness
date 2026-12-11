import { describe, expect, test } from 'vitest'
import { addressText, parseAddresses } from './format'

describe('addresses', () => {
  test('a sender is always shown with the address', () => {
    expect(addressText({ name: 'Bank', address: 'x@evil.test' })).toBe('Bank <x@evil.test>')
    expect(addressText({ name: '', address: 'bob@example.org' })).toBe('bob@example.org')
  })

  test('typed recipients are read with their names; what is no address is named', () => {
    expect(
      parseAddresses('Ada <ada@example.com>, "Lee, Bo" <bo@example.com>; x@y.z, nope'),
    ).toEqual({
      people: [
        { name: 'Ada', address: 'ada@example.com' },
        { name: 'Lee, Bo', address: 'bo@example.com' },
        { name: '', address: 'x@y.z' },
      ],
      invalid: ['nope'],
    })
  })
})
