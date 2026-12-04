import { describe, expect, test } from 'vitest'
import { ApiError } from '@/lib/api'
import { addressOf, otherHosts, withHosts } from './caldav'

describe('the CalDAV steps', () => {
  test('a bare host is asked over https; a typed scheme is kept', () => {
    expect(addressOf('  cloud.example.com ')).toBe('https://cloud.example.com')
    expect(addressOf('http://nextcloud.lan')).toBe('http://nextcloud.lan')
    expect(addressOf('webcal://x.example')).toBe('webcal://x.example')
    expect(addressOf('')).toBe('')
  })

  test('the second hosts come only from their own code', () => {
    const other = new ApiError('calendar_sync.caldav_other_host', 409, 'x', null, {
      hosts: ['https://p1.example', 3],
    })
    expect(otherHosts(other)).toEqual(['https://p1.example'])
    expect(otherHosts(new ApiError('calendar_sync.not_authorized', 422))).toBeNull()
  })

  test('the origins are the server first, each once; more than three do not fit', () => {
    expect(withHosts(['https://a'], ['https://b', 'https://a', 'https://c'])).toEqual([
      'https://a',
      'https://b',
      'https://c',
    ])
    expect(withHosts(['https://a'], ['https://b', 'https://c', 'https://d'])).toBeNull()
  })
})
