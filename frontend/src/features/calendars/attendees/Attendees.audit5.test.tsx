import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeAttendee, makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarEventKeys } from '../live'

const me = makeMe(['directory.read'], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const own = { calendar_id: 'cal-team', space_id: 'space-team' }
const event = makeEvent({ id: 'ev-1', ...own, version: 3 })
const lea = makeAttendee({ principal_id: 'user-lea', name: 'Lea Löwe' })
const nina = makeAttendee({ principal_id: 'user-nina', name: 'Nina Neu' })

beforeEach(() => localStorage.clear())

// The list is replaced as a whole. While it is being edited a colleague invites Nina;
// `calendar.changed` refreshes the event below the open editor, whose list stays the old
// one. Saved with the refreshed version, the server cannot see the conflict.
test('AU5-4: a list opened before a colleague invited someone is saved at the version it was opened at', async () => {
  let stored = event
  let invited = [lea]
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([makeCalendar({ id: 'cal-team', space_id: 'space-team' })]),
    'GET /api/calendar/events': page([makeOccurrence({ event_id: 'ev-1', ...own })]),
    'GET /api/events/ev-1': () => stored,
    'GET /api/events/ev-1/attendees': () => page(invited),
    'PUT /api/events/ev-1/attendees': () => stored,
  })
  const { user, queryClient } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
  await user.click(await within(dialog).findByRole('button', { name: 'Eingeladene bearbeiten' }))

  stored = { ...event, version: 4 }
  invited = [lea, nina]
  for (const queryKey of calendarEventKeys('space-team'))
    await queryClient.invalidateQueries({ queryKey })
  await waitFor(() => expect(api.find('GET', '/api/events/ev-1').length).toBeGreaterThan(1))

  await user.click(within(dialog).getByRole('button', { name: 'Eingeladene speichern' }))
  await waitFor(() => expect(api.find('PUT', '/api/events/ev-1/attendees')).toHaveLength(1))
  const body = api.find('PUT', '/api/events/ev-1/attendees')[0]!.body as {
    version: number
    attendees: { id?: string }[]
  }
  // Nina is not in what is sent, so only the old version (a 409) keeps her invited.
  expect(body.attendees.map((a) => a.id)).toEqual(['user-lea'])
  expect(body.version).toBe(3)
})

test('AU5-4: after the conflict the current list is loaded and saved at the current version', async () => {
  let stored = event
  let invited = [lea]
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([makeCalendar({ id: 'cal-team', space_id: 'space-team' })]),
    'GET /api/calendar/events': page([makeOccurrence({ event_id: 'ev-1', ...own })]),
    'GET /api/events/ev-1': () => stored,
    'GET /api/events/ev-1/attendees': () => page(invited),
    'PUT /api/events/ev-1/attendees': (call) =>
      (call.body as { version: number }).version === stored.version
        ? stored
        : apiError(409, 'event.version_conflict'),
  })
  const { user } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
  await user.click(await within(dialog).findByRole('button', { name: 'Eingeladene bearbeiten' }))
  stored = { ...event, version: 4 }
  invited = [lea, nina]
  const save = () => within(dialog).getByRole('button', { name: 'Eingeladene speichern' })
  await user.click(save())
  const reload = await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' })
  await waitFor(() => expect(api.find('GET', '/api/events/ev-1').length).toBeGreaterThan(1))
  await user.click(reload)
  expect(await within(dialog).findByText('Nina Neu')).toBeInTheDocument()
  await user.click(save())
  await waitFor(() => expect(api.find('PUT', '/api/events/ev-1/attendees')).toHaveLength(2))
  const body = api.find('PUT', '/api/events/ev-1/attendees')[1]!.body as {
    version: number
    attendees: { id?: string }[]
  }
  expect(body.version).toBe(4)
  expect(body.attendees.map((a) => a.id)).toEqual(['user-lea', 'user-nina'])
})
