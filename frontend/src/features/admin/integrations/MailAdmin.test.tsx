import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Permission } from '@/lib/api'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const stored = { drive_enabled: false, mail_enabled: true, obsidian_enabled: false, version: 3 }
const team = makeSpace({ id: 'space-1', name: 'Vertrieb' })
const app = {
  id: 'app-1',
  name: 'Firmen-Gmail',
  client_id: 'abc.apps.googleusercontent.com',
  callback_url: 'https://herd.example/api/ai/oauth/app-1/callback',
  version: 2,
}
const personal = {
  id: 'box-1',
  ownership: 'person',
  owner_id: 'user-9',
  space_id: null,
  kind: 'imap',
  host: 'imap.example.com',
  address: null,
  state: 'active',
  pause_code: null,
  last_code: null,
}
const teamBox = {
  ...personal,
  id: 'box-2',
  ownership: 'space',
  owner_id: null,
  space_id: 'space-1',
  kind: 'gmail',
  host: null,
  address: 'vertrieb@example.com',
  state: 'needs_reconnect',
}

function api(permissions: Permission[], extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(makeMe(permissions), [team]),
    'GET /api/admin/integration-settings': stored,
    'GET /api/admin/mail/oauth-clients': page([app]),
    'GET /api/admin/mailboxes': page([personal, teamBox]),
    ...extra,
  })
}

describe('mail in the administration', () => {
  test('without mail.manage neither apps nor mailboxes are asked', async () => {
    const mocked = api(['drive.manage'], {
      'GET /api/admin/drive/oauth-clients': page([]),
      'GET /api/admin/drive-accounts': page([]),
    })
    await renderApp('/admin/integrations')
    await screen.findByRole('form', { name: 'Schalter' })
    expect(screen.queryByRole('heading', { name: 'Postfächer' })).toBeNull()
    expect(mocked.find('GET', '/api/admin/mailboxes')).toHaveLength(0)
    expect(mocked.find('GET', '/api/admin/mail/oauth-clients')).toHaveLength(0)
  })

  test('the overview names no person’s address; disconnecting asks first', async () => {
    const mocked = api(['mail.manage'], {
      'POST /api/admin/mailboxes/:id/disconnect': { status: 204 },
    })
    const { user } = await renderApp('/admin/integrations')
    const list = await screen.findByRole('heading', { name: 'Postfächer' })
    const section = list.closest('section')!
    const own = await within(section).findByRole('listitem', { name: /^Person: IMAP · imap/ })
    expect(own).toHaveTextContent('Person · IMAP · Verbunden')
    const shared = within(section).getByRole('listitem', {
      name: 'Bereich Vertrieb: vertrieb@example.com',
    })
    await user.click(within(shared).getByRole('button', { name: 'Trennen' }))
    const dialog = await screen.findByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Trennen' }))
    await waitFor(() =>
      expect(mocked.find('POST', '/api/admin/mailboxes/box-2/disconnect')).toHaveLength(1),
    )
  })

  test('an app is made from the template; one in use is worded', async () => {
    const mocked = api(['mail.manage'], {
      'POST /api/admin/mail/oauth-clients/google': app,
      'DELETE /api/admin/mail/oauth-clients/:id': () =>
        apiError(409, 'oauth_client.in_use', 'in use'),
    })
    const { user } = await renderApp('/admin/integrations')
    await user.click(await screen.findByRole('button', { name: 'Google-App anlegen …' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Name'), 'Zweite')
    await user.type(within(dialog).getByLabelText('Client-ID'), 'xyz')
    await user.type(within(dialog).getByLabelText('Client-Secret'), 'geheim')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() =>
      expect(mocked.find('POST', '/api/admin/mail/oauth-clients/google')).toHaveLength(1),
    )
    expect(mocked.find('POST', '/api/admin/mail/oauth-clients/google')[0]!.body).toEqual({
      name: 'Zweite',
      client_id: 'xyz',
      client_secret: { value: 'geheim' },
    })
    const row = screen.getByRole('listitem', { name: 'Firmen-Gmail' })
    await user.click(within(row).getByRole('button', { name: 'Entfernen' }))
    const ask = await screen.findByRole('alertdialog')
    await user.click(within(ask).getByRole('button', { name: 'Entfernen' }))
    expect(
      await within(ask).findByText(/Über diese App laufen noch Gmail-Postfächer/),
    ).toBeInTheDocument()
  })
})
