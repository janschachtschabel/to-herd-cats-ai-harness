/** An event whose zone this browser does not know (review M10 task 12a, R12a-7): it
 *  opens in the form with its times in the viewer's zone, says so, and a save that
 *  changes only the title sends no zone and no times. */
import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { type Call, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const ZONE = 'Europe/Berlin'
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })

beforeEach(() => localStorage.clear())

test('an event in a zone the browser does not know opens, says so and keeps its zone', async () => {
  const me = makeMe([], { id: 'user-me', time_zone: ZONE })
  const event = makeEvent({
    id: 'ev',
    calendar_id: 'cal-team',
    space_id: 'space-team',
    time_zone: 'Atlantis/Unlisted',
    organizer: { type: 'user', id: 'user-me' },
  })
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([
      makeOccurrence({ event_id: 'ev', calendar_id: 'cal-team', space_id: 'space-team' }),
    ]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/events/ev': event,
    'GET /api/events/ev/reminders': { minutes: [] },
    'GET /api/events/ev/attendees': page([]),
    'PATCH /api/events/ev': (call: Call) => ({
      event: { ...event, ...(call.body as object), version: event.version + 1 },
      overrides: [],
    }),
  })
  const { user } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
  await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
  expect(await within(dialog).findByText(/Atlantis\/Unlisted/)).toBeInTheDocument()
  const title = within(dialog).getByLabelText('Titel')
  await user.clear(title)
  await user.type(title, 'Neu')
  await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
  await waitFor(() => expect(api.find('PATCH', '/api/events/ev')).toHaveLength(1))
  const body = api.find('PATCH', '/api/events/ev')[0]!.body as Record<string, unknown>
  expect(body).toEqual({ version: event.version, title: 'Neu' })
})
