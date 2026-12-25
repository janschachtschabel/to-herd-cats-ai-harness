import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi, page, type Call } from '@/test/api'
import { makeAccount } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['calendar.sync'], { id: 'user-me' })
const ORIGIN = 'https://dav.example.com'

function connectApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me),
    'GET /api/calendars': page([]),
    'GET /api/calendar/accounts': page([]),
    'GET /api/calendar/apps': page([{ id: 'app-1', name: 'Google' }]),
    'POST /api/calendar/accounts/caldav/discovery': { origin: ORIGIN, redirects: 1 },
    ...extra,
  })
}

async function openCalDav() {
  const view = await renderApp('/calendar/accounts')
  await view.user.click(await screen.findByRole('button', { name: 'Konto verbinden' }))
  const dialog = await screen.findByRole('dialog', { name: 'Kalenderkonto verbinden' })
  await view.user.click(within(dialog).getByRole('radio', { name: /CalDAV-Server/ }))
  return { ...view, dialog }
}

async function findServer(
  dialog: HTMLElement,
  user: Awaited<ReturnType<typeof openCalDav>>['user'],
) {
  await user.type(
    within(dialog).getByRole('textbox', { name: 'Adresse des Servers' }),
    'cloud.example.com',
  )
  await user.click(within(dialog).getByRole('button', { name: 'Server suchen' }))
}

async function confirmAndFill(
  dialog: HTMLElement,
  user: Awaited<ReturnType<typeof openCalDav>>['user'],
) {
  await user.click(
    await within(dialog).findByRole('button', { name: 'Ja, diesen Server verwenden' }),
  )
  await user.type(within(dialog).getByRole('textbox', { name: 'Benutzername' }), 'anna')
  await user.type(within(dialog).getByLabelText('App-Passwort'), 'app-geheim')
  await user.click(within(dialog).getByRole('button', { name: 'Verbinden' }))
}

