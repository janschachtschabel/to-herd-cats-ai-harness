import { QueryClient } from '@tanstack/react-query'
import { expect, test } from 'vitest'
import { messagingKeys } from '@/features/messaging/keys'
import { keysFor } from '@/features/messaging/live'
import { makeConversation } from '@/test/messaging'
import { assistantKeys } from './keys'

const created = {
  type: 'message.created',
  conversationId: 'c1',
  messageId: 'm1',
  parentId: null,
  ticketId: null,
  spaceId: null,
} as const

test('an open chat is read again while it has no title, as its first message gives it one', () => {
  const client = new QueryClient()
  const key = messagingKeys.conversation('c1')
  client.setQueryData(key, makeConversation({ id: 'c1', kind: 'dm', chat: true, title: null }))
  expect(keysFor(client, created)).toEqual(expect.arrayContaining([key, assistantKeys.chats]))
  client.setQueryData(key, makeConversation({ id: 'c1', kind: 'dm', chat: true, title: 'Da' }))
  expect(keysFor(client, created)).not.toContainEqual(key)
})
