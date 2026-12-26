import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeApp, makeOverview } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const admin = makeMe(['calendar.manage'], { id: 'user-admin' })

function adminApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(admin),
    'GET /api/admin/calendar-settings': { sync_enabled: true, feeds_enabled: false, version: 1 },
    'GET /api/admin/calendar/oauth-clients': page([]),
    'GET /api/admin/calendar/accounts': page([]),
    ...extra,
  })
}

describe('the calendar administration', () => {
  test('a Google app from the template: id and secret, then the callback to copy', async () => {
    let made = false
    const app = makeApp({ id: 'app-1', name: 'Google Kalender' })
    const api = adminApi({
      'GET /api/admin/calendar/oauth-clients': () => page(made ? [app] : []),
      'POST /api/admin/calendar/oauth-clients/google': () => {
        made = true
        return { status: 201, body: app }
      },
    })
    const { user } = await renderApp('/admin/calendar')
    const apps = await screen.findByRole('region', { name: 'Google-Apps' })
    expect(await within(apps).findByText(/Noch keine Google-App/)).toBeInTheDocument()
    await user.click(within(apps).getByRole('button', { name: 'Google-App anlegen …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Google-App anlegen' })
    await user.type(within(dialog).getByRole('textbox', { name: 'Name' }), 'Google Kalender')
    await user.type(
      within(dialog).getByRole('textbox', { name: 'Client-ID' }),
      '1234-abc.apps.googleusercontent.com',
    )
    const secret = within(dialog).getByLabelText('Client-Secret')
    expect(secret).toHaveAttribute('type', 'password')
    await user.type(secret, 'GOCSPX-geheim')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/admin/calendar/oauth-clients/google')[0]?.body).toEqual({
      name: 'Google Kalender',
      client_id: '1234-abc.apps.googleusercontent.com',
      client_secret: { value: 'GOCSPX-geheim' },
    })
    const row = await within(apps).findByRole('listitem', { name: 'Google Kalender' })
    expect(within(row).getByText(app.callback_url!)).toBeInTheDocument()
    expect(
      within(row).getByRole('button', { name: 'Weiterleitungs-URI kopieren' }),
    ).toBeInTheDocument()
    expect(document.body).not.toHaveTextContent('GOCSPX-geheim')
  })

  test('removing an app names its version; one in use is refused in words', async () => {
    const api = adminApi({
      'GET /api/admin/calendar/oauth-clients': page([makeApp({ id: 'app-1', version: 3 })]),
      'DELETE /api/admin/calendar/oauth-clients/:id': apiError(409, 'oauth_client.in_use'),
    })
    const { user } = await renderApp('/admin/calendar')
    const row = await screen.findByRole('listitem', { name: 'Google' })
    await user.click(within(row).getByRole('button', { name: 'Entfernen …' }))
    const ask = await screen.findByRole('alertdialog', { name: '„Google“ entfernen?' })
    await user.click(within(ask).getByRole('button', { name: 'Entfernen' }))
    await waitFor(() =>
      expect(
        api.find('DELETE', '/api/admin/calendar/oauth-clients/app-1')[0]?.query.get('version'),
      ).toBe('3'),
    )
    expect(await within(ask).findByRole('alert')).toHaveTextContent(
      'Verbundene Konten nutzen diese App noch.',
    )
  })

  test('a stale version reads the apps again and offers to reload (R17-2)', async () => {
    const api = adminApi({
      'GET /api/admin/calendar/oauth-clients': page([makeApp({ id: 'app-1', version: 3 })]),
      'DELETE /api/admin/calendar/oauth-clients/:id': apiError(
        409,
        'oauth_client.version_conflict',
      ),
    })
    const { user } = await renderApp('/admin/calendar')
    const row = await screen.findByRole('listitem', { name: 'Google' })
    const before = api.find('GET', '/api/admin/calendar/oauth-clients').length
    await user.click(within(row).getByRole('button', { name: 'Entfernen …' }))
    const ask = await screen.findByRole('alertdialog', { name: '„Google“ entfernen?' })
    await user.click(within(ask).getByRole('button', { name: 'Entfernen' }))
    expect(
      await within(ask).findByRole('button', { name: 'Aktuelle Fassung laden' }),
    ).toBeInTheDocument()
    await waitFor(() =>
      expect(api.find('GET', '/api/admin/calendar/oauth-clients').length).toBeGreaterThan(before),
    )
  })

  test('the overview names people and states, never content', async () => {
    adminApi({
      'GET /api/admin/calendar/accounts': page([
        makeOverview({ user_name: 'Lea Löwe', provider: 'google', links: 2, conflicts: 1 }),
        makeOverview({
          user_name: 'Ben Bär',
          provider: 'caldav',
          state: 'failing',
          failures: 5,
          last_code: 'calendar_sync.timeout',
        }),
      ]),
    })
    await renderApp('/admin/calendar')
    const table = await screen.findByRole('table', { name: 'Verbundene Konten' })
    const lea = within(table).getByRole('row', { name: /Lea Löwe/ })
    expect(lea).toHaveTextContent('Google')
    expect(lea).toHaveTextContent('Wird abgeglichen')
    const ben = within(table).getByRole('row', { name: /Ben Bär/ })
    expect(ben).toHaveTextContent('CalDAV')
    expect(ben).toHaveTextContent('Der Abgleich scheitert')
    expect(ben).toHaveTextContent('Der Kalenderdienst hat nicht rechtzeitig geantwortet.')
  })

  test('a paused account shows no next sync (R17-10)', async () => {
    adminApi({
      'GET /api/admin/calendar/accounts': page([
        makeOverview({
          user_name: 'Lea Löwe',
          state: 'paused',
          next_sync_at: '2020-01-01T08:00:00Z',
        }),
      ]),
    })
    await renderApp('/admin/calendar')
    const table = await screen.findByRole('table', { name: 'Verbundene Konten' })
    const lea = within(table).getByRole('row', { name: /Lea Löwe/ })
    expect(lea).not.toHaveTextContent('2020')
    expect(lea).toHaveTextContent('–')
  })

  test('no account yet is said', async () => {
    adminApi()
    await renderApp('/admin/calendar')
    expect(
      await screen.findByText('Noch hat niemand ein Kalenderkonto verbunden.'),
    ).toBeInTheDocument()
  })
})
