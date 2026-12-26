import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeFeed } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const SECRET = 'herd_cal_wegwerf-nur-im-test-000000000000000000'
const withFeeds = makeMe(['calendar.feed'], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const NO_TOTP = { enabled_at: null, recovery_codes_left: 0, unavailable: null }

beforeEach(() => localStorage.clear())

function feedApi(me = withFeeds, extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/auth/me/totp': NO_TOTP,
    'GET /api/calendar/feeds': page([]),
    ...extra,
  })
}

async function openFeeds() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
  await view.user.click(await screen.findByRole('menuitem', { name: 'Feeds …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Feeds für andere Kalender-Apps' })
  return { ...view, dialog }
}

describe('feeds', () => {
  test('without calendar.feed nothing is offered', async () => {
    feedApi(makeMe([], { id: 'user-me' }))
    await renderApp('/calendar?date=2026-11-19')
    await screen.findByRole('button', { name: 'Aktionen für Apfel' })
    expect(screen.queryByRole('button', { name: 'Kalender verwalten' })).toBeNull()
  })

  test('a new feed shows its address and token once, then never again', async () => {
    const created = makeFeed({ id: 'feed-1', calendar_id: 'cal-team', busy_only: true })
    let listed: unknown[] = []
    const api = feedApi(withFeeds, {
      'GET /api/calendar/feeds': () => page(listed),
      'POST /api/calendar/feeds': () => {
        listed = [created]
        return { status: 201, body: { ...created, secret: SECRET } }
      },
    })
    const { dialog, user } = await openFeeds()
    expect(await within(dialog).findByText('Noch keine Feeds.')).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Neuer Feed' }))
    await user.selectOptions(within(dialog).getByRole('combobox', { name: 'Kalender' }), 'Apfel')
    await user.click(within(dialog).getByRole('checkbox', { name: 'Nur belegte Zeiten' }))
    await user.click(within(dialog).getByRole('button', { name: 'Feed anlegen' }))
    const secret = await within(dialog).findByRole('region', { name: 'Zugang zum neuen Feed' })
    expect(within(secret).getByLabelText('Adresse')).toHaveValue(
      `${window.location.origin}/api/calendar/feeds/feed-1.ics`,
    )
    expect(within(secret).getByLabelText('Benutzername')).toHaveValue('feed-1')
    expect(within(secret).getByLabelText('Passwort (Token)')).toHaveValue(SECRET)
    expect(within(secret).getByRole('button', { name: 'Passwort kopieren' })).toBeInTheDocument()
    expect(within(secret).getByText(/nur dieses eine Mal/)).toBeInTheDocument()
    expect(api.find('POST', '/api/calendar/feeds')[0]!.body).toEqual({
      calendar_id: 'cal-team',
      busy_only: true,
    })
    await user.click(within(secret).getByRole('button', { name: 'Fertig' }))
    expect(within(dialog).queryByDisplayValue(SECRET)).toBeNull()
    const row = await within(dialog).findByRole('article', { name: 'Apfel' })
    expect(within(row).getByText('Nur belegte Zeiten')).toBeInTheDocument()
    expect(within(row).getByText('noch nie')).toBeInTheDocument()
  })

  test('Escape while the token is shown asks first; staying keeps it, leaving drops it', async () => {
    feedApi(withFeeds, {
      'POST /api/calendar/feeds': { status: 201, body: { ...makeFeed(), secret: SECRET } },
    })
    const { dialog, user } = await openFeeds()
    await user.click(await within(dialog).findByRole('button', { name: 'Neuer Feed' }))
    await user.click(within(dialog).getByRole('button', { name: 'Feed anlegen' }))
    await within(dialog).findByRole('region', { name: 'Zugang zum neuen Feed' })
    await user.keyboard('{Escape}')
    const ask = await screen.findByRole('alertdialog', { name: 'Passwort nicht mehr anzeigen?' })
    await user.click(within(ask).getByRole('button', { name: 'Abbrechen' }))
    await waitFor(() =>
      expect(
        screen.queryByRole('alertdialog', { name: 'Passwort nicht mehr anzeigen?' }),
      ).toBeNull(),
    )
    expect(within(dialog).getByDisplayValue(SECRET)).toBeInTheDocument()
    await user.keyboard('{Escape}')
    const again = await screen.findByRole('alertdialog', { name: 'Passwort nicht mehr anzeigen?' })
    await user.click(within(again).getByRole('button', { name: 'Trotzdem schließen' }))
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())
    expect(screen.queryByDisplayValue(SECRET)).toBeNull()
    // Opened again, the list is there and the token is not.
    await user.click(screen.getByRole('button', { name: 'Kalender verwalten' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Feeds …' }))
    await screen.findByRole('dialog', { name: 'Feeds für andere Kalender-Apps' })
    expect(screen.queryByDisplayValue(SECRET)).toBeNull()
  })

  test('without a token shown, Escape closes at once', async () => {
    feedApi()
    const { user } = await openFeeds()
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  test('„Meine Termine“ is a feed without a calendar', async () => {
    const api = feedApi(withFeeds, {
      'POST /api/calendar/feeds': { status: 201, body: { ...makeFeed(), secret: SECRET } },
    })
    const { dialog, user } = await openFeeds()
    await user.click(await within(dialog).findByRole('button', { name: 'Neuer Feed' }))
    expect(within(dialog).getByRole('combobox', { name: 'Kalender' })).toHaveDisplayValue(
      'Meine Termine',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Feed anlegen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/feeds')[0]?.body).toEqual({
        calendar_id: null,
        busy_only: false,
      }),
    )
  })

  test('a person with TOTP gives a current code, as for an access token', async () => {
    const api = feedApi(withFeeds, {
      'GET /api/auth/me/totp': { ...NO_TOTP, enabled_at: '2026-11-16T12:00:00Z' },
      'POST /api/calendar/feeds': { status: 201, body: { ...makeFeed(), secret: SECRET } },
    })
    const { dialog, user } = await openFeeds()
    await user.click(await within(dialog).findByRole('button', { name: 'Neuer Feed' }))
    await user.type(
      await within(dialog).findByLabelText('Code aus der Authenticator-App'),
      '123456',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Feed anlegen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/feeds')[0]?.body).toMatchObject({
        second_factor_code: '123456',
      }),
    )
  })

  test('the list names last use; revoking asks first; a revoked one says so', async () => {
    const api = feedApi(withFeeds, {
      'GET /api/calendar/feeds': page([
        makeFeed({ id: 'feed-1', last_used_at: '2026-11-18T09:30:00Z' }),
        makeFeed({ id: 'feed-2', calendar_id: 'cal-gone', revoked_at: '2026-11-17T08:00:00Z' }),
      ]),
      'DELETE /api/calendar/feeds/feed-1': { status: 204 },
    })
    const { dialog, user } = await openFeeds()
    const mine = await within(dialog).findByRole('article', { name: 'Meine Termine' })
    expect(within(mine).queryByText('noch nie')).toBeNull()
    const gone = within(dialog).getByRole('article', { name: 'Kalender' })
    expect(within(gone).getByText(/^Widerrufen am/)).toBeInTheDocument()
    expect(within(gone).queryByRole('button', { name: /widerrufen/ })).toBeNull()
    await user.click(within(mine).getByRole('button', { name: 'Feed „Meine Termine“ widerrufen' }))
    const confirm = await screen.findByRole('alertdialog', { name: 'Feed widerrufen?' })
    await user.click(within(confirm).getByRole('button', { name: 'Widerrufen' }))
    await waitFor(() => expect(api.find('DELETE', '/api/calendar/feeds/feed-1')).toHaveLength(1))
  })
})

describe('refused feeds', () => {
  test.each([
    [{ status: 503, code: 'calendar.secret_key_missing' }, /Nur-belegt-Feed braucht den Schlüssel/],
    [{ status: 409, code: 'calendar.feed_limit' }, /schon zehn Feeds/],
    [{ status: 403, code: 'auth.second_factor_required' }, /aktuellen Code/],
  ])('are worded for feeds (%#)', async ({ status, code }, text) => {
    feedApi(withFeeds, { 'POST /api/calendar/feeds': apiError(status, code) })
    const { dialog, user } = await openFeeds()
    await user.click(await within(dialog).findByRole('button', { name: 'Neuer Feed' }))
    await user.click(within(dialog).getByRole('button', { name: 'Feed anlegen' }))
    expect(await within(dialog).findByText(text)).toBeInTheDocument()
  })
})
