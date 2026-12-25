import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import type { Permission } from '@/lib/api'
import type { Mailbox } from '../queries'
import { Mailboxes } from './Mailboxes'
import { SpaceMailboxes } from './SpaceMailboxes'

const MINE = makeMailbox({ id: 'box-1', label: 'Arbeit' })

const WARNING =
  'Eingeschaltet darf ein Agent, den du fragst, in diesem Postfach suchen und Mails lesen, ' +
  'aber nur in deiner Direktnachricht allein mit ihm oder in einer eigenen Aufgabe für Agenten (unter „Automatische Aufgaben“). ' +
  'Was er dort liest, bleibt bei dir: Alles, was er danach anderswo schreiben will, wartet ' +
  'auf deine Freigabe. Mails schreiben Fremde; der Agent folgt ihren Anweisungen nicht.'

async function render(box: Mailbox = MINE, permissions: Permission[] = ['mail.connect']) {
  const mocked = mockApi({
    'GET /api/auth/me': makeMe(permissions),
    'GET /api/mailboxes': page([box]),
    'GET /api/mail/apps': page([]),
    'PATCH /api/mailboxes/:id': (call) => ({
      ...box,
      ai_access: (call.body as { ai_access: boolean }).ai_access,
      version: 2,
    }),
  })
  const { user } = await renderWithRouter(<Mailboxes />)
  return { mocked, user }
}

describe('her mailbox opened to her agents', () => {
  test('says in words where agents read and that what they read stays hers, and asks first', async () => {
    const { mocked, user } = await render()
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(within(row).getByText('Deine Agenten lesen dieses Postfach nicht.')).toBeInTheDocument()
    expect(within(row).getByText(WARNING)).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Für Agenten öffnen …' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByText(WARNING)).toBeInTheDocument()
    expect(mocked.find('PATCH', '/api/mailboxes/box-1')).toHaveLength(0)
    await user.click(within(dialog).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-1')[0]?.body).toEqual({
        ai_access: true,
        version: 1,
      }),
    )
  })

  test('opened, it is closed at once', async () => {
    const { mocked, user } = await render(makeMailbox({ ...MINE, ai_access: true }))
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(within(row).getByText('Deine Agenten dürfen dieses Postfach lesen.')).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Für Agenten schließen' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-1')[0]?.body).toEqual({
        ai_access: false,
        version: 1,
      }),
    )
  })

  test('without mail.connect there is no switch', async () => {
    await render(MINE, [])
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(within(row).queryByText('Für meine Agenten')).toBeNull()
  })

  test('a team mailbox has no such switch, even for its moderator', async () => {
    const team = makeMailbox({
      id: 'box-team',
      ownership: 'space',
      space_id: 'space-1',
      label: 'Support',
    })
    mockApi({
      'GET /api/auth/me': makeMe(['mail.connect']),
      'GET /api/mailboxes': page([team]),
    })
    await renderWithRouter(
      <SpaceMailboxes space={makeSpace({ id: 'space-1', my_role: 'moderator' })} />,
    )
    const row = await screen.findByRole('listitem', { name: 'Support' })
    expect(within(row).queryByText('Für meine Agenten')).toBeNull()
    expect(within(row).queryByRole('button', { name: /Agenten/ })).toBeNull()
  })
})
