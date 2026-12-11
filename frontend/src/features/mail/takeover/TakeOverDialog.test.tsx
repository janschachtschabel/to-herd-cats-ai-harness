import { screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeConversation } from '@/test/messaging'
import { renderWithRouter } from '@/test/withRouter'
import { TakeOverDialog } from './TakeOverDialog'

/** Review M11 task 16, R16-6: spaces and channels come in pages; the dialog reaches
 *  the rest, also when the first page offers nothing. */
test('a space on a later page is reached by „Mehr laden“', async () => {
  const mocked = mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/spaces': (call) =>
      call.query.get('cursor') === 'next'
        ? page([makeSpace({ id: 'space-2', name: 'Support', my_role: 'editor' })])
        : page([makeSpace({ id: 'space-1', name: 'Lesen', my_role: 'viewer' })], 'next'),
    'POST /api/mailboxes/:id/messages/:remote/ticket': () => ({
      ticket_number: 7,
      ticket_key: 'HC-7',
      conversation_id: null,
    }),
  })
  const { user } = await renderWithRouter(
    <TakeOverDialog kind="ticket" mailboxId="box-1" remoteId="u1" onClose={() => {}} />,
  )
  await user.click(await screen.findByRole('button', { name: 'Mehr laden' }))
  const select = await screen.findByRole('combobox', { name: 'Bereich' })
  expect(select).toHaveValue('space-2')
  await user.click(screen.getByRole('button', { name: 'Übernehmen' }))
  await waitFor(() =>
    expect(mocked.find('POST', '/api/mailboxes/box-1/messages/u1/ticket')[0]?.body).toEqual({
      space_id: 'space-2',
    }),
  )
})

test('a channel on a later page is offered beside the first page’s', async () => {
  mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/channels': (call) =>
      call.query.get('cursor') === 'next'
        ? page([makeConversation({ id: 'c-2', name: 'zwei', can_post: true })])
        : page([makeConversation({ id: 'c-1', name: 'eins', can_post: true })], 'next'),
  })
  const { user } = await renderWithRouter(
    <TakeOverDialog kind="thread" mailboxId="box-1" remoteId="u1" onClose={() => {}} />,
  )
  await screen.findByRole('option', { name: 'eins' })
  expect(screen.queryByRole('option', { name: 'zwei' })).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Mehr laden' }))
  expect(await screen.findByRole('option', { name: 'zwei' })).toBeInTheDocument()
})
