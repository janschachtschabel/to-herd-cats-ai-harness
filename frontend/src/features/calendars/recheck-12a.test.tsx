/** Re-check of the fix wave of M10 Task 12a: each test proves one finding (RC12a-n)
 *  and fails until it is fixed. */
import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeAttendee, makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const ZONE = 'Europe/Berlin'
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })

beforeEach(() => localStorage.clear())

describe('RC12a-1: changing one occurrence of a series', () => {
  test('the question names the opened occurrence, not the whole series alone', async () => {
    // A daily series; its occurrence of 19 November is opened. Left out as a whole,
    // the series' other days count as free: a slot on tomorrow's occurrence is
    // offered, and „frei“ is said of a time the same people sit in the same series.
    const me = makeMe(['directory.read'], { id: 'user-me', time_zone: ZONE })
    const api = mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([
        makeOccurrence({
          event_id: 'ev',
          calendar_id: 'cal-team',
          space_id: 'space-team',
          recurring: true,
          recurrence_id: '2026-11-19T10:00:00',
        }),
      ]),
      'GET /api/calendar/overlays': page([]),
      'GET /api/events/ev': makeEvent({
        id: 'ev',
        calendar_id: 'cal-team',
        space_id: 'space-team',
        starts_at: '2026-11-16T09:00:00Z',
        ends_at: '2026-11-16T10:00:00Z',
        rrule: 'FREQ=DAILY',
        organizer: { type: 'user', id: 'user-me' },
      }),
      'GET /api/events/ev/reminders': { minutes: [] },
      'GET /api/events/ev/attendees': page([
        makeAttendee({ principal_id: 'user-lea', name: 'Lea Löwe' }),
      ]),
      'POST /api/calendar/freebusy': { people: [], not_computable: [] },
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    await within(dialog).findByRole('region', { name: 'Verfügbarkeit' })
    await waitFor(() => expect(api.find('POST', '/api/calendar/freebusy')).not.toHaveLength(0))
    const body = api.find('POST', '/api/calendar/freebusy')[0]!.body
    expect(JSON.stringify(body)).toContain('"ev"')
    // However the parameter is called: the occurrence is named beside the series.
    expect(JSON.stringify(body)).toContain('2026-11-19T10:00:00')
  })
})
