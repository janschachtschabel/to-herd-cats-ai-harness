import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import type { SpaceRole } from '@/lib/api'
import { SpaceMailboxes } from './SpaceMailboxes'

const TEAM = makeMailbox({
  id: 'box-team',
  ownership: 'space',
  space_id: 'space-1',
  label: 'Support',
  address: 'support@example.com',
})

async function render(role: SpaceRole, box = TEAM) {
  const mocked = mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes': page([box]),
    'PATCH /api/mailboxes/:id': (call) => ({
      ...box,
      intake: (call.body as { intake: boolean }).intake,
      version: 2,
    }),
  })
  const space = makeSpace({ id: 'space-1', my_role: role })
  const { user } = await renderWithRouter(<SpaceMailboxes space={space} />)
  return { mocked, user }
}

const WARNING =
  'Eingeschaltet wird jede neue Mail in diesem Postfach zu einem Ticket dieses Bereichs, ' +
  'Antworten zu Nachrichten an ihrem Ticket. Alle, die in diesem Bereich Tickets lesen, ' +
  'lesen dann diese Post. Mails, die vor dem Einschalten ankamen, werden nicht nachgeholt.'

describe('the intake switch', () => {
  test('says in words that incoming mail becomes tickets every reader of the space reads, and nothing before is taken', async () => {
    const { mocked, user } = await render('moderator')
    const row = await screen.findByRole('listitem', { name: 'Support' })
    expect(within(row).getByText(WARNING)).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Eingang einschalten …' }))
    const dialog = await screen.findByRole('alertdialog')
    expect(within(dialog).getByText(WARNING)).toBeInTheDocument()
    expect(mocked.find('PATCH', '/api/mailboxes/box-team')).toHaveLength(0)
    await user.click(within(dialog).getByRole('button', { name: 'Einschalten' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-team')[0]?.body).toEqual({
        intake: true,
        version: 1,
      }),
    )
  })

  test('an editor sees the mailbox but no switch', async () => {
    await render('editor')
    const row = await screen.findByRole('listitem', { name: 'Support' })
    expect(within(row).queryByText('Eingang als Tickets')).toBeNull()
    expect(within(row).queryByRole('button', { name: /Eingang/ })).toBeNull()
    expect(within(row).queryByRole('button', { name: 'Trennen' })).toBeNull()
  })

  test('a viewer reads no team mail (as the server): no section, nothing asked', async () => {
    const { mocked } = await render('viewer')
    await waitFor(() => expect(mocked.find('GET', '/api/auth/me')).not.toHaveLength(0))
    expect(screen.queryByRole('heading', { name: 'Team-Postfächer' })).toBeNull()
    expect(screen.queryByText('Dieser Bereich hat noch kein Team-Postfach.')).toBeNull()
    expect(mocked.find('GET', '/api/mailboxes')).toHaveLength(0)
  })

  test('switched on, it says since when and is switched off at once', async () => {
    const { mocked, user } = await render(
      'moderator',
      makeMailbox({ ...TEAM, intake: true, intake_since: '2026-12-01T08:00:00Z' }),
    )
    const row = await screen.findByRole('listitem', { name: 'Support' })
    expect(within(row).getByText('Eingehende Mails werden zu Tickets.')).toBeInTheDocument()
    expect(within(row).getByText(/Eingeschaltet seit/)).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Eingang ausschalten' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-team')[0]?.body).toEqual({
        intake: false,
        version: 1,
      }),
    )
  })

  test('her own mailbox has no intake switch', async () => {
    await render('moderator', makeMailbox({ space_id: null }))
    expect(
      await screen.findByText('Dieser Bereich hat noch kein Team-Postfach.'),
    ).toBeInTheDocument()
  })
})