describe('connecting a CalDAV account', () => {
  test('the origin found is confirmed before the password is asked or sent', async () => {
    const api = connectApi({
      'POST /api/calendar/accounts': { status: 201, body: makeAccount({ id: 'acc-new' }) },
    })
    const { dialog, user } = await openCalDav()
    expect(within(dialog).getByText(/Admin kann deinen persönlichen Bereich/)).toBeInTheDocument()
    await findServer(dialog, user)
    expect(api.find('POST', '/api/calendar/accounts/caldav/discovery')[0]?.body).toEqual({
      url: 'https://cloud.example.com',
    })
    expect(await within(dialog).findByText(ORIGIN)).toBeInTheDocument()
    expect(within(dialog).getByText(/über eine Weiterleitung/)).toBeInTheDocument()
    expect(within(dialog).queryByLabelText('App-Passwort')).toBeNull()
    await confirmAndFill(dialog, user)
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/calendar/accounts')[0]?.body).toEqual({
      provider: 'caldav',
      origins: [ORIGIN],
      username: 'anna',
      password: 'app-geheim',
    })
    expect(document.body).not.toHaveTextContent('app-geheim')
  })

  test('the user name has the focus as the step opens, not a moment later', async () => {
    connectApi()
    const { dialog, user } = await openCalDav()
    await findServer(dialog, user)
    const confirm = await within(dialog).findByRole('button', {
      name: 'Ja, diesen Server verwenden',
    })
    // A focus that came later could move someone typing the password already into the
    // user name, where it shows.
    fireEvent.click(confirm)
    expect(within(dialog).getByRole('textbox', { name: 'Benutzername' })).toHaveFocus()
  })

  test('calendars on a second host are confirmed before anything goes there', async () => {
    const HOME = 'https://p42-caldav.icloud.example'
    const api = connectApi({
      'POST /api/calendar/accounts': (call: Call) =>
        (call.body as { origins: string[] }).origins.length === 1
          ? apiError(409, 'calendar_sync.caldav_other_host', 'other', { hosts: [HOME] })
          : { status: 201, body: makeAccount({ id: 'acc-new', origins: [ORIGIN, HOME] }) },
    })
    const { dialog, user } = await openCalDav()
    await findServer(dialog, user)
    await confirmAndFill(dialog, user)
    expect(await within(dialog).findByText(HOME)).toBeInTheDocument()
    expect(api.find('POST', '/api/calendar/accounts')).toHaveLength(1)
    await user.click(
      within(dialog).getByRole('button', { name: 'Auch diesen Server bestätigen und verbinden' }),
    )
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/calendar/accounts')[1]?.body).toEqual({
      provider: 'caldav',
      origins: [ORIGIN, HOME],
      username: 'anna',
      password: 'app-geheim',
    })
  })

  test('more servers than an account holds are said, never confirmed (R17-4)', async () => {
    const api = connectApi({
      'POST /api/calendar/accounts': apiError(409, 'calendar_sync.caldav_other_host', 'other', {
        hosts: ['https://a.example', 'https://b.example', 'https://c.example'],
      }),
    })
    const { dialog, user } = await openCalDav()
    await findServer(dialog, user)
    await confirmAndFill(dialog, user)
    const note = await within(dialog).findByRole('alert')
    expect(note).toHaveTextContent(/mehr Server, als ein Konto fassen kann/)
    expect(
      within(dialog).queryByRole('button', { name: 'Auch diesen Server bestätigen und verbinden' }),
    ).toBeNull()
    expect(api.find('POST', '/api/calendar/accounts')).toHaveLength(1)
  })

  test('a server without sync-collection gets the clear note', async () => {
    connectApi({
      'POST /api/calendar/accounts': apiError(422, 'calendar_sync.caldav_no_sync_collection'),
    })
    const { dialog, user } = await openCalDav()
    await findServer(dialog, user)
    await confirmAndFill(dialog, user)
    const note = await within(dialog).findByRole('alert')
    expect(note).toHaveTextContent('Mit diesem Server ist kein Abgleich möglich')
    expect(note).toHaveTextContent(/sync-collection/)
    expect(note).toHaveTextContent(/Nextcloud/)
  })

  test('another address starts over and a refused discovery is worded', async () => {
    connectApi({
      'POST /api/calendar/accounts/caldav/discovery': (call: Call) =>
        (call.body as { url: string }).url.includes('intern')
          ? apiError(422, 'calendar_sync.origin_private')
          : { origin: ORIGIN, redirects: 0 },
    })
    const { dialog, user } = await openCalDav()
    await findServer(dialog, user)
    await user.click(await within(dialog).findByRole('button', { name: 'Andere Adresse' }))
    const address = within(dialog).getByRole('textbox', { name: 'Adresse des Servers' })
    await user.clear(address)
    await user.type(address, 'https://intern.lan')
    await user.click(within(dialog).getByRole('button', { name: 'Server suchen' }))
    expect(await within(dialog).findByText(/privaten Netz/)).toBeInTheDocument()
  })
})

describe('connecting a Google account', () => {
  test('makes the account and goes to Google for consent', async () => {
    const assign = vi.fn()
    vi.stubGlobal('location', { ...window.location, assign })
    const api = connectApi({
      'POST /api/calendar/accounts': {
        status: 201,
        body: makeAccount({ id: 'acc-g', provider: 'google', state: 'needs_reconnect' }),
      },
      'POST /api/calendar/accounts/:id/authorize': {
        authorization_url: 'https://google.example/c',
      },
    })
    const { user } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Konto verbinden' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalenderkonto verbinden' })
    await user.click(within(dialog).getByRole('radio', { name: /Google Kalender/ }))
    await user.click(await within(dialog).findByRole('button', { name: 'Weiter zu Google' }))
    await waitFor(() => expect(assign).toHaveBeenCalledWith('https://google.example/c'))
    expect(api.find('POST', '/api/calendar/accounts')[0]?.body).toEqual({
      provider: 'google',
      oauth_client_id: 'app-1',
    })
    vi.unstubAllGlobals()
  })

  test('without a Google app the administration is named', async () => {
    connectApi({ 'GET /api/calendar/apps': page([]) })
    const { user } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Konto verbinden' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalenderkonto verbinden' })
    await user.click(within(dialog).getByRole('radio', { name: /Google Kalender/ }))
    expect(
      await within(dialog).findByText(/Die Verwaltung hat noch keine Google-App eingerichtet/),
    ).toBeInTheDocument()
    expect(within(dialog).queryByRole('button', { name: 'Weiter zu Google' })).toBeNull()
  })
})
