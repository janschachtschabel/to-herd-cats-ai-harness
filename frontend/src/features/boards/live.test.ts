import { QueryClient } from '@tanstack/react-query'
import { expect, test } from 'vitest'
import { invalidateFor } from '@/features/messaging/live'
import { boardKeys } from './keys'

const KEYS = {
  overview: boardKeys.overview,
  list: boardKeys.list('space'),
  otherList: boardKeys.list('other'),
  board: boardKeys.board('wb'),
  items: boardKeys.items('wb'),
  otherItems: boardKeys.items('other'),
}

function staleAfter(event: { type: 'board.changed' | 'resync'; [id: string]: string }): string[] {
  const client = new QueryClient()
  for (const key of Object.values(KEYS)) client.setQueryData(key, { items: [] })
  invalidateFor(client, {
    conversationId: null,
    messageId: null,
    parentId: null,
    ticketId: null,
    spaceId: null,
    ...event,
  })
  const stale = Object.entries(KEYS).filter(([, key]) => client.getQueryState(key)?.isInvalidated)
  return stale.map(([name]) => name)
}

test('a changed whiteboard refreshes the overview, its space’s list and that board alone', () => {
  const event = { type: 'board.changed', spaceId: 'space', boardId: 'wb' } as const
  expect(staleAfter(event)).toEqual(['overview', 'list', 'board', 'items'])
})

test('after a break in the connection every whiteboard is read again', () => {
  expect(staleAfter({ type: 'resync' })).toEqual(Object.keys(KEYS))
})
