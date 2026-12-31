import { cleanup, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { viewerZone } from '@/features/automations/zoned'
import { dayStart } from '@/features/calendars/dates'
import type { Me } from '@/lib/api'
import { apiError, type Call, makeMe, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const TOTP_OFF = { enabled_at: null, recovery_codes_left: 0, unavailable: null }

/** The profile's API: PATCH answers with the new `me` (409 for a stale version). */
function profileApi(me: Me, patch?: (call: Call) => unknown) {
  let current = me
  const api = mockApi({
    'GET /api/auth/me': () => current,
    'GET /api/auth/me/totp': TOTP_OFF,
    'GET /api/auth/me/sessions': page([]),
    'GET /api/spaces': page([]),
    'PATCH /api/auth/me': (call: Call) => {
      if (patch) return patch(call)
      const body = call.body as { time_zone?: string | null; version: number }
      if (body.version !== current.user.version) return apiError(409, 'users.version_conflict')
      current = { ...current, user: { ...current.user, ...body, version: body.version + 1 } }
      return current
    },
  })
  return {
    api,
    current: () => current,
    elsewhere: (version: number) => {
      current = { ...current, user: { ...current.user, version } }
    },
  }
}

/** This browser asked already: no offer of its own in between. */
const offered = (id: string) => localStorage.setItem(`herd.calendar.zoneOffered:${id}`, '1')

describe('the time zone in the profile', () => {
  test('shows that none is set and stores the one chosen', async () => {
    offered('user-none')
    const { api } = profileApi(makeMe(['space.create'], { id: 'user-none', time_zone: null }))
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    expect(select).toHaveValue('')
    expect(within(select).getByRole('option', { name: 'Nicht festgelegt' })).toBeInTheDocument()
    expect(
      screen.getByText(/Arbeitszeiten der Terminsuche und ganztägige Termine/),
    ).toHaveTextContent('Der Kalender zeigt seine Tage und Zeiten darin')
    await user.selectOptions(select, 'Europe/Berlin')
    await waitFor(() =>
      expect(api.find('PATCH', '/api/auth/me')[0]?.body).toEqual({
        time_zone: 'Europe/Berlin',
        version: 1,
      }),
    )
    await waitFor(() => expect(screen.getByLabelText('Zeitzone')).toHaveValue('Europe/Berlin'))
  })

  test('a zone the browser does not list is still shown, and „not set“ clears it', async () => {
    const { api } = profileApi(makeMe(['space.create'], { time_zone: 'Atlantis/Unlisted' }))
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    expect(select).toHaveValue('Atlantis/Unlisted')
    await user.selectOptions(select, '')
    await waitFor(() =>
      expect(api.find('PATCH', '/api/auth/me')[0]?.body).toEqual({ time_zone: null, version: 1 }),
    )
  })

  test('a version changed elsewhere is read again and the zone stored once more', async () => {
    offered('user-none')
    const profile = profileApi(makeMe(['space.create'], { id: 'user-none', time_zone: null }))
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    profile.elsewhere(4) // another tab
    await user.selectOptions(select, 'Asia/Tokyo')
    await waitFor(() => expect(profile.current().user.time_zone).toBe('Asia/Tokyo'))
    expect(profile.api.find('PATCH', '/api/auth/me').map((c) => c.body)).toEqual([
      { time_zone: 'Asia/Tokyo', version: 1 },
      { time_zone: 'Asia/Tokyo', version: 4 },
    ])
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  test('if the zone cannot be stored, the person is told and the old one stays', async () => {
    profileApi(makeMe(['space.create'], { time_zone: 'Europe/Berlin' }), () =>
      apiError(422, 'users.invalid_time_zone'),
    )
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    await user.selectOptions(select, 'Asia/Tokyo')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Die Zeitzone wurde nicht gespeichert.')
    expect(alert).toHaveTextContent('Diese Zeitzone kennt der Server nicht.')
    expect(screen.getByLabelText('Zeitzone')).toHaveValue('Europe/Berlin')
    await user.click(within(alert).getByRole('button', { name: 'Schließen' }))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})

/** The calendar's API around a person; PATCH stores the zone as the server would. */
function calendarVisit(me: Me) {
  let stored = me
  const api = mockApi({
    ...shellRoutes(me, []),
    'GET /api/auth/me': () => stored,
    'PATCH /api/auth/me': (call: Call) => {
      const body = call.body as { time_zone?: string | null; version: number }
      stored = { ...stored, user: { ...stored.user, ...body, version: body.version + 1 } }
      return stored
    },
    'GET /api/calendars': page([]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
  })
  return { api, stored: () => stored }
}

describe('the time zone and the calendar', () => {
  test('the calendar opened first stores the browser’s too', async () => {
    const visit = calendarVisit(makeMe([], { id: 'user-zone-1', time_zone: null }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() =>
      expect(visit.api.find('PATCH', '/api/auth/me').map((c) => c.body)).toEqual([
        { time_zone: viewerZone(), version: 1 },
      ]),
    )
    await waitFor(() => expect(visit.stored().user.time_zone).toBe(viewerZone()))
  })

  test('the calendar shows its days in the profile’s zone and stores nothing', async () => {
    const visit = calendarVisit(makeMe([], { id: 'user-zone-2', time_zone: 'Pacific/Auckland' }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(visit.api.find('GET', '/api/calendar/events')).not.toHaveLength(0))
    const asked = visit.api.find('GET', '/api/calendar/events')[0]!
    expect(asked.query.get('time_zone')).toBe('Pacific/Auckland')
    expect(asked.query.get('from')).toBe(dayStart('2026-10-26', 'Pacific/Auckland'))
    expect(visit.api.find('PATCH', '/api/auth/me')).toHaveLength(0)
  })

  test('a zone cleared in the profile is not set again by the calendar in this browser', async () => {
    const first = calendarVisit(makeMe([], { id: 'user-zone-3', time_zone: null }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(first.api.find('PATCH', '/api/auth/me')).toHaveLength(1))
    cleanup()
    const again = calendarVisit(makeMe([], { id: 'user-zone-3', time_zone: null }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(again.api.find('GET', '/api/calendar/events')).not.toHaveLength(0))
    expect(again.api.find('PATCH', '/api/auth/me')).toHaveLength(0)
  })

  test('leaving the calendar before the zone is stored still marks this browser', async () => {
    const me = makeMe([], { id: 'user-zone-4', time_zone: null })
    let answer: (value: unknown) => void = () => {}
    const first = mockApi({
      ...shellRoutes(me, []),
      'GET /api/auth/me': me,
      'PATCH /api/auth/me': () => new Promise((resolve) => (answer = resolve)),
      'GET /api/calendars': page([]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/overlays': page([]),
    })
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(first.find('PATCH', '/api/auth/me')).toHaveLength(1))
    cleanup() // she leaves before the answer comes
    answer({ ...me, user: { ...me.user, time_zone: viewerZone(), version: 2 } })
    await waitFor(() =>
      expect(localStorage.getItem('herd.calendar.zoneOffered:user-zone-4')).not.toBeNull(),
    )
    const again = calendarVisit(makeMe([], { id: 'user-zone-4', time_zone: null }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(again.api.find('GET', '/api/calendar/events')).not.toHaveLength(0))
    expect(again.api.find('PATCH', '/api/auth/me')).toHaveLength(0)
  })

  test('the calendar names its zone, and links to the profile when the browser’s differs', async () => {
    const other = viewerZone() === 'Pacific/Auckland' ? 'Asia/Tokyo' : 'Pacific/Auckland'
    calendarVisit(makeMe([], { id: 'user-zone-5', time_zone: other }))
    await renderApp('/calendar?date=2026-11-19')
    const note = await screen.findByText(new RegExp(`Zeiten in ${other}`))
    expect(note).toHaveTextContent(viewerZone())
    expect(within(note).getByRole('link', { name: 'Im Profil ändern' })).toHaveAttribute(
      'href',
      '/profile',
    )
    cleanup()
    calendarVisit(makeMe([], { id: 'user-zone-6', time_zone: viewerZone() }))
    await renderApp('/calendar?date=2026-11-19')
    const same = await screen.findByText(new RegExp(`Zeiten in ${viewerZone()}`))
    expect(within(same).queryByRole('link')).toBeNull()
  })
})
