import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { renderApp } from '@/test/render'
import { apiError, makeMe, mockApi } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { chatApi, ID } from '@/test/chat'

const leadsTo = (link: HTMLElement, to: string) => expect(link).toHaveAttribute('href', to)

describe('the AI chat switched off or without a model', () => {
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
})
