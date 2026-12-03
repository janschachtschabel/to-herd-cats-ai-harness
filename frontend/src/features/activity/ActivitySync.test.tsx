import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { ActivityEntry } from '@/lib/api'

type Account = NonNullable<ActivityEntry['calendar_account']>

function syncEntry(account: Partial<Account>) {
  return makeActivity({
    reason: 'calendar_sync',
    conversation: null,
    message_id: null,
    author: null,
    snippet: '',
    calendar_account: {
      id: `acc-${account.provider ?? 'caldav'}-${account.state ?? 'active'}-${account.conflicts ?? 0}-${account.too_large ?? 0}-${account.gone ?? 0}`,
      provider: 'caldav',
      state: 'active',
      last_code: null,
      conflicts: 0,
      too_large: 0,
      gone: 0,
      ...account,
    },
  })
}

describe('activity entries of M10 (a linked calendar account, task 13c)', () => {
  test('says what the account needs of the person, by its state and counts', async () => {
    mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        syncEntry({ state: 'needs_reconnect', provider: 'google' }),
        syncEntry({ state: 'needs_reconnect', last_code: 'calendar_sync.origin_moved' }),
        syncEntry({
          state: 'needs_reconnect',
          provider: 'google',
          last_code: 'calendar_sync.identity_changed',
        }),
        syncEntry({ state: 'failing', last_code: 'calendar_sync.timeout' }),
        syncEntry({ state: 'failing', provider: 'google', last_code: 'calendar_sync.http_503' }),
        syncEntry({ conflicts: 2 }),
        syncEntry({ too_large: 1 }),
        syncEntry({ provider: 'google', gone: 1 }),
      ]),
    })
    await renderApp('/activity')
    expect(
      await screen.findByText('Dein Google-Kalender muss neu verbunden werden.'),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Dein CalDAV-Kalender muss neu verbunden werden: Die Verwaltung hat seine App umgestellt.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Dein Google-Kalender muss neu verbunden werden: Die Zustimmung kam von einem anderen Google-Konto als dem zuerst verbundenen; mit diesem Konto wird nichts abgeglichen.',
      ),
    ).toBeInTheDocument()
    const failing = screen
      .getByText('Der Abgleich mit deinem CalDAV-Kalender scheitert immer wieder.')
      .closest('li')!
    expect(failing).toHaveTextContent('Der Kalenderdienst hat nicht rechtzeitig geantwortet.')
    expect(failing).not.toHaveTextContent('Unbekannt')
    const status = screen
      .getByText('Der Abgleich mit deinem Google-Kalender scheitert immer wieder.')
      .closest('li')!
    expect(status).toHaveTextContent('Der Kalenderdienst hat mit dem HTTP-Status 503 geantwortet.')
    expect(
      screen.getByText(
        '2 deiner Änderungen am CalDAV-Kalender haben gegen die dortige Fassung verloren; deine Fassung ist aufbewahrt.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Ein verknüpfter Kalender deines CalDAV-Kontos ist zu groß (über 20.000 Termine) und wird nicht mehr abgeglichen.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Ein verknüpfter Kalender deines Google-Kontos ist dort gelöscht oder nicht mehr freigegeben und wird nicht mehr abgeglichen; was hier ist, bleibt.',
      ),
    ).toBeInTheDocument()
  })

  test('an access unreadable under the installation’s key asks to connect again (R21-5)', async () => {
    mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        syncEntry({
          state: 'needs_reconnect',
          provider: 'google',
          last_code: 'calendar_sync.credential_unreadable',
        }),
      ]),
    })
    await renderApp('/activity')
    expect(
      await screen.findByText(
        'Dein Google-Kalender muss neu verbunden werden: Sein gespeicherter Zugang lässt sich nicht mehr lesen, weil der Schlüssel der Installation gewechselt hat.',
      ),
    ).toBeInTheDocument()
  })

  test('„Öffnen“ leads to the connected calendars, or to the conflicts when only they wait', async () => {
    const failing = syncEntry({ state: 'failing', last_code: 'calendar_sync.timeout' })
    const conflicts = syncEntry({ provider: 'google', conflicts: 1 })
    mockApi({
      ...shellRoutes(makeMe(['calendar.sync'])),
      'GET /api/activity': page([failing, conflicts]),
      'POST /api/activity/:id/read': { status: 204 },
      'GET /api/calendar/accounts': page([]),
      'GET /api/calendar/conflicts': page([]),
    })
    const { user, router } = await renderApp('/activity')
    const lost = (await screen.findByText(/hat gegen die dortige Fassung verloren/)).closest('li')!
    await user.click(within(lost).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/calendar/conflicts'))
    router.history.back()
    const broken = (await screen.findByText(/scheitert immer wieder/)).closest('li')!
    await user.click(within(broken).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/calendar/accounts'))
  })
})
