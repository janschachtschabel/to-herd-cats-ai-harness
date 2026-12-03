import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['calendar.sync'], { id: 'user-me', time_zone: 'Europe/Berlin' })
const mine = makeSpace({
  id: 'space-me',
  kind: 'personal',
  owner_user_id: 'user-me',
  my_role: 'admin',
})
const work = makeCalendar({
  id: 'cal-work',
  space_id: 'space-me',
  name: 'Arbeit',
  kind: 'external',
})
const event = makeEvent({
  id: 'ev',
  calendar_id: 'cal-work',
  space_id: 'space-me',
  title: 'Jour fixe',
})
const occurrence = makeOccurrence({
  event_id: 'ev',
  calendar_id: 'cal-work',
  space_id: 'space-me',
  title: 'Jour fixe',
})

beforeEach(() => localStorage.clear())

function heldApi(code: string) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([work]),
    'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1' })]),
    'GET /api/calendar/accounts/:id/links': page([
      makeLink({ id: 'link-work', calendar_id: 'cal-work', mode: 'two_way' }),
    ]),
    'GET /api/calendar/events': page([occurrence]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/events/ev': event,
    'GET /api/events/ev/attendees': page([]),
    'GET /api/events/ev/reminders': { minutes: [] },
    'PATCH /api/events/:id': apiError(409, code),
  })
}

/** An event of a two-way linked calendar is edited here; one organised by someone else
 *  at the provider, or read only in part, takes only „busy“: the refusal is worded. */
describe('an event that takes only busy here', () => {
  test.each([
    ['event.organised_elsewhere', /organisiert jemand anderes/],
    ['calendar_sync.lossy_read', /größer, als hier gelesen wird/],
  ])('%s is said when a change is refused', async (code, said) => {
    const api = heldApi(code)
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Jour fixe/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Jour fixe' })
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    const title = within(form).getByLabelText('Titel')
    await user.clear(title)
    await user.type(title, 'Jour fixe neu')
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PATCH', '/api/events/ev')).toHaveLength(1))
    expect(await within(form).findByText(said)).toBeInTheDocument()
  })
})
