/** Review of M10 Task 12a: each test proves one finding (R12a-n) and fails until it
 *  is fixed. */
import { cleanup, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import type { Me, Schemas } from '@/lib/api'
import { type Call, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeAttendee, makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { renderWithQuery } from '@/test/withQuery'
import { Availability } from './availability/Availability'
import { newValues, valuesOf } from './event/form'

type Overlay = Schemas['OverlayOut']

const ZONE = 'Europe/Berlin'
const ME = [{ id: 'user-me', name: 'Du', kind: 'user' as const }]
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })

beforeEach(() => localStorage.clear())
afterEach(() => vi.useRealTimers())

describe('R12a-1: „frei“ is said of the whole chosen time', () => {
  test('an event that runs past midnight is not called free by its first day alone', async () => {
    // Busy 00:30–01:30 on the 20th in Berlin; the server answers within what is asked.
    const busy = { start: '2026-11-19T23:30:00Z', end: '2026-11-20T00:30:00Z' }
    const api = mockApi({
      'POST /api/calendar/freebusy': (call: Call) => {
        const asked = call.body as { start: string; end: string }
        const inside = asked.start < busy.end && busy.start < asked.end
        return {
          people: [{ person_id: 'user-me', busy: inside ? [busy] : [] }],
          not_computable: [],
        }
      },
    })
    const values = {
      ...newValues({ calendarId: 'c', day: '2026-11-19', zone: ZONE }),
      startTime: '22:00',
      endDate: '2026-11-20',
      endTime: '02:00',
    }
    renderWithQuery(<Availability people={ME} addresses={[]} values={values} onPick={() => {}} />)
    await waitFor(() => expect(api.find('POST', '/api/calendar/freebusy')).not.toHaveLength(0))
    const mine = await screen.findByRole('group', { name: 'Du' })
    // She is busy from 00:30 to 01:30, inside the chosen 22:00–02:00.
    expect(within(mine).queryByText('Frei zur gewählten Zeit')).toBeNull()
  })
})

describe('R12a-2: changing an event', () => {
  test('the event itself does not make its own people busy at its own time', async () => {
    const me = makeMe(['directory.read'], { id: 'user-me', time_zone: ZONE })
    const own = { start: '2026-11-19T09:00:00Z', end: '2026-11-19T10:00:00Z' }
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([
        makeOccurrence({ event_id: 'ev', calendar_id: 'cal-team', space_id: 'space-team' }),
      ]),
      'GET /api/calendar/overlays': page([]),
      'GET /api/events/ev': makeEvent({
        id: 'ev',
        calendar_id: 'cal-team',
        space_id: 'space-team',
        organizer: { type: 'user', id: 'user-me' },
      }),
      'GET /api/events/ev/reminders': { minutes: [] },
      'GET /api/events/ev/attendees': page([
        makeAttendee({ principal_id: 'user-lea', name: 'Lea Löwe' }),
      ]),
      // Everyone's only busy time is this very event; a question that names the event
      // (however the parameter is called) is answered without it.
      'POST /api/calendar/freebusy': (call: Call) => {
        const named = JSON.stringify(call.body).includes('"ev"')
        return {
          people: ['user-me', 'user-lea'].map((id) => ({
            person_id: id,
            busy: named ? [] : [own],
          })),
          not_computable: [],
        }
      },
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const section = await within(dialog).findByRole('region', { name: 'Verfügbarkeit' })
    const lea = await within(section).findByRole('group', { name: 'Lea Löwe' })
    // Nothing was changed: nobody clashes with anything but the event being edited.
    expect(within(lea).queryByText('Belegt zur gewählten Zeit')).toBeNull()
    expect(within(lea).getByText('Frei zur gewählten Zeit')).toBeInTheDocument()
  })
})

