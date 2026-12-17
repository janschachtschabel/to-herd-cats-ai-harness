import { screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, test } from 'vitest'
import type { Conversation, Message, SpaceRole } from '@/lib/api'
import { type Call, makeEntry, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeConversation, makeMessage, shellRoutes, written } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { clearPending } from './conversation/pending'

const me = makeMe(['directory.read'])
const mine = { type: 'user' as const, id: me.user.id, name: me.user.name }

afterEach(() => clearPending())

function conversationApi({
  conversation,
  messages,
  role = 'viewer',
  extra = {},
}: {
  conversation: Conversation
  messages: Message[]
  role?: SpaceRole
  extra?: Record<string, unknown>
}) {
  const space = makeSpace({ id: 'space-1', name: 'Handbuch', my_role: role })
  return mockApi({
    ...shellRoutes(me, [space]),
    'GET /api/spaces/:id': space,
    'GET /api/conversations/:id': conversation,
    'GET /api/conversations/:id/messages': page(messages),
    'POST /api/conversations/:id/read': { status: 204 },
    ...(extra as Record<string, object>),
  })
}

describe('conversation', () => {
  test('the mention picker inserts the structured mention and sends its id', async () => {
    const channel = makeConversation()
    const lea = makeEntry({ name: 'Lea Löwe' })
    const api = conversationApi({
      conversation: channel,
      messages: [],
      extra: {
        'GET /api/directory': (call: Call) =>
          page(
            call.query.get('type') !== 'group' && 'lea löwe'.includes(call.query.get('q') ?? '')
              ? [lea]
              : [],
          ),
        'POST /api/conversations/:id/messages': (call: Call) => {
          const body = call.body as { body_md: string; client_id: string }
          const stored = makeMessage({ conversation_id: channel.id, author: mine, ...body })
          return { status: 201, body: written(stored, [lea.id]) }
        },
      },
    })
    const { user } = await renderApp(`/c/${channel.id}`)
    const box = await screen.findByRole('combobox', { name: 'Nachricht an #allgemein' })
    expect(box).toHaveAttribute('aria-expanded', 'false')
    await user.type(box, 'Frage an @le')
    const option = await screen.findByRole('option', { name: 'Lea Löwe' })
    expect(option).toHaveAttribute('aria-selected', 'true')
    expect(box).toHaveAttribute('aria-expanded', 'true')
    expect(box).toHaveAttribute('aria-autocomplete', 'list')
    await user.keyboard('{Enter}')
    expect(box).toHaveAttribute('aria-expanded', 'false')
    expect(box).toHaveValue(`Frage an @[Lea Löwe](user:${lea.id}) `)
    await user.type(box, 'bitte{Enter}')
    await waitFor(() =>
      expect(api.find('POST', `/api/conversations/${channel.id}/messages`)).toHaveLength(1),
    )
    const sent = api.find('POST', `/api/conversations/${channel.id}/messages`)[0]!.body as {
      body_md: string
      mentions: string[]
    }
    expect(sent.mentions).toEqual([lea.id])
    expect(sent.body_md).toBe(`Frage an @[Lea Löwe](user:${lea.id}) bitte`)
    expect(
      await screen.findByText('Nicht benachrichtigt: Lea Löwe – kann dieses Gespräch nicht sehen.'),
    ).toBeInTheDocument()
  })

  test("the mention picker offers only people who can see the channel's space", async () => {
    const channel = makeConversation()
    const api = conversationApi({
      conversation: channel,
      messages: [],
      extra: { 'GET /api/directory': page([makeEntry({ name: 'Lea Löwe' })]) },
    })
    const { user } = await renderApp(`/c/${channel.id}`)
    await user.type(await screen.findByRole('combobox', { name: 'Nachricht an #allgemein' }), '@le')
    await screen.findByRole('option', { name: 'Lea Löwe' })
    expect(api.find('GET', '/api/directory').at(-1)!.query.get('space_id')).toBe('space-1')
  })

  test('in a direct message the mention picker offers its other participants only', async () => {
    const dm = makeConversation({
      kind: 'dm',
      space_id: null,
      name: null,
      participants: [
        { id: me.user.id, name: me.user.name, is_active: true },
        { id: 'jan', name: 'Jan Jansen', is_active: true },
        { id: 'jo', name: 'Jo Gone', is_active: false },
      ],
    })
    const api = conversationApi({ conversation: dm, messages: [] })
    const { user } = await renderApp(`/c/${dm.id}`)
    await user.type(await screen.findByRole('combobox', { name: /Nachricht an/ }), '@j')
    expect(await screen.findByRole('option', { name: 'Jan Jansen' })).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: 'Jo Gone' })).toBeNull()
    expect(screen.queryByRole('option', { name: me.user.name })).toBeNull()
    expect(api.find('GET', '/api/directory')).toHaveLength(0)
  })
})
