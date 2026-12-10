import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { ActivityEntry } from '@/lib/api'

type Account = NonNullable<ActivityEntry['drive_account']>

function driveEntry(account: Partial<Account>) {
  return makeActivity({
    reason: 'drive_reconnect',
    conversation: null,
    message_id: null,
    author: null,
    snippet: '',
    drive_account: {
      id: `drive-${account.label ?? 'x'}-${account.state ?? 'needs_reconnect'}`,
      label: 'Google Drive',
      space_id: null,
      state: 'needs_reconnect',
      ...account,
    },
  })
}

describe('activity entries of M11 (a Drive connection, task 3)', () => {
  test('says whose connection needs a new consent, by its state now, and opens where it is connected again (task 7)', async () => {
    const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
    mockApi({
      ...shellRoutes(makeMe([]), [team]),
      'GET /api/activity': page([
        driveEntry({ label: 'Privat' }),
        driveEntry({ label: 'Team', space_id: team.id }),
        driveEntry({ label: 'Fremd', space_id: 'space-gone', state: 'paused' }),
        driveEntry({ label: 'Wieder', state: 'active' }),
      ]),
    })
    const { user, router } = await renderApp('/activity')
    const own = await screen.findByText(
      'Deine Drive-Verbindung „Privat“ muss neu verbunden werden: Google nimmt den Zugang nicht mehr an.',
    )
    expect(
      screen.getByText(
        'Die Drive-Verbindung „Team“ im Bereich Projekt Apfel muss neu verbunden werden: Google nimmt den Zugang nicht mehr an.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Die Drive-Verbindung „Fremd“ eines deiner Bereiche ist pausiert.'),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Deine Drive-Verbindung „Wieder“ ist wieder verbunden.'),
    ).toBeInTheDocument()
    await user.click(within(own.closest('li')!).getByRole('button', { name: 'Öffnen' }))
    expect(router.state.location.pathname).toBe('/profile')
  })
})
