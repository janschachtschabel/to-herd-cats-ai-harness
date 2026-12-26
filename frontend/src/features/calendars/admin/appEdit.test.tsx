import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeApp } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const admin = makeMe(['calendar.manage'], { id: 'user-admin' })

function adminApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(admin),
    'GET /api/admin/calendar-settings': { sync_enabled: true, feeds_enabled: false, version: 1 },
    'GET /api/admin/calendar/oauth-clients': page([makeApp({ id: 'app-1', version: 3 })]),
    'GET /api/admin/calendar/accounts': page([]),
    ...extra,
  })
}

/** Module review M10b, C-4: a wrong or rotated client secret is changed in place; the
 *  accounts connected through the app stay, and the secret never comes back. */
describe('changing a Google app (M10b-C-4)', () => {
  test('a new client secret alone is sent at the app version', async () => {
    const api = adminApi({
      'PATCH /api/admin/calendar/oauth-clients/:id': makeApp({ id: 'app-1', version: 4 }),
    })
    const { user } = await renderApp('/admin/calendar')
    const row = await screen.findByRole('listitem', { name: 'Google' })
    await user.click(within(row).getByRole('button', { name: 'Ändern …' }))
    const dialog = await screen.findByRole('dialog', { name: '„Google“ ändern' })
    expect(within(dialog).getByRole('textbox', { name: 'Name' })).toHaveValue('Google')
    const secret = within(dialog).getByLabelText('Neues Client-Secret')
    expect(secret).toHaveAttribute('type', 'password')
    expect(secret).toHaveValue('')
    await user.type(secret, 'GOCSPX-neu')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('PATCH', '/api/admin/calendar/oauth-clients/app-1')[0]?.body).toEqual({
      version: 3,
      client_secret: { value: 'GOCSPX-neu' },
    })
    expect(document.body).not.toHaveTextContent('GOCSPX-neu')
  })

  test('a changed name and client id keep the stored secret', async () => {
    const api = adminApi({
      'PATCH /api/admin/calendar/oauth-clients/:id': makeApp({ id: 'app-1', version: 4 }),
    })
    const { user } = await renderApp('/admin/calendar')
    const row = await screen.findByRole('listitem', { name: 'Google' })
    await user.click(within(row).getByRole('button', { name: 'Ändern …' }))
    const dialog = await screen.findByRole('dialog', { name: '„Google“ ändern' })
    const name = within(dialog).getByRole('textbox', { name: 'Name' })
    await user.clear(name)
    await user.type(name, 'Google Firma')
    const id = within(dialog).getByRole('textbox', { name: 'Client-ID' })
    await user.clear(id)
    await user.type(id, '9999-xyz.apps.googleusercontent.com')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PATCH', '/api/admin/calendar/oauth-clients/app-1')).toHaveLength(1),
    )
    expect(api.find('PATCH', '/api/admin/calendar/oauth-clients/app-1')[0]?.body).toEqual({
      version: 3,
      name: 'Google Firma',
      client_id: '9999-xyz.apps.googleusercontent.com',
    })
  })

  test('nothing changed sends nothing; a stale version offers to reload', async () => {
    const api = adminApi({
      'PATCH /api/admin/calendar/oauth-clients/:id': apiError(409, 'oauth_client.version_conflict'),
    })
    const { user } = await renderApp('/admin/calendar')
    const row = await screen.findByRole('listitem', { name: 'Google' })
    await user.click(within(row).getByRole('button', { name: 'Ändern …' }))
    let dialog = await screen.findByRole('dialog', { name: '„Google“ ändern' })
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('PATCH', '/api/admin/calendar/oauth-clients/app-1')).toHaveLength(0)
    await user.click(within(row).getByRole('button', { name: 'Ändern …' }))
    dialog = await screen.findByRole('dialog', { name: '„Google“ ändern' })
    await user.type(within(dialog).getByLabelText('Neues Client-Secret'), 'GOCSPX-neu')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    expect(
      await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' }),
    ).toBeInTheDocument()
  })

  test('a refused removal counts the accounts and says their people disconnect them', async () => {
    adminApi({
      'DELETE /api/admin/calendar/oauth-clients/:id': apiError(
        409,
        'oauth_client.in_use',
        'in use',
        { accounts: 3 },
      ),
    })
    const { user } = await renderApp('/admin/calendar')
    const row = await screen.findByRole('listitem', { name: 'Google' })
    await user.click(within(row).getByRole('button', { name: 'Entfernen …' }))
    const ask = await screen.findByRole('alertdialog', { name: '„Google“ entfernen?' })
    await user.click(within(ask).getByRole('button', { name: 'Entfernen' }))
    const said = await within(ask).findByRole('alert')
    expect(said).toHaveTextContent('3 verbundene Konten nutzen diese App noch.')
    expect(said).toHaveTextContent('ihre Personen')
    expect(said).toHaveTextContent('„Ändern …“')
  })
})
