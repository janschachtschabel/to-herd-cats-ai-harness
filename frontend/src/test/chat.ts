import { makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeConversation, makeMessage, shellRoutes, written } from '@/test/messaging'
import type { Area } from '@/features/assistant/queries'

/** The API of the AI chat as its tests need it: one person, her own space and one chat. */
type Sent = { body_md: string }

export const ID = '00000000-0000-7000-8000-00000000c4a7'
const AREAS: Area[] = ['wiki']
export const chat = {
  id: ID,
  title: 'Rücksendungen',
  created_at: '2026-12-25T10:00:00Z',
  last_message_at: '2026-12-25T10:05:00Z',
  version: 3,
}

interface Given {
  available?: boolean
  canSetUp?: boolean
  withoutTools?: boolean
  areas?: Area[]
  hasModel?: boolean
  hasChats?: boolean
  extra?: Record<string, unknown>
}

export function chatApi(given: Given = {}) {
  const me = makeMe(['ai.use'], { id: 'user-me' })
  const own = makeSpace({
    id: 'space-own',
    kind: 'personal',
    owner_user_id: 'user-me',
    name: 'Mia',
  })
  return mockApi({
    ...shellRoutes(me, [own]),
    'GET /api/assistant': {
      available: given.available ?? true,
      can_set_up: given.canSetUp ?? false,
      has_model: given.hasModel ?? true,
      has_chats: given.hasChats ?? true,
      agent_id: 'agent-chat',
      name: 'KI-Chat',
      areas: given.areas ?? AREAS,
      without_tools: given.withoutTools ?? false,
    },
    'GET /api/assistant/chats': page([chat]),
    'POST /api/assistant/chats': { status: 201, body: chat },
    'GET /api/conversations/:id': makeConversation({
      id: ID,
      kind: 'dm',
      space_id: null,
      name: null,
      chat: true,
      title: chat.title,
      version: 3,
      can_post: given.available ?? true,
    }),
    'GET /api/conversations/:id/messages': page([]),
    'GET /api/agent-runs': page([]),
    'POST /api/conversations/:id/messages': (call: Call) => ({
      status: 201,
      body: written(makeMessage({ conversation_id: ID, body_md: (call.body as Sent).body_md })),
    }),
    ...given.extra,
  } as Parameters<typeof mockApi>[0])
}
