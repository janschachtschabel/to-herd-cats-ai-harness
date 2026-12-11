import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeDraft, makeMailRef } from '@/test/mail'
import { makeConversation, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { makeTicket, STATUSES } from '@/test/tickets'

const space = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'editor' })
const thread = makeConversation({ kind: 'thread_ticket', name: null, space_id: 'space-1' })

function api(refs: object[], extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(makeMe(['mail.connect']), [space]),
    'GET /api/spaces/:id': space,
    'GET /api/tickets/:number': makeTicket({
      reporter: { type: 'system', id: '00000000-0000-0000-0000-000000000000', name: null },
    }),
    'GET /api/spaces/:id/ticket-statuses': page(STATUSES),
    'GET /api/tickets/:number/thread': thread,
    'GET /api/tickets/:number/pages': page([]),
    'GET /api/tickets/:number/mail-refs': page(refs),
    'GET /api/conversations/:id/messages': page([]),
    'POST /api/conversations/:id/read': { status: 204 },
    ...extra,
  })
}

describe('a ticket’s mail', () => {
  test('the intake is named as reporter; the original opens only where she may', async () => {
    api([
      makeMailRef(),
      makeMailRef({ id: 'ref-2', can_open: false, mailbox_id: null, remote_id: null }),
    ])
    await renderApp('/tickets/42')
    const fields = await screen.findByRole('complementary', { name: 'Felder des Tickets' })
    expect(within(fields).getByText('E-Mail-Eingang')).toBeInTheDocument()
    const section = await screen.findByRole('region', { name: 'Aus E-Mail' })
    const open = within(section).getByRole('link', { name: 'Original öffnen' })
    expect(open).toHaveAttribute('href', '/mail?mailbox=box-1&mail=7-1')
    expect(within(section).getAllByRole('button', { name: 'Antworten' })).toHaveLength(1)
    expect(
      within(section).getByText('Das Postfach dieser Mail kannst du nicht öffnen.'),
    ).toBeInTheDocument()
  })

  test('answering makes a draft tied to the ticket and opens it', async () => {
    const mocked = api([makeMailRef()], {
      'POST /api/mailboxes/:id/messages/:remote/reply': makeDraft({ id: 'draft-9' }),
    })
    const { user, router } = await renderApp('/tickets/42')
    const section = await screen.findByRole('region', { name: 'Aus E-Mail' })
    await user.click(within(section).getByRole('button', { name: 'Antworten' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/mail'))
    expect(router.state.location.search).toMatchObject({ draft: 'draft-9', mailbox: 'box-1' })
    const [call] = mocked.find('POST', '/api/mailboxes/box-1/messages/7-1/reply')
    expect(call!.body).toEqual({ all: false, mail_ref_id: 'ref-1' })
  })

  test('no section without mail', async () => {
    const mocked = api([])
    await renderApp('/tickets/42')
    await screen.findByRole('complementary', { name: 'Felder des Tickets' })
    await waitFor(() => expect(mocked.find('GET', '/api/tickets/42/mail-refs')).toHaveLength(1))
    expect(screen.queryByRole('region', { name: 'Aus E-Mail' })).toBeNull()
  })
})
