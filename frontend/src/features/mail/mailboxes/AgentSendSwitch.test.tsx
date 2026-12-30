import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import type { Mailbox } from '../queries'
import { Mailboxes } from './Mailboxes'
import { SpaceMailboxes } from './SpaceMailboxes'

const MINE = makeMailbox({ id: 'box-1', label: 'Arbeit', ai_access: true })
const TEAM = makeMailbox({
  id: 'box-1',
  ownership: 'space',
  space_id: 'space-1',
  label: 'Support',
})
const CAREFUL = /gehen E-Mails hinaus, die vorher kein Mensch gelesen hat/

function api(box: Mailbox, extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes': page([box]),
    'GET /api/mail/apps': page([]),
    'PATCH /api/mailboxes/:id': { ...box, agents_send: true, version: 2 },
    ...extra,
  })
}

describe('agents sending without asking', () => {
  test('her own mailbox: a warning stands there and is confirmed before it is on', async () => {
    const mocked = api(MINE)
    const { user } = await renderWithRouter(<Mailboxes />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(within(row).getByText('Vor jeder E-Mail fragt der Agent erst nach.')).toBeInTheDocument()
    expect(within(row).getByText(CAREFUL)).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Senden ohne Nachfrage erlauben …' }))
    const dialog = await screen.findByRole('alertdialog')
    expect(within(dialog).getByText(CAREFUL)).toBeInTheDocument()
    expect(mocked.find('PATCH', '/api/mailboxes/box-1')).toHaveLength(0)
    await user.click(within(dialog).getByRole('button', { name: 'Trotzdem erlauben' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-1')[0]?.body).toEqual({
        agents_send: true,
        version: 1,
      }),
    )
  })

  test('her own mailbox closed to her agents offers nothing to allow', async () => {
    api(makeMailbox({ ...MINE, ai_access: false }))
    await renderWithRouter(<Mailboxes />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(within(row).getByText('Für meine Agenten')).toBeInTheDocument()
    expect(within(row).queryByText('Senden ohne Nachfrage')).toBeNull()
  })

  test('switched on, it goes off at once', async () => {
    const mocked = api(makeMailbox({ ...MINE, agents_send: true }))
    const { user } = await renderWithRouter(<Mailboxes />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.click(within(row).getByRole('button', { name: 'Wieder nachfragen lassen' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-1')[0]?.body).toEqual({
        agents_send: false,
        version: 1,
      }),
    )
  })

  test('a team mailbox: its moderator allows it', async () => {
    api(TEAM)
    await renderWithRouter(
      <SpaceMailboxes space={makeSpace({ id: 'space-1', my_role: 'moderator' })} />,
    )
    const row = await screen.findByRole('listitem', { name: 'Support' })
    expect(within(row).getByText(/für alle Agenten, die in diesem Bereich/)).toBeInTheDocument()
    expect(
      within(row).getByRole('button', { name: 'Senden ohne Nachfrage erlauben …' }),
    ).toBeInTheDocument()
  })

  test('for an editor of the space there is no switch', async () => {
    api(TEAM)
    await renderWithRouter(
      <SpaceMailboxes space={makeSpace({ id: 'space-1', my_role: 'editor' })} />,
    )
    const row = await screen.findByRole('listitem', { name: 'Support' })
    expect(within(row).queryByText('Senden ohne Nachfrage')).toBeNull()
  })

  test('a refusal is said in the question itself', async () => {
    api(MINE, { 'PATCH /api/mailboxes/:id': apiError(422, 'mailbox.agents_send_needs_access') })
    const { user } = await renderWithRouter(<Mailboxes />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.click(within(row).getByRole('button', { name: 'Senden ohne Nachfrage erlauben …' }))
    const dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Trotzdem erlauben' }))
    expect(
      await within(dialog).findByText(/Öffne das Postfach zuerst für deine Agenten/),
    ).toBeInTheDocument()
  })
})
