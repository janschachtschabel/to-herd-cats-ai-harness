import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeFile } from '@/test/nodeFile'
import { renderApp } from '@/test/render'
import { apiError, makeAttachment } from '@/test/api'
import { chat, chatApi, ID } from '@/test/chat'

describe('the AI chat', () => {
  test(
    'the start says what it can do; an example goes into the field, to be read over',
    { timeout: 20_000 },
    async () => {
      const api = chatApi()
      const { user, router } = await renderApp('/chat')
      expect(
        await screen.findByText(
          'Wissen durchsuchen, Seiten und Dateien lesen, Word- und Excel-Dateien erstellen',
        ),
      ).toBeVisible()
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
    expect(
      screen.queryByText(
        'Wissen durchsuchen, Seiten und Dateien lesen, Word- und Excel-Dateien erstellen',
      ),
    ).toBeNull()
    expect(screen.queryByLabelText('Dateien anfügen', { selector: 'input' })).toBeNull()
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

  test('the examples follow what the server says is usable', async () => {
    chatApi({ areas: ['tickets'] })
    await renderApp('/chat')
    expect(await screen.findByRole('button', { name: /Welche Tickets/ })).toBeVisible()
    for (const name of [/unserem Wissen/, /letzten E-Mails/, /Welche Agenten/])
      expect(screen.queryByRole('button', { name })).toBeNull()
  })

  test('an address of the conversation leads into the chat', async () => {
    chatApi()
    const { router } = await renderApp(`/c/${ID}`)
    await waitFor(() => expect(router.state.location.pathname).toBe(`/chat/${ID}`))
  })
})
