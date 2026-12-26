import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeCalendar, makeSubscription } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
const open = makeSpace({ id: 'space-open', name: 'Handbuch', kind: 'open', my_role: 'editor' })
const holidays = makeCalendar({
  id: 'cal-sub',
  space_id: 'space-team',
  name: 'Feiertage',
  kind: 'subscription',
})
const club = makeCalendar({
  id: 'cal-club',
  space_id: 'space-open',
  name: 'Verein',
  kind: 'subscription',
})
const URL = 'webcal://feiertage.example/geheim-7f3a/de.ics'

beforeEach(() => localStorage.clear())

function subscriptionApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team, open]),
    'GET /api/calendars': page([holidays, club]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    ...extra,
  })
}

async function subscribeDialog() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
  await view.user.click(await screen.findByRole('menuitem', { name: 'Kalender abonnieren …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Kalender abonnieren' })
  await view.user.type(within(dialog).getByRole('textbox', { name: 'Adresse' }), URL)
  await view.user.type(within(dialog).getByRole('textbox', { name: 'Name' }), 'Feiertage')
  await view.user.click(within(dialog).getByRole('button', { name: 'Abonnieren' }))
  return { ...view, dialog }
}

async function openSubscription(name = 'Feiertage') {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: `Aktionen für ${name}` }))
  await view.user.click(await screen.findByRole('menuitem', { name: 'Abo verwalten …' }))
  const dialog = await screen.findByRole('dialog', { name: `Abo „${name}“` })
  return { ...view, dialog }
}

describe('subscribing a space to an address', () => {
  test('the address goes once; webcal is the server’s to turn into https', async () => {
    const api = subscriptionApi({
      'POST /api/spaces/:id/calendar-subscriptions': {
        status: 201,
        body: makeSubscription({ calendar_id: 'cal-new', space_id: 'space-team' }),
      },
    })
    await subscribeDialog()
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/spaces/space-team/calendar-subscriptions')[0]!.body).toEqual({
      url: URL,
      name: 'Feiertage',
      color: 'blue',
      time_zone: 'Europe/Berlin',
    })
  })

  test.each([
    ['secrets.key_missing', 'Ohne den Schlüssel der Installation (HERD_SECRET_KEY)'],
    ['subscription.url_not_https', 'Abos gehen nur über https://'],
  ])('a refusal is worded for subscriptions (%s)', async (code, text) => {
    subscriptionApi({ 'POST /api/spaces/:id/calendar-subscriptions': apiError(422, code) })
    const { dialog } = await subscribeDialog()
    expect(await within(dialog).findByText(new RegExp(escape(text)))).toBeInTheDocument()
  })

  test('only with moderate: an editor of every space is offered nothing', async () => {
    subscriptionApi()
    const view = await renderApp('/calendar?date=2026-11-19')
    await view.user.click(await screen.findByRole('button', { name: 'Aktionen für Verein' }))
    const menu = await screen.findByRole('menu')
    expect(within(menu).queryByRole('menuitem', { name: 'Abo verwalten …' })).toBeNull()
  })
})

