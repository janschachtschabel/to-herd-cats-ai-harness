import { QueryClient } from '@tanstack/react-query'
import { describe, expect, test } from 'vitest'
import { invalidateFor } from './live'

describe('what a changed access never asks again (G4-6)', () => {
  test('counted calendar questions and provider asks stay as they are', () => {
    const client = new QueryClient()
    const kept = [
      ['calendar-remote', 'acc'],
      ['calendar-dry-run', 'ev', {}],
      ['calendar-freebusy', ['p'], 'a', 'b', null, null],
      ['calendar-free-slots', {}, 1],
      ['drive-google', 'x'],
      ['mail-provider', 'x'],
    ]
    for (const key of [...kept, ['spaces', 'sidebar']]) client.setQueryData(key, { items: [] })
    invalidateFor(client, {
      type: 'access.changed',
      conversationId: null,
      messageId: null,
      parentId: null,
      ticketId: null,
      spaceId: null,
    })
    expect(client.getQueryState(['spaces', 'sidebar'])?.isInvalidated).toBe(true)
    for (const key of kept)
      expect(client.getQueryState(key)?.isInvalidated, String(key[0])).toBe(false)
  })
})
