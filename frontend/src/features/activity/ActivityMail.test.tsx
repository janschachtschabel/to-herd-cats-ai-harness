import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { ActivityEntry } from '@/lib/api'

type Mailbox = NonNullable<ActivityEntry['mailbox']>

function mailEntry(mailbox: Partial<Mailbox>) {
  return makeActivity({
    reason: 'mail_paused',
    conversation: null,
    message_id: null,
    author: null,
    snippet: '',
    mailbox: {
      id: `mail-${mailbox.label ?? 'x'}-${mailbox.state ?? 'needs_reconnect'}`,
      label: 'Postfach',
      space_id: null,
      state: 'needs_reconnect',
      last_code: 'mail.auth_failed',
      ...mailbox,
    },
  })
}

describe('activity entries of M11 (a mailbox that rests, task 15a)', () => {
  test('says whose mailbox rests, by its state now, and opens where it is connected again', async () => {
    const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
    mockApi({
      ...shellRoutes(makeMe([]), [team]),
      'GET /api/activity': page([
        mailEntry({ label: 'Privat' }),
        mailEntry({ label: 'Team', space_id: team.id }),
        mailEntry({ label: 'Fremd', space_id: 'space-gone', state: 'paused' }),
        mailEntry({ label: 'Wackel', state: 'failing' }),
        mailEntry({ label: 'Wieder', state: 'active' }),
        mailEntry({
          label: 'Eingang',
          space_id: team.id,
          state: 'active',
          last_code: 'mail.intake_limited',
        }),
      ]),
    })
    const rendered = await renderApp('/activity')
    const own = await screen.findByText(
      'Dein Postfach „Privat“ muss neu verbunden werden: Der Server nimmt den Zugang nicht mehr an.',
    )
    expect(
      screen.getByText(
        'Das Postfach „Team“ im Bereich Projekt Apfel muss neu verbunden werden: Der Server nimmt den Zugang nicht mehr an.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Das Postfach „Fremd“ eines deiner Bereiche ist pausiert.'),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Dein Postfach „Wackel“ ist gerade nicht erreichbar.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Dein Postfach „Wieder“ ist wieder verbunden.')).toBeInTheDocument()
    expect(
      screen.getByText(
        'Der Eingang des Postfachs „Eingang“ im Bereich Projekt Apfel hat 60 Tickets in einer Stunde erreicht; weitere Mails folgen in der nächsten Stunde.',
      ),
    ).toBeInTheDocument()
    const { user, router } = rendered
    await user.click(within(own.closest('li')!).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/profile'))
  })

  test('names a mailbox without a label of its own by whose it is (review R15a-2)', async () => {
    const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
    mockApi({
      ...shellRoutes(makeMe([]), [team]),
      'GET /api/activity': page([
        mailEntry({ label: null }),
        mailEntry({ label: null, space_id: team.id, state: 'paused' }),
      ]),
    })
    await renderApp('/activity')
    expect(
      await screen.findByText(
        'Dein Postfach muss neu verbunden werden: Der Server nimmt den Zugang nicht mehr an.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Das Postfach im Bereich Projekt Apfel ist pausiert.'),
    ).toBeInTheDocument()
  })
})