describe('a subscription', () => {
  test('shows its host only, its state and its last error worded', async () => {
    subscriptionApi({
      'GET /api/spaces/space-team/calendar-subscriptions': page([
        makeSubscription({
          calendar_id: 'cal-sub',
          host: 'feiertage.example',
          fetched_at: '2026-11-18T08:00:00Z',
          failures: 2,
          last_code: 'subscription.http_404',
        }),
      ]),
    })
    const { dialog } = await openSubscription()
    expect(await within(dialog).findByText('feiertage.example')).toBeInTheDocument()
    expect(within(dialog).queryByText(/geheim/)).toBeNull()
    expect(within(dialog).getByText('Aktiv')).toBeInTheDocument()
    expect(within(dialog).getByText('2 Abrufe in Folge gescheitert')).toBeInTheDocument()
    expect(
      within(dialog).getByText('Die Adresse antwortete mit dem HTTP-Status 404.'),
    ).toBeInTheDocument()
  })

  test('a paused one resumes at its version; one fetches now', async () => {
    const api = subscriptionApi({
      'GET /api/spaces/space-team/calendar-subscriptions': page([
        makeSubscription({
          id: 'sub-1',
          calendar_id: 'cal-sub',
          paused_at: '2026-11-18T08:00:00Z',
          failures: 5,
          last_code: 'subscription.timeout',
          version: 3,
        }),
      ]),
      'PATCH /api/calendar-subscriptions/sub-1': makeSubscription({ id: 'sub-1' }),
      'POST /api/calendar-subscriptions/sub-1/fetch': {
        status: 202,
        body: makeSubscription({ id: 'sub-1' }),
      },
    })
    const { dialog, user } = await openSubscription()
    expect(await within(dialog).findByText(/^Pausiert seit/)).toBeInTheDocument()
    expect(within(dialog).getByText('Die Adresse hat nicht rechtzeitig geantwortet.')).toBeVisible()
    await user.click(within(dialog).getByRole('button', { name: 'Fortsetzen' }))
    await waitFor(() =>
      expect(api.find('PATCH', '/api/calendar-subscriptions/sub-1')[0]?.body).toEqual({
        paused: false,
        version: 3,
      }),
    )
    await user.click(within(dialog).getByRole('button', { name: 'Jetzt abrufen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar-subscriptions/sub-1/fetch')).toHaveLength(1),
    )
  })

  test('a 409 loads the current version, and pausing then goes at it', async () => {
    let version = 1
    const api = subscriptionApi({
      'GET /api/spaces/space-team/calendar-subscriptions': () =>
        page([makeSubscription({ id: 'sub-1', calendar_id: 'cal-sub', version })]),
      'PATCH /api/calendar-subscriptions/sub-1': (call: Call) =>
        (call.body as { version: number }).version === 1
          ? apiError(409, 'subscription.version_conflict')
          : makeSubscription({ id: 'sub-1', paused_at: '2026-11-19T08:00:00Z' }),
    })
    const { dialog, user } = await openSubscription()
    version = 2
    await user.click(await within(dialog).findByRole('button', { name: 'Pausieren' }))
    await user.click(await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    await user.click(await within(dialog).findByRole('button', { name: 'Pausieren' }))
    await waitFor(() =>
      expect(api.find('PATCH', '/api/calendar-subscriptions/sub-1')).toHaveLength(2),
    )
    expect(api.find('PATCH', '/api/calendar-subscriptions/sub-1')[1]!.body).toEqual({
      paused: true,
      version: 2,
    })
  })

  test('a new address replaces the old one; ending asks first', async () => {
    const api = subscriptionApi({
      'GET /api/spaces/space-team/calendar-subscriptions': page([
        makeSubscription({ id: 'sub-1', calendar_id: 'cal-sub', version: 4 }),
      ]),
      'PATCH /api/calendar-subscriptions/sub-1': makeSubscription({ id: 'sub-1', version: 5 }),
      'DELETE /api/calendar-subscriptions/sub-1': { status: 204 },
    })
    const { dialog, user } = await openSubscription()
    await user.click(await within(dialog).findByRole('button', { name: 'Adresse ändern' }))
    await user.type(
      within(dialog).getByRole('textbox', { name: 'Neue Adresse' }),
      'https://neu.example/a.ics',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Adresse speichern' }))
    await waitFor(() =>
      expect(api.find('PATCH', '/api/calendar-subscriptions/sub-1')[0]?.body).toEqual({
        url: 'https://neu.example/a.ics',
        version: 4,
      }),
    )
    await user.click(within(dialog).getByRole('button', { name: 'Abo beenden …' }))
    const confirm = await screen.findByRole('alertdialog', { name: 'Abo „Feiertage“ beenden?' })
    await user.click(within(confirm).getByRole('button', { name: 'Abo beenden' }))
    await waitFor(() =>
      expect(api.find('DELETE', '/api/calendar-subscriptions/sub-1')[0]?.query.get('version')).toBe(
        '4',
      ),
    )
  })
})

function escape(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}
