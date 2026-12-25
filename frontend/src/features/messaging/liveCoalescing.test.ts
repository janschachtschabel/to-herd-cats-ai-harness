import { QueryClient } from '@tanstack/react-query'
import { afterEach, describe, expect, test, vi } from 'vitest'
import { agentKeys } from '@/features/agents/keys'
import { assistantKeys } from '@/features/assistant/keys'
import { messagingKeys } from './keys'
import { COALESCE_MS, createCoalescer } from './live'

describe('coalescing', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  test('a burst of events refreshes each query once per window', () => {
    vi.useFakeTimers()
    const client = new QueryClient()
    const spy = vi.spyOn(client, 'invalidateQueries').mockResolvedValue()
    const coalescer = createCoalescer(client)
    for (let i = 0; i < 20; i++) {
      coalescer.add({
        type: 'message.created',
        conversationId: 'a',
        messageId: `m${i}`,
        parentId: null,
        ticketId: null,
        spaceId: null,
      })
      coalescer.add({
        type: 'conversation.read',
        conversationId: 'a',
        messageId: null,
        parentId: null,
        ticketId: null,
        spaceId: null,
      })
    }
    expect(spy).not.toHaveBeenCalled()
    vi.advanceTimersByTime(COALESCE_MS)
    const keys = spy.mock.calls.map(([filters]) => JSON.stringify(filters?.queryKey))
    expect(keys.sort()).toEqual(
      [
        messagingKeys.dms,
        assistantKeys.chats,
        messagingKeys.unread,
        messagingKeys.readPosition('a'),
        messagingKeys.messages('a'),
        messagingKeys.message('a'),
        agentKeys.runs,
        agentKeys.allRunEvents,
      ]
        .map((key) => JSON.stringify(key))
        .sort(),
    )
    spy.mockClear()
    coalescer.add({
      type: 'activity.changed',
      conversationId: null,
      messageId: null,
      parentId: null,
      ticketId: null,
      spaceId: null,
    })
    vi.advanceTimersByTime(COALESCE_MS)
    expect(spy).toHaveBeenCalledTimes(2) // a new window after the last (activity, proposals)
    coalescer.add({
      type: 'activity.changed',
      conversationId: null,
      messageId: null,
      parentId: null,
      ticketId: null,
      spaceId: null,
    })
    coalescer.stop()
    vi.advanceTimersByTime(COALESCE_MS)
    expect(spy).toHaveBeenCalledTimes(2) // stopped: nothing more
  })
})
