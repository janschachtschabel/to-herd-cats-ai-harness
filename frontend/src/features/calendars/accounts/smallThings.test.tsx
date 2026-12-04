import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// R17-10: the small things of the review.
const me = makeMe(['calendar.sync'], { id: 'user-me' })
const mine = makeSpace({ id: 'space-me', kind: 'personal', owner_user_id: 'user-me' })
const ORIGIN = 'https://dav.example.com'

function smallApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([]),
    'GET /api/calendar/accounts': page([]),
    'GET /api/calendar/accounts/:id/links': page([]),
    'GET /api/calendar/apps': page([]),
    'POST /api/calendar/accounts/caldav/discovery': { origin: ORIGIN, redirects: 0 },
    ...extra,
  })
}

describe('small things (R17-10)', () => {
  test('the consent note leaves the address once shown, and stays on the page', async () => {
    smallApi()
    const { router } = await renderApp('/calendar/accounts?status=connected')
    expect(await screen.findByText(/Dein Google-Kalender ist verbunden/)).toBeInTheDocument()
    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(screen.getByText(/Dein Google-Kalender ist verbunden/)).toBeInTheDocument()
  })

  test('the address typed for discovery is not kept in the mutation cache', async () => {
    smallApi()
    const { user, queryClient } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Konto verbinden' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalenderkonto verbinden' })
    await user.click(within(dialog).getByRole('radio', { name: /CalDAV-Server/ }))
    await user.type(
      within(dialog).getByRole('textbox', { name: 'Adresse des Servers' }),
      'https://anna:geheim@cloud.example.com',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Server suchen' }))
    await within(dialog).findByText(ORIGIN)
    const kept = queryClient
      .getMutationCache()
      .getAll()
      .filter((m) => JSON.stringify(m.state.variables ?? '').includes('geheim'))
    expect(kept.map((m) => m.options.gcTime)).toEqual([0])
  })

  test('each step of the CalDAV dialog takes the focus', async () => {
    smallApi()
    const { user } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Konto verbinden' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalenderkonto verbinden' })
    await user.click(within(dialog).getByRole('radio', { name: /CalDAV-Server/ }))
    await user.type(
      within(dialog).getByRole('textbox', { name: 'Adresse des Servers' }),
      'cloud.example.com',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Server suchen' }))
    const found = await within(dialog).findByText(ORIGIN)
    await waitFor(() => expect(found.closest('[tabindex="-1"]')).toBe(document.activeElement))
    await user.click(within(dialog).getByRole('button', { name: 'Ja, diesen Server verwenden' }))
    await waitFor(() =>
      expect(document.activeElement).toBe(
        within(dialog).getByRole('textbox', { name: 'Benutzername' }),
      ),
    )
  })

  test('a link whose calendar is unknown is never named by its address', async () => {
    smallApi({
      'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1' })]),
      'GET /api/calendar/accounts/:id/links': page([
        makeLink({
          id: 'l-1',
          account_id: 'acc-1',
          calendar_id: 'cal-unknown',
          remote_id: 'https://dav.example.com/calendars/anna.muster/arbeit/',
        }),
        makeLink({
          id: 'l-2',
          account_id: 'acc-1',
          calendar_id: 'cal-unknown-2',
          remote_id: 'anna.muster@example.com',
        }),
      ]),
    })
    await renderApp('/calendar/accounts')
    expect(await screen.findByRole('listitem', { name: 'arbeit' })).toBeInTheDocument()
    expect(screen.getByRole('listitem', { name: 'Verknüpfter Kalender' })).toBeInTheDocument()
    expect(document.body).not.toHaveTextContent('anna.muster')
  })
})
