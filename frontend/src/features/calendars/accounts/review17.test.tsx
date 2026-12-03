// Review of M10 task 17 (R17-2, R17-3, R17-4): proofs, expected to fail until fixed.
import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeAccount } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { withHosts } from './caldav'

const me = makeMe(['calendar.sync'], { id: 'user-me' })

function accountsApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me),
    'GET /api/calendars': page([]),
    'GET /api/calendar/accounts': page([]),
    'GET /api/calendar/accounts/:id/links': page([]),
    'GET /api/calendar/apps': page([{ id: 'app-1', name: 'Google' }]),
    ...extra,
  })
}

describe('review 17: my calendar accounts', () => {
  test('R17-2 a stale version on pause reads the account again (or offers to)', async () => {
    // Paused for her (the organisation's switch was off) and resumed meanwhile by the
    // admin: version 2 at the server, the page still holds version 1 and never polls a
    // paused account.
    let version = 1
    const api = accountsApi({
      'GET /api/calendar/accounts': () =>
        page([makeAccount({ id: 'acc-1', state: version === 1 ? 'paused' : 'active', version })]),
      'PUT /api/calendar/accounts/:id': () => {
        version = 2
        return apiError(409, 'calendar_sync.account_version_conflict')
      },
    })
    const { user } = await renderApp('/calendar/accounts')
    const card = await screen.findByRole('region', { name: /CalDAV · dav\.example\.com/ })
    await user.click(within(card).getByRole('button', { name: 'Anhalten' }))
    await waitFor(() => expect(api.find('PUT', '/api/calendar/accounts/acc-1')).toHaveLength(1))
    await waitFor(() => {
      const reload = within(card).queryByRole('button', { name: 'Neu laden' })
      const readAgain = api.find('GET', '/api/calendar/accounts').length > 1
      expect(Boolean(reload) || readAgain).toBe(true)
    })
  })

  test('R17-3 trying Google again after a failed authorize makes no second account', async () => {
    const assign = vi.fn()
    vi.stubGlobal('location', { ...window.location, assign })
    const api = accountsApi({
      'POST /api/calendar/accounts': {
        status: 201,
        body: makeAccount({ id: 'acc-g', provider: 'google', state: 'needs_reconnect' }),
      },
      'POST /api/calendar/accounts/:id/authorize': apiError(502, 'oauth.provider_unavailable'),
    })
    const { user } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Konto verbinden' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalenderkonto verbinden' })
    await user.click(within(dialog).getByRole('radio', { name: /Google Kalender/ }))
    const go = await within(dialog).findByRole('button', { name: 'Weiter zu Google' })
    await user.click(go)
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/accounts/acc-g/authorize')).toHaveLength(1),
    )
    await within(dialog).findByRole('alert')
    await user.click(within(dialog).getByRole('button', { name: 'Weiter zu Google' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/accounts/acc-g/authorize')).toHaveLength(2),
    )
    expect(api.find('POST', '/api/calendar/accounts')).toHaveLength(1)
    vi.unstubAllGlobals()
  })

  test('R17-4 hosts that do not fit an account are not silently dropped', () => {
    // One confirmed origin, the server names three more (`MAX_HOSTS` 3): only two fit.
    // The resend then names the fourth again and "confirm" repeats for ever.
    const confirmed = ['https://dav.example.com']
    const named = ['https://a.example', 'https://b.example', 'https://c.example']
    // Adapted in the fix wave: hosts that do not fit give no list to send again (null),
    // so the dialog offers no confirm; those that fit are confirmed.
    expect(withHosts(confirmed, named)).toBeNull()
    expect(withHosts(confirmed, named.slice(0, 2))).toEqual([...confirmed, ...named.slice(0, 2)])
  })
})
