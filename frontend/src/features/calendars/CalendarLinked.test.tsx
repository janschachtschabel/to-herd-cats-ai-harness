import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence, makeSubscription } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// Module review M10a, finding M10a-C-8: the calendar's address opens an event
// (`event`, with `occurrence` the start of one occurrence) or a subscription's dialog
// (`subscription`, the subscription calendar's id), as the activity's „Öffnen“ does.
const SPACE = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5b'
const CAL = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5c'
const EVENT = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5d'
const SUB_CAL = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5e'
const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: SPACE, name: 'Projekt Apfel', my_role: 'moderator' })
const apfel = makeCalendar({ id: CAL, space_id: SPACE, name: 'Apfel' })
const holidays = makeCalendar({
  id: SUB_CAL,
  space_id: SPACE,
  name: 'Feiertage',
  kind: 'subscription',
})
const weekly = makeEvent({
  id: EVENT,
  calendar_id: CAL,
  space_id: SPACE,
  title: 'Jour fixe',
  rrule: 'FREQ=DAILY',
})
const occurrence = (start: string, end: string) =>
  makeOccurrence({
    event_id: EVENT,
    calendar_id: CAL,
    space_id: SPACE,
    title: 'Jour fixe',
    recurring: true,
    recurrence_id: `${start.slice(0, 10)}T10:00:00`,
    start,
    end,
  })

beforeEach(() => localStorage.clear())

function linkedApi(listed: unknown[], extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel, holidays]),
    'GET /api/calendar/events': page(listed),
    'GET /api/calendar/overlays': page([]),
    [`GET /api/events/${EVENT}`]: weekly,
    [`GET /api/events/${EVENT}/attendees`]: page([]),
    ...extra,
  })
}

describe('M10a-C-8: the calendar opened from an address', () => {
  test('`event` and `occurrence` open that occurrence and leave the address', async () => {
    linkedApi([
      occurrence('2026-11-19T09:00:00Z', '2026-11-19T10:00:00Z'),
      occurrence('2026-11-20T09:00:00Z', '2026-11-20T10:00:00Z'),
    ])
    const { router } = await renderApp(
      `/calendar?view=week&date=2026-11-19&event=${EVENT}&occurrence=2026-11-20T09:00:00Z`,
    )
    const dialog = await screen.findByRole('dialog', { name: 'Jour fixe' })
    expect(dialog).toHaveTextContent('Freitag, 20. November 2026')
    await waitFor(() => expect(router.state.location.search).not.toHaveProperty('event'))
    expect(router.state.location.search).not.toHaveProperty('occurrence')
  })

  test('an event the window does not hold opens from its stored row', async () => {
    const single = { ...weekly, rrule: null, title: 'Planung' }
    linkedApi([], { [`GET /api/events/${EVENT}`]: single })
    await renderApp(`/calendar?view=day&date=2026-11-19&event=${EVENT}`)
    const dialog = await screen.findByRole('dialog', { name: 'Planung' })
    expect(dialog).toHaveTextContent('Donnerstag, 19. November 2026')
  })

  test('`subscription` opens the subscription calendar’s dialog', async () => {
    linkedApi([], {
      'GET /api/spaces/:id': team,
      'GET /api/spaces/:id/calendars': page([apfel, holidays]),
      [`GET /api/spaces/${SPACE}/calendar-subscriptions`]: page([
        makeSubscription({
          calendar_id: SUB_CAL,
          space_id: SPACE,
          paused_at: '2026-11-18T08:00:00Z',
        }),
      ]),
    })
    const { router } = await renderApp(`/calendar?space=${SPACE}&subscription=${SUB_CAL}`)
    const dialog = await screen.findByRole('dialog', { name: 'Abo „Feiertage“' })
    expect(within(dialog).getByText(/feiertage\.example/)).toBeInTheDocument()
    await waitFor(() => expect(router.state.location.search).not.toHaveProperty('subscription'))
    expect(router.state.location.search).toMatchObject({ space: SPACE })
  })
})
