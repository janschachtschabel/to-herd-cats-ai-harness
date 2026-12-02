import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarKeys } from '../keys'

// Re-check of the M10a fix waves (recheck-m10a.md), finding C-1's rest: the opened
// occurrence of a series follows the window, the stored row follows its own request.
// The two answer apart, and an override made meanwhile is another row.
const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
// A weekly series; its first occurrence Thursday 19 November 2026, 10:00–11:00 Berlin.
const weekly = makeEvent({
  id: 'weekly',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  starts_at: '2026-11-19T09:00:00Z',
  ends_at: '2026-11-19T10:00:00Z',
  rrule: 'FREQ=WEEKLY',
  version: 3,
})
const thursday = makeOccurrence({
  event_id: 'weekly',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  recurring: true,
  recurrence_id: '2026-11-19T10:00:00',
})

beforeEach(() => localStorage.clear())

describe('RC-M10a-5: the series answered, the window has not yet', () => {
  test('a new start for the whole series is saved as the time the form shows', async () => {
    let stored = weekly
    let windows = 0
    const api = mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      // The first answer; every later one is still on its way (a slow or failing
      // window: grid views load page after page).
      'GET /api/calendar/events': () =>
        windows++ === 0 ? page([thursday]) : new Promise(() => undefined),
      'GET /api/events/weekly': () => stored,
      'GET /api/events/weekly/attendees': page([]),
      'PATCH /api/events/weekly': () => stored,
    })
    const view = await renderApp('/calendar?view=day&date=2026-11-19')
    await view.user.click(await screen.findByRole('button', { name: /Planung/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Planung' })
    await within(dialog).findByRole('button', { name: 'Bearbeiten' })
    // A colleague moved the whole series to 14:00: `calendar.changed` asks both again,
    // and the event's row answers first.
    stored = {
      ...weekly,
      starts_at: '2026-11-19T13:00:00Z',
      ends_at: '2026-11-19T14:00:00Z',
      version: 4,
    }
    void view.queryClient.invalidateQueries({ queryKey: calendarKeys.all })
    await waitFor(() => expect(api.find('GET', '/api/events/weekly').length).toBeGreaterThan(1))
    await view.user.click(within(dialog).getByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    const start = within(form).getByLabelText('Beginnt um') as HTMLInputElement
    // Either the form already knows the series moved, or it must not save from 10:00.
    if (start.value !== '10:00') return
    if (screen.queryByText(/Aktuelle Fassung laden/)) return
    fireEvent.change(start, { target: { value: '16:00' } })
    await view.user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin ändern' })
    await view.user.click(within(scope).getByLabelText('Alle Termine der Serie'))
    await waitFor(() => expect(api.find('PATCH', '/api/events/weekly').length).toBeGreaterThan(0))
    // The form read „10:00 → 16:00“; 16:00 in Berlin is 15:00 UTC. Sent at the current
    // version (no 409 can catch it): the colleague's 14:00 plus her six hours.
    for (const call of api.find('PATCH', '/api/events/weekly'))
      expect(call.body).toMatchObject({ version: 4, starts_at: '2026-11-19T15:00:00.000Z' })
  })
})

describe('RC-M10a-6: the opened occurrence became an override meanwhile', () => {
  test('the look at it shows the override, not the series with the override’s time', async () => {
    let listed = [thursday]
    const override = {
      ...weekly,
      id: 'moved-one',
      series_id: 'weekly',
      recurrence_id: '2026-11-19T10:00:00',
      rrule: null,
      title: 'Planung im großen Raum',
      location: 'Raum 4',
      starts_at: '2026-11-19T13:00:00Z',
      ends_at: '2026-11-19T14:00:00Z',
      version: 1,
    }
    const api = mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': () => page(listed),
      'GET /api/events/weekly': weekly,
      'GET /api/events/weekly/attendees': page([]),
      'GET /api/events/moved-one': override,
      'GET /api/events/moved-one/attendees': page([]),
    })
    const view = await renderApp('/calendar?view=day&date=2026-11-19')
    await view.user.click(await screen.findByRole('button', { name: /Planung/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Planung' })
    await within(dialog).findByRole('button', { name: 'Bearbeiten' })
    // A colleague moved this one occurrence to 14:00 in another room, under a new title.
    listed = [
      {
        ...thursday,
        event_id: 'moved-one',
        series_id: 'weekly',
        title: override.title,
        location: override.location,
        start: override.starts_at,
        end: override.ends_at,
      },
    ]
    await view.queryClient.invalidateQueries({ queryKey: calendarKeys.all })
    const open = await screen.findByRole('dialog')
    await waitFor(() => expect(open).toHaveTextContent(/–1[45]:00/))
    // The time is the override's; so must be the title and the place it is shown with.
    expect(open).toHaveTextContent('Planung im großen Raum')
    expect(open).toHaveTextContent('Raum 4')
    expect(api.find('GET', '/api/events/moved-one').length).toBeGreaterThan(0)
  })
})

// The activity's „Öffnen“ of an invitation to a series leads to the day of the series'
// start with `event` alone (`activity/CalendarSentences.calendarTarget`).
const SERIES = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5d'

describe('RC-M10a-7: „Öffnen“ of an invitation to a series whose first day is free', () => {
  test('the series opens (to answer it), not „gibt es so nicht mehr“', async () => {
    // The organiser moved the first occurrence to another day (an override): the day
    // of the series' start holds no occurrence of it. The invitation stands.
    const invited = { ...weekly, id: SERIES }
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/overlays': page([]),
      [`GET /api/events/${SERIES}`]: invited,
      [`GET /api/events/${SERIES}/attendees`]: page([]),
    })
    await renderApp(`/calendar?view=day&date=2026-11-19&event=${SERIES}`)
    const dialog = await screen.findByRole('dialog', { name: 'Planung' })
    await within(dialog).findAllByText(/Teil einer Serie|Als \.ics-Datei|nicht mehr/)
    expect(dialog).not.toHaveTextContent('Diesen Termin gibt es so nicht mehr.')
  })
})
