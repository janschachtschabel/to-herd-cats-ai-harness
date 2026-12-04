import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { availabilityApi } from '@/test/availability'
import { makeAttendee, makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { renderWithQuery } from '@/test/withQuery'
import { dayStart } from '../dates'
import { newValues } from '../event/form'
import { Availability } from './Availability'

const ZONE = 'Europe/Berlin'

beforeEach(() => localStorage.clear())
afterEach(() => vi.useRealTimers())

async function openCreate() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
  const dialog = await screen.findByRole('dialog', { name: 'Neuer Termin' })
  return { ...view, dialog }
}

async function invite(
  user: Awaited<ReturnType<typeof openCreate>>['user'],
  dialog: HTMLElement,
  name: string,
) {
  await user.type(
    within(dialog).getByRole('combobox', { name: 'Person oder Agent einladen' }),
    name.slice(0, 2),
  )
  const listbox = await within(dialog).findByRole('listbox')
  await user.click(await within(listbox).findByRole('option', { name: new RegExp(name) }))
}

describe('availability in the event dialog', () => {
  test('a zone this browser does not know is drawn in the browser’s, not dropped', async () => {
    mockApi({
      'POST /api/calendar/freebusy': {
        people: [
          {
            person_id: 'user-me',
            busy: [{ start: '2026-11-19T13:00:00Z', end: '2026-11-19T14:00:00Z' }],
          },
        ],
        not_computable: [],
      },
    })
    const values = { ...newValues({ calendarId: 'c', day: '2026-11-19', zone: 'UTC' }) }
    renderWithQuery(
      <Availability
        people={[{ id: 'user-me', name: 'Du', kind: 'user' }]}
        addresses={[]}
        values={{ ...values, zone: 'Atlantis/Unlisted' }}
        onPick={() => {}}
      />,
    )
    const mine = await screen.findByRole('group', { name: 'Du' })
    expect(await within(mine).findByRole('list', { name: 'Belegt' })).toHaveTextContent(
      '13:00–14:00',
    )
  })

  test('busy bars of each person on the event’s day, listed as times, a clash said in words', async () => {
    const api = availabilityApi({
      'POST /api/calendar/freebusy': (call: { body: { people: string[] } }) => ({
        people: call.body.people.map((id) => ({
          person_id: id,
          busy:
            id === 'user-ben'
              ? [{ start: '2026-11-19T08:30:00Z', end: '2026-11-19T09:30:00Z' }]
              : [{ start: '2026-11-19T13:00:00Z', end: '2026-11-19T14:00:00Z' }],
        })),
        not_computable: [],
      }),
    })
    const { user, dialog } = await openCreate()
    await invite(user, dialog, 'Ben Berg')
    const section = await within(dialog).findByRole('region', { name: 'Verfügbarkeit' })
    const ben = await within(section).findByRole('group', { name: 'Ben Berg' })
    expect(await within(ben).findByText('Belegt zur gewählten Zeit')).toBeInTheDocument()
    expect(within(ben).getByRole('list', { name: 'Belegt' })).toHaveTextContent('09:30–10:30')
    const mine = within(section).getByRole('group', { name: 'Du' })
    expect(within(mine).getByText('Frei zur gewählten Zeit')).toBeInTheDocument()
    expect(within(mine).getByRole('list', { name: 'Belegt' })).toHaveTextContent('14:00–15:00')
    const asked = api.find('POST', '/api/calendar/freebusy').at(-1)!
    expect(asked.body).toEqual({
      people: ['user-me', 'user-ben'],
      start: dayStart('2026-11-19', ZONE),
      end: dayStart('2026-11-20', ZONE),
    })
  })

  test('agents are free, a dense calendar is not computable, addresses are not asked', async () => {
    availabilityApi({
      'POST /api/calendar/freebusy': {
        people: [
          { person_id: 'user-me', busy: [] },
          { person_id: 'agent-1', busy: [] },
        ],
        not_computable: ['user-ben'],
      },
    })
    const { user, dialog } = await openCreate()
    await invite(user, dialog, 'Ben Berg')
    await invite(user, dialog, 'Protokollant')
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'gast@example.org')
    await user.click(within(dialog).getByRole('button', { name: 'Adresse hinzufügen' }))
    const section = await within(dialog).findByRole('region', { name: 'Verfügbarkeit' })
    const ben = await within(section).findByRole('group', { name: 'Ben Berg' })
    expect(
      await within(ben).findByText('Nicht berechenbar: zu viele Termine in diesem Zeitraum'),
    ).toBeInTheDocument()
    expect(
      within(within(section).getByRole('group', { name: 'Protokollant' })).getByText(
        'Agent, immer frei',
      ),
    ).toBeInTheDocument()
    expect(within(section).getByText(/Adressen außerhalb des Systems/)).toHaveTextContent(
      'gast@example.org',
    )
  })

  test('asked too often: a hint, and asking again on request', async () => {
    let limited = true
    availabilityApi({
      'POST /api/calendar/freebusy': () =>
        limited
          ? apiError(429, 'calendar.freebusy_limited')
          : { people: [{ person_id: 'user-me', busy: [] }], not_computable: [] },
    })
    const { user, dialog } = await openCreate()
    const section = await within(dialog).findByRole('region', { name: 'Verfügbarkeit' })
    expect(await within(section).findByText(/höchstens 60 Mal in 10 Minuten/)).toBeInTheDocument()
    limited = false
    await user.click(within(section).getByRole('button', { name: 'Erneut versuchen' }))
    expect(await within(section).findByText('Frei zur gewählten Zeit')).toBeInTheDocument()
  })

  test('without the directory there is no availability and nothing is asked', async () => {
    const api = availabilityApi({}, [])
    const { dialog } = await openCreate()
    await within(dialog).findByLabelText('Titel')
    expect(within(dialog).queryByRole('region', { name: 'Verfügbarkeit' })).toBeNull()
    expect(api.find('POST', '/api/calendar/freebusy')).toHaveLength(0)
  })

  test('changing an event shows its attendees; the event itself is left out', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-18T12:00:00Z'))
    const me = makeMe(['directory.read'], { id: 'user-me', time_zone: ZONE })
    const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
    const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
    const api = mockApi({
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
      'GET /api/events/ev/attendees': page([
        makeAttendee({ principal_id: 'user-lea', name: 'Lea Löwe' }),
        makeAttendee({ principal_id: 'user-ben', name: 'Ben Berg', response: 'declined' }),
      ]),
      'POST /api/calendar/freebusy': {
        people: [
          { person_id: 'user-lea', busy: [] },
          { person_id: 'user-me', busy: [] },
        ],
        not_computable: [],
      },
      'GET /api/events/ev/reminders': { minutes: [] },
      'POST /api/calendar/free-slots': { items: [], next_cursor: null, not_considered: [] },
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const section = await within(dialog).findByRole('region', { name: 'Verfügbarkeit' })
    expect(await within(section).findByRole('group', { name: 'Lea Löwe' })).toBeInTheDocument()
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/freebusy').at(-1)!.body).toMatchObject({
        people: ['user-me', 'user-lea'],
        except_event: 'ev',
      }),
    )
    // A single event: no occurrence is named beside it.
    expect(api.find('POST', '/api/calendar/freebusy').at(-1)!.body).not.toHaveProperty(
      'except_occurrence',
    )
    // Who declined does not come and is not asked.
    expect(within(section).queryByRole('group', { name: 'Ben Berg' })).toBeNull()
    await user.click(within(section).getByRole('button', { name: 'Zeit finden' }))
    const find = await screen.findByRole('dialog', { name: 'Zeit finden' })
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/free-slots').at(-1)!.body).toMatchObject({
        except_event: 'ev',
      }),
    )
  })
})
