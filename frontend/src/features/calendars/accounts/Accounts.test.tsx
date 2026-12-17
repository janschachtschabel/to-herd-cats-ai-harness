import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const syncing = makeMe(['calendar.sync'], { id: 'user-me' })
const mine = makeSpace({ id: 'space-me', kind: 'personal', owner_user_id: 'user-me' })
const work = makeCalendar({
  id: 'cal-work',
  space_id: 'space-me',
  name: 'Arbeit',
  kind: 'external',
})

function accountsApi(extra: Record<string, unknown> = {}, me = syncing) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([work]),
    'GET /api/calendar/accounts': page([]),
    'GET /api/calendar/accounts/:id/links': page([]),
    ...extra,
  })
}

async function card(name: RegExp | string) {
  return screen.findByRole('region', { name })
}

describe('my calendar accounts', () => {
  test('without calendar.sync nothing is offered', async () => {
    const api = accountsApi({}, makeMe([], { id: 'user-me' }))
    await renderApp('/calendar/accounts')
    expect(
      await screen.findByText(/Das Verbinden externer Kalender ist für dich nicht eingeschaltet/),
    ).toHaveTextContent('Einschalten kann die Verwaltung unter Kalender-Einstellungen.')
    expect(screen.queryByRole('button', { name: 'Konto verbinden' })).toBeNull()
    expect(api.find('GET', '/api/calendar/apps')).toHaveLength(0)
  })

  test('accounts kept while syncing is off can still be let go, nothing else', async () => {
    accountsApi(
      { 'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1', state: 'paused' })]) },
      makeMe([], { id: 'user-me' }),
    )
    await renderApp('/calendar/accounts')
    const account = await card(/CalDAV · dav\.example\.com/)
    expect(within(account).getByRole('button', { name: 'Trennen …' })).toBeInTheDocument()
    expect(within(account).queryByRole('button', { name: 'Jetzt abgleichen' })).toBeNull()
    expect(within(account).queryByRole('button', { name: 'Kalender wählen …' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Konto verbinden' })).toBeNull()
  })

  test('an unreadable access offers to connect again or a new app password (R21-5)', async () => {
    accountsApi({
      'GET /api/calendar/accounts': page([
        makeAccount({
          id: 'acc-1',
          provider: 'google',
          origins: [],
          state: 'needs_reconnect',
          last_code: 'calendar_sync.credential_unreadable',
        }),
        makeAccount({
          id: 'acc-2',
          state: 'needs_reconnect',
          last_code: 'calendar_sync.credential_unreadable',
        }),
      ]),
    })
    await renderApp('/calendar/accounts')
    const why =
      'Der gespeicherte Zugang lässt sich nicht mehr lesen, weil der Schlüssel der Installation gewechselt hat; verbinde das Konto neu.'
    const google = await card(/Google/)
    expect(within(google).getByText('Muss neu verbunden werden')).toBeInTheDocument()
    expect(within(google).getByText(why)).toBeInTheDocument()
    expect(within(google).getByRole('button', { name: 'Neu verbinden' })).toBeInTheDocument()
    const caldav = await card(/CalDAV/)
    expect(within(caldav).getByText(why)).toBeInTheDocument()
    expect(within(caldav).getByRole('button', { name: 'Neues App-Passwort …' })).toBeInTheDocument()
  })

  test('says each state, the paused and too large ones included', async () => {
    accountsApi({
      'GET /api/calendar/accounts': page([
        makeAccount({ id: 'acc-1', origins: ['https://dav.example.com'] }),
        makeAccount({
          id: 'acc-2',
          origins: ['https://cloud.example.org'],
          state: 'failing',
          failures: 5,
          last_code: 'calendar_sync.http_503',
        }),
        makeAccount({ id: 'acc-3', provider: 'google', origins: [], state: 'needs_reconnect' }),
        makeAccount({
          id: 'acc-4',
          origins: ['https://fastmail.example'],
          state: 'paused',
          last_code: 'calendar_sync.paused_by_person',
        }),
        makeAccount({ id: 'acc-5', origins: ['https://box.example'], state: 'paused' }),
        makeAccount({
          id: 'acc-6',
          origins: ['https://old.example'],
          state: 'needs_reconnect',
          last_code: 'calendar_sync.not_authorized',
        }),
      ]),
      'GET /api/calendar/accounts/:id/links': (_: Call, { id }: Record<string, string>) =>
        id === 'acc-1'
          ? page([
              makeLink({ id: 'l-big', state: 'too_large' }),
              makeLink({ id: 'l-gone', calendar_id: 'cal-x', remote_id: 'alt', state: 'gone' }),
              makeLink({ id: 'l-held', calendar_id: 'cal-y', remote_id: 'y', held_back: 2 }),
            ])
          : page([]),
    })
    await renderApp('/calendar/accounts')
    const active = await card(/CalDAV · dav\.example\.com/)
    expect(within(active).getByText('Wird abgeglichen')).toBeInTheDocument()
    expect(within(active).getByRole('button', { name: 'Jetzt abgleichen' })).toBeInTheDocument()
    expect(await within(active).findByText(/Zu groß: über 20\.000 Termine/)).toBeInTheDocument()
    expect(within(active).getByText(/beim Kalenderdienst gelöscht/)).toBeInTheDocument()
    expect(within(active).getByText(/2 Änderungen von hier warten/)).toBeInTheDocument()

    const failing = await card(/cloud\.example\.org/)
    expect(within(failing).getByText('Der Abgleich scheitert')).toBeInTheDocument()
    expect(
      within(failing).getByText('Der Kalenderdienst hat mit dem HTTP-Status 503 geantwortet.'),
    ).toBeInTheDocument()

    const google = await card(/^Google/)
    expect(within(google).getByText('Wartet auf deine Zustimmung bei Google')).toBeInTheDocument()
    expect(within(google).getByRole('button', { name: 'Bei Google zustimmen' })).toBeInTheDocument()

    const mine = await card(/fastmail\.example/)
    expect(within(mine).getByText('Von dir angehalten')).toBeInTheDocument()
    expect(within(mine).getByRole('button', { name: 'Fortsetzen' })).toBeInTheDocument()
    expect(within(mine).queryByRole('button', { name: 'Jetzt abgleichen' })).toBeNull()

    const switched = await card(/box\.example/)
    expect(
      within(switched).getByText(/Angehalten: Der Abgleich ist gerade aus/),
    ).toBeInTheDocument()
    expect(within(switched).getByRole('button', { name: 'Anhalten' })).toBeInTheDocument()

    const refused = await card(/old\.example/)
    expect(within(refused).getByText('Muss neu verbunden werden')).toBeInTheDocument()
    expect(within(refused).getByText(/hat den Zugang abgelehnt/)).toBeInTheDocument()
  })

  test('sync now and my own pause name the account and its version', async () => {
    const api = accountsApi({
      'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1', version: 7 })]),
      'POST /api/calendar/accounts/:id/sync': { status: 202, body: makeAccount({ id: 'acc-1' }) },
      'PUT /api/calendar/accounts/:id': makeAccount({ id: 'acc-1', state: 'paused' }),
    })
    const { user } = await renderApp('/calendar/accounts')
    const account = await card(/dav\.example\.com/)
    await user.click(within(account).getByRole('button', { name: 'Jetzt abgleichen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/accounts/acc-1/sync')).toHaveLength(1),
    )
    await user.click(within(account).getByRole('button', { name: 'Anhalten' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/calendar/accounts/acc-1')[0]?.body).toEqual({
        paused: true,
        version: 7,
      }),
    )
  })

  test('a new app password starts from empty fields and is never shown again', async () => {
    const api = accountsApi({
      'GET /api/calendar/accounts': page([
        makeAccount({
          id: 'acc-1',
          state: 'needs_reconnect',
          last_code: 'calendar_sync.not_authorized',
          version: 3,
        }),
      ]),
      'PUT /api/calendar/accounts/:id/access': makeAccount({ id: 'acc-1', version: 4 }),
    })
    const { user } = await renderApp('/calendar/accounts')
    const account = await card(/dav\.example\.com/)
    await user.click(within(account).getByRole('button', { name: 'Neues App-Passwort …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Neues App-Passwort' })
    const username = within(dialog).getByRole('textbox', { name: 'Benutzername' })
    const password = within(dialog).getByLabelText('App-Passwort')
    expect(username).toHaveValue('')
    expect(password).toHaveValue('')
    expect(password).toHaveAttribute('type', 'password')
    await user.type(username, 'anna')
    await user.type(password, 'geheim-neu')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('PUT', '/api/calendar/accounts/acc-1/access')[0]?.body).toEqual({
      username: 'anna',
      password: 'geheim-neu',
      version: 3,
    })
    expect(document.body).not.toHaveTextContent('geheim-neu')
    await user.click(within(account).getByRole('button', { name: 'Neues App-Passwort …' }))
    const again = await screen.findByRole('dialog', { name: 'Neues App-Passwort' })
    expect(within(again).getByLabelText('App-Passwort')).toHaveValue('')
  })

  test('disconnecting asks whether the events stay', async () => {
    const api = accountsApi({
      'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1' })]),
      'DELETE /api/calendar/accounts/:id': { status: 204 },
    })
    const { user } = await renderApp('/calendar/accounts')
    await user.click(
      within(await card(/dav\.example\.com/)).getByRole('button', { name: 'Trennen …' }),
    )
    const dialog = await screen.findByRole('dialog', { name: 'Konto trennen?' })
    expect(within(dialog).getByRole('radio', { name: /Termine behalten/ })).toBeChecked()
    await user.click(within(dialog).getByRole('radio', { name: /Termine entfernen/ }))
    await user.click(within(dialog).getByRole('button', { name: 'Trennen' }))
    await waitFor(() => expect(api.find('DELETE', '/api/calendar/accounts/acc-1')).toHaveLength(1))
    expect(api.find('DELETE', '/api/calendar/accounts/acc-1')[0]!.query.get('keep_events')).toBe(
      'false',
    )
  })

  test('a Google account waiting for consent goes to Google', async () => {
    const assign = vi.fn()
    vi.stubGlobal('location', { ...window.location, assign })
    const api = accountsApi({
      'GET /api/calendar/accounts': page([
        makeAccount({ id: 'acc-g', provider: 'google', origins: [], state: 'needs_reconnect' }),
      ]),
      'POST /api/calendar/accounts/:id/authorize': {
        authorization_url: 'https://accounts.google.com/o/oauth2/v2/auth?x=1',
      },
    })
    const { user } = await renderApp('/calendar/accounts')
    await user.click(
      within(await card(/^Google/)).getByRole('button', { name: 'Bei Google zustimmen' }),
    )
    await waitFor(() =>
      expect(assign).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?x=1'),
    )
    expect(api.find('POST', '/api/calendar/accounts/acc-g/authorize')).toHaveLength(1)
    vi.unstubAllGlobals()
  })

  test('back from Google the page says how it went', async () => {
    accountsApi()
    await renderApp('/calendar/accounts?status=denied')
    expect(
      await screen.findByText(
        'Du hast die Zustimmung bei Google abgebrochen; nichts wurde verbunden.',
      ),
    ).toBeInTheDocument()
  })

  test('a refused change is worded', async () => {
    accountsApi({
      'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1' })]),
      'POST /api/calendar/accounts/:id/sync': apiError(409, 'calendar_sync.not_syncing'),
    })
    const { user } = await renderApp('/calendar/accounts')
    const account = await card(/dav\.example\.com/)
    await user.click(within(account).getByRole('button', { name: 'Jetzt abgleichen' }))
    expect(await within(account).findByText(/wird gerade nicht abgeglichen/)).toBeInTheDocument()
  })
})