describe('R12a-3: „Zeit finden“ offers no time that is over', () => {
  test('a search from today starts now, not this morning', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-19T14:02:00Z')) // 15:02 in Berlin
    const api = mockApi({
      'POST /api/calendar/freebusy': { people: [], not_computable: [] },
      'POST /api/calendar/free-slots': { items: [], next_cursor: null, not_considered: [] },
    })
    const values = newValues({ calendarId: 'c', day: '2026-11-19', zone: ZONE })
    const { user } = renderWithQuery(
      <Availability people={ME} addresses={[]} values={values} onPick={() => {}} />,
    )
    await user.click(screen.getByRole('button', { name: 'Zeit finden' }))
    const find = await screen.findByRole('dialog', { name: 'Zeit finden' })
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    await waitFor(() => expect(api.find('POST', '/api/calendar/free-slots')).toHaveLength(1))
    const asked = api.find('POST', '/api/calendar/free-slots')[0]!.body as { start: string }
    expect(Date.parse(asked.start)).toBeGreaterThanOrEqual(Date.parse('2026-11-19T14:02:00Z'))
  })
})

describe('R12a-4: the month keeps showing events beside overlays', () => {
  test('three sprints across a day do not push its only event out of sight', async () => {
    const sprint = (n: number): Overlay => ({
      kind: 'sprints',
      id: `sprint-${n}`,
      space_id: 'space-team',
      starts_on: '2026-11-16',
      ends_on: '2026-11-27',
      ref: `sprint-${n}`,
      title: `Sprint ${n}`,
      at: null,
    })
    const me = makeMe([], { id: 'user-me', time_zone: ZONE })
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([
        makeOccurrence({ title: 'Teamrunde', calendar_id: 'cal-team', space_id: 'space-team' }),
      ]),
      'GET /api/calendar/overlays': page([sprint(1), sprint(2), sprint(3)]),
    })
    await renderApp('/calendar?date=2026-11-19')
    const day = await screen.findByRole('gridcell', { name: /19\. November 2026/ })
    await within(day).findByRole('link', { name: /^Sprint 1/ })
    expect(await within(day).findByRole('button', { name: /Teamrunde/ })).toBeInTheDocument()
  })
})

describe('R12a-5: a zone set in the profile and cleared later', () => {
  function visit(me: Me) {
    return mockApi({
      ...shellRoutes(me, []),
      'GET /api/auth/me': me,
      'PATCH /api/auth/me': (call: Call) => ({
        ...me,
        user: { ...me.user, ...(call.body as object), version: me.user.version + 1 },
      }),
      'GET /api/calendars': page([]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/overlays': page([]),
    })
  }

  test('is not set again by a calendar this browser has shown before', async () => {
    const first = visit(makeMe([], { id: 'user-zone-r6', time_zone: 'Asia/Tokyo' }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(first.find('GET', '/api/calendar/events')).not.toHaveLength(0))
    cleanup()
    // She clears the zone in her profile, then opens the calendar again.
    const again = visit(makeMe([], { id: 'user-zone-r6', time_zone: null }))
    await renderApp('/calendar?date=2026-11-19')
    await waitFor(() => expect(again.find('GET', '/api/calendar/events')).not.toHaveLength(0))
    await new Promise((resolve) => setTimeout(resolve, 50))
    expect(again.find('PATCH', '/api/auth/me')).toHaveLength(0)
  })
})

describe('R12a-6: the agenda with overlays alone', () => {
  test('does not say that the range is empty above what it lists', async () => {
    const me = makeMe([], { id: 'user-me', time_zone: ZONE })
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/overlays': page([
        {
          kind: 'tickets',
          id: 'ticket-1',
          space_id: 'space-team',
          starts_on: '2026-11-19',
          ends_on: '2026-11-19',
          ref: 'HC-12',
          title: 'Angebot prüfen',
          at: null,
        } satisfies Overlay,
      ]),
    })
    await renderApp('/calendar?date=2026-11-19&view=agenda')
    await screen.findByRole('link', { name: /^HC-12 Angebot prüfen/ })
    expect(screen.queryByText('Keine Termine in diesem Zeitraum.')).toBeNull()
  })
})

describe('R12a-7: an event in a zone this browser does not know', () => {
  test('still opens in the form (the availability is guarded, the form is not)', () => {
    const event = makeEvent({ time_zone: 'Atlantis/Unlisted' })
    expect(() => valuesOf(event, null, event, ZONE)).not.toThrow()
  })
})
