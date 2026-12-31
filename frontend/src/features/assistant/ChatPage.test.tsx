import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeFile } from '@/test/nodeFile'
import { renderApp } from '@/test/render'
import { apiError, makeAttachment, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeConversation, makeMessage, shellRoutes, written } from '@/test/messaging'
import type { Area } from './queries'

const ID = '00000000-0000-7000-8000-00000000c4a7'
const AREAS: Area[] = ['wiki']
const chat = {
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

function chatApi(given: Given = {}) {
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
const leadsTo = (link: HTMLElement, to: string) => expect(link).toHaveAttribute('href', to)
type Sent = { body_md: string }

describe('the AI chat', () => {
  test(
    'the start says what it can do; an example goes into the field, to be read over',
    { timeout: 20_000 },
    async () => {
      const api = chatApi()
      const { user, router } = await renderApp('/chat')
      expect(await screen.findByText('Wissen durchsuchen, Seiten und Dateien lesen')).toBeVisible()
      expect(screen.queryByText('E-Mails lesen und Antworten entwerfen')).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /letzten E-Mails/ })).not.toBeInTheDocument()
      const nav = screen.getByRole('navigation', { name: 'Hauptnavigation' })
      expect(within(nav).getByRole('link', { name: 'KI-Chat' })).toHaveAttribute('href', '/chat')
      const field = screen.getByRole('textbox', { name: 'Nachricht an den KI-Chat' })
      expect(field).toHaveValue('')
      await user.click(screen.getByRole('button', { name: /Was steht in unserem Wissen/ }))
      expect(field).toHaveFocus()
      await user.keyboard('Lager')
      expect(field).toHaveValue('Was steht in unserem Wissen über Lager')
      expect(router.state.location.pathname).toBe('/chat')
      expect(api.find('POST', '/api/assistant/chats')).toHaveLength(0)
      await user.clear(field)
    },
  )

  test('the first message makes the chat; without one there is none', async () => {
    const api = chatApi()
    const { user, router } = await renderApp('/chat')
    const field = await screen.findByRole('textbox', { name: 'Nachricht an den KI-Chat' })
    await user.click(screen.getByRole('button', { name: 'Neuer Chat' }))
    expect(field).toHaveFocus()
    expect(api.find('POST', '/api/assistant/chats')).toHaveLength(0)
    await user.keyboard('Was ist neu?{Enter}')
    await waitFor(() => expect(router.state.location.pathname).toBe(`/chat/${ID}`))
    expect(api.find('POST', '/api/assistant/chats')).toHaveLength(1)
    await waitFor(() =>
      expect(api.find('POST', `/api/conversations/${ID}/messages`)[0]?.body).toMatchObject({
        body_md: 'Was ist neu?',
      }),
    )
    const open = await screen.findByRole('textbox', { name: 'Nachricht an den KI-Chat' })
    await waitFor(() => expect(open).toHaveFocus())
    expect(open).toHaveValue('')
  })

  test('a chat that could not be made keeps what was written', async () => {
    chatApi({ extra: { 'POST /api/assistant/chats': apiError(409, 'assistant.switched_off') } })
    const { user, router } = await renderApp('/chat')
    const field = await screen.findByRole('textbox', { name: 'Nachricht an den KI-Chat' })
    await user.type(field, 'Was ist neu?{Enter}')
    expect(await screen.findByRole('alert')).toBeInTheDocument()
    expect(field).toHaveValue('Was ist neu?')
    expect(router.state.location.pathname).toBe('/chat')
    await user.clear(field)
  })

  test('„Neuer Chat“ leads from an open chat to the start, the cursor in the field', async () => {
    const api = chatApi()
    const { user, router } = await renderApp(`/chat/${ID}`)
    await user.click(await screen.findByRole('button', { name: 'Neuer Chat' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/chat'))
    await waitFor(() =>
      expect(screen.getByRole('textbox', { name: 'Nachricht an den KI-Chat' })).toHaveFocus(),
    )
    expect(api.find('POST', '/api/assistant/chats')).toHaveLength(0)
  })

  test('nobody else reads along, so the field offers to mention no one', async () => {
    chatApi()
    await renderApp(`/chat/${ID}`)
    await screen.findByRole('textbox', { name: 'Nachricht an den KI-Chat' })
    expect(screen.queryByText(/erwähnt jemanden/)).not.toBeInTheDocument()
  })

  test('a model without tools: the start says so and promises nothing it cannot do', async () => {
    chatApi({ withoutTools: true, areas: [] })
    await renderApp('/chat')
    expect(await screen.findByText(/kann in der App nichts nachschlagen/)).toBeVisible()
    expect(screen.queryByText('Wissen durchsuchen, Seiten und Dateien lesen')).toBeNull()
    expect(screen.queryByLabelText('Dateien anfügen', { selector: 'input' })).toBeNull()
  })

  test('on, but no model assigned: a manager sees the way to the assignments and no error', async () => {
    const api = mockApi({
      ...shellRoutes(makeMe(['agent.manage'], { id: 'user-me' })),
      'GET /api/assistant': {
        available: false,
        can_set_up: true,
        has_model: false,
        has_chats: false,
        agent_id: null,
        name: null,
        areas: [],
        without_tools: false,
      },
      'GET /api/assistant/chats': apiError(404, 'assistant.not_found'),
    })
    await renderApp('/chat')
    leadsTo(
      await screen.findByRole('link', { name: 'Zu den Zuordnungen' }),
      '/admin/ai/assignments',
    )
    await waitFor(() => expect(api.find('GET', '/api/assistant/chats')).not.toHaveLength(0))
    expect(await screen.findByText('Noch kein Chat.')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  test('a document goes into one’s own space and into the message as a link', async () => {
    const attachment = makeAttachment({
      id: 'file-1',
      filename: 'Preise [neu].csv',
      conversion: {
        state: 'done',
        error_code: null,
        truncated: false,
        converted_at: null,
        version: 1,
      },
    })
    const api = chatApi({
      extra: {
        'POST /api/spaces/:id/files/page': { page_id: 'loose', title: 'Ablage', no_ai: false },
        'POST /api/pages/:id/attachments': { status: 201, body: attachment },
      },
    })
    const { user } = await renderApp(`/chat/${ID}`)
    const field = await screen.findByRole('textbox', { name: 'Nachricht an den KI-Chat' })
    await user.clear(field) // the draft an earlier test left
    await user.type(field, 'Was ist neu?')
    const pick = screen.getByLabelText('Dateien anfügen', { selector: 'input' })
    fireEvent.change(pick, { target: { files: [makeFile('Preise [neu].csv')] } })
    expect(await screen.findByText('Bereit, die KI kann sie lesen')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Senden' }))
    await waitFor(() =>
      expect(api.find('POST', `/api/conversations/${ID}/messages`)[0]?.body).toMatchObject({
        body_md: 'Was ist neu?\n\n[Preise (neu).csv](/api/attachments/file-1)',
      }),
    )
    expect(api.find('POST', '/api/spaces/space-own/files/page')).toHaveLength(1)
    await waitFor(() =>
      expect(screen.queryByRole('list', { name: 'Angefügte Dateien' })).not.toBeInTheDocument(),
    )
  })

  test('files dropped anywhere on the chat are attached, never opened by the browser', async () => {
    const api = chatApi({
      extra: {
        'POST /api/spaces/:id/files/page': { page_id: 'loose', title: 'Ablage', no_ai: true },
        'POST /api/pages/:id/attachments': {
          status: 201,
          body: makeAttachment({ id: 'file-2', filename: 'Plan.txt' }),
        },
      },
    })
    await renderApp(`/chat/${ID}`)
    const title = await screen.findByRole('heading', { level: 1, name: chat.title ?? '' })
    const dropped = { dataTransfer: { files: [makeFile('Plan.txt')], types: ['Files'] } }
    expect(fireEvent.dragOver(title, dropped)).toBe(false) // the browser's own way is off
    expect(fireEvent.drop(title, dropped)).toBe(false)
    expect(await screen.findByText('Plan.txt')).toBeInTheDocument()
    await waitFor(() => expect(api.find('POST', '/api/pages/loose/attachments')).toHaveLength(1))
    expect(await screen.findByText(/gesperrt/)).toBeInTheDocument()
  })

  test('renaming sends the version; deleting asks and leads back to the start', async () => {
    const api = chatApi({
      extra: {
        'PATCH /api/assistant/chats/:id': { ...chat, title: 'Retouren', version: 4 },
        'DELETE /api/assistant/chats/:id': { status: 204 },
      },
    })
    const { user, router } = await renderApp(`/chat/${ID}`)
    await user.click(await screen.findByRole('button', { name: 'Chat umbenennen' }))
    const dialog = await screen.findByRole('dialog', { name: 'Chat umbenennen' })
    await user.clear(within(dialog).getByLabelText('Name'))
    await user.type(within(dialog).getByLabelText('Name'), 'Retouren')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/assistant/chats/${ID}`)[0]?.body).toEqual({
        title: 'Retouren',
        version: 3,
      }),
    )
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: 'Chat löschen' }))
    const asking = await screen.findByRole('alertdialog', { name: 'Diesen Chat löschen?' })
    expect(api.find('DELETE', `/api/assistant/chats/${ID}`)).toHaveLength(0)
    await user.click(within(asking).getByRole('button', { name: 'Chat löschen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/chat'))
    await waitFor(() =>
      expect(screen.getByRole('heading', { level: 1, name: 'KI-Chat' })).toHaveFocus(),
    )
  })

  test('a chat the AI still works in is not deleted, and says why', async () => {
    chatApi({ extra: { 'DELETE /api/assistant/chats/:id': apiError(409, 'assistant.chat_busy') } })
    const { user } = await renderApp(`/chat/${ID}`)
    await user.click(await screen.findByRole('button', { name: 'Chat löschen' }))
    const asking = await screen.findByRole('alertdialog')
    await user.click(within(asking).getByRole('button', { name: 'Chat löschen' }))
    expect(await within(asking).findByText(/Die KI arbeitet noch/)).toBeInTheDocument()
  })

  test('switched off: no new chat, the old ones stay readable and say so', async () => {
    chatApi({ available: false })
    await renderApp(`/chat/${ID}`)
    expect(await screen.findByText(/Du kannst diesen Chat lesen/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Neuer Chat' })).not.toBeInTheDocument()
    const nav = screen.getByRole('navigation', { name: 'Hauptnavigation' })
    // The way to them stays as well.
    leadsTo(await within(nav).findByRole('link', { name: 'KI-Chat' }), '/chat')
  })

  test('without a model: the chat is read and deleted, and says why nothing can be written', async () => {
    const api = chatApi({
      available: false,
      hasModel: false,
      areas: [],
      extra: {
        'GET /api/auth/me': makeMe([], { id: 'user-me' }),
        'DELETE /api/assistant/chats/:id': { status: 204 },
      },
    })
    const { user } = await renderApp(`/chat/${ID}`)
    expect(
      await screen.findAllByText(/lesen und löschen, aber nicht weiterschreiben/),
    ).toHaveLength(1)
    expect(screen.queryByRole('textbox', { name: 'Nachricht an den KI-Chat' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Chat umbenennen' })).toBeNull()
    const nav = screen.getByRole('navigation', { name: 'Hauptnavigation' })
    leadsTo(await within(nav).findByRole('link', { name: 'KI-Chat' }), '/chat')
    await user.click(screen.getByRole('button', { name: 'Chat löschen' }))
    const asking = await screen.findByRole('alertdialog')
    await user.click(within(asking).getByRole('button', { name: 'Chat löschen' }))
    await waitFor(() => expect(api.find('DELETE', `/api/assistant/chats/${ID}`)).toHaveLength(1))
    expect(
      await screen.findByText(/Deine bisherigen Chats kannst du lesen und löschen/),
    ).toBeVisible()
  })

  test('the examples follow what the server says is usable', async () => {
    chatApi({ areas: ['tickets'] })
    await renderApp('/chat')
    expect(await screen.findByRole('button', { name: /Welche Tickets/ })).toBeVisible()
    for (const name of [/unserem Wissen/, /letzten E-Mails/, /Welche Agenten/])
      expect(screen.queryByRole('button', { name })).toBeNull()
  })

  test('switched off: a manager sees the way to switch it on', async () => {
    chatApi({ available: false, canSetUp: true })
    await renderApp('/chat')
    leadsTo(await screen.findByRole('link', { name: 'KI-Chat einstellen' }), '/admin/assistant')
  })

  test('switched off and no chat ever held: no entry leads there', async () => {
    const api = chatApi({ available: false, hasChats: false })
    await renderApp('/spaces')
    const nav = await screen.findByRole('navigation', { name: 'Hauptnavigation' })
    await waitFor(() => expect(api.find('GET', '/api/assistant')).not.toHaveLength(0))
    expect(within(nav).queryByRole('link', { name: 'KI-Chat' })).not.toBeInTheDocument()
  })

  test('an address of the conversation leads into the chat', async () => {
    chatApi()
    const { router } = await renderApp(`/c/${ID}`)
    await waitFor(() => expect(router.state.location.pathname).toBe(`/chat/${ID}`))
  })
})
