import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['calendar.sync', 'directory.read'], {
  id: 'user-me',
  time_zone: 'Europe/Berlin',
})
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
const occurrence = makeOccurrence({
  event_id: 'ev',
  calendar_id: 'cal-work',
  space_id: 'space-me',
  title: 'Jour fixe',
})

beforeEach(() => localStorage.clear())

function heldApi(held: string | null) {
  // `held` is the API's (module review M10b, C-1): set beside the generated type.
  const event = {
    ...makeEvent({
      id: 'ev',
      calendar_id: 'cal-work',
      space_id: 'space-me',
      title: 'Jour fixe',
      organizer: { type: 'user', id: 'user-me' },
      version: 4,
    }),
    held,
  }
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
    'PATCH /api/events/:id': { ...event, busy: false, version: 5 },
  })
}

async function openHeld() {
  const { user } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: /Jour fixe/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Jour fixe' })
  return { user, dialog }
}

/** Module review M10b, C-1: an event that takes only „busy“ here (`EventOut.held`)
 *  says why and offers only what she may change: busy, her answer, her reminders. */
describe('a held event offers only what she may change (M10b-C-1)', () => {
  test.each([
    ['event.organised_elsewhere', /organisiert jemand anderes/],
    ['calendar_sync.lossy_read', /größer, als hier gelesen wird/],
  ])('%s', async (held, said) => {
    const api = heldApi(held)
    const { user, dialog } = await openHeld()
    expect(await within(dialog).findByText(said)).toBeInTheDocument()
    await within(dialog).findByRole('region', { name: 'Erinnerungen' })
    expect(within(dialog).queryByRole('button', { name: 'Bearbeiten' })).toBeNull()
    expect(within(dialog).queryByRole('button', { name: 'Löschen' })).toBeNull()
    expect(within(dialog).queryByRole('button', { name: 'Eingeladene bearbeiten' })).toBeNull()
    const busy = within(dialog).getByRole('checkbox', { name: 'Als belegt zeigen' })
    expect(busy).toBeChecked()
    await user.click(busy)
    await waitFor(() => expect(api.find('PATCH', '/api/events/ev')).toHaveLength(1))
    const [call] = api.find('PATCH', '/api/events/ev')
    expect(call!.query.get('scope')).toBe('all')
    expect(call!.body).toEqual({ version: 4, busy: false })
  })

  test('an organised-elsewhere event is not called hers to organise', async () => {
    heldApi('event.organised_elsewhere')
    const { dialog } = await openHeld()
    await within(dialog).findByText(/organisiert jemand anderes/)
    expect(within(dialog).queryByText('Du organisierst diesen Termin.')).toBeNull()
  })

  test('an event not held is edited as before', async () => {
    heldApi(null)
    const { dialog } = await openHeld()
    expect(await within(dialog).findByRole('button', { name: 'Bearbeiten' })).toBeInTheDocument()
    expect(
      within(dialog).getByRole('button', { name: 'Eingeladene bearbeiten' }),
    ).toBeInTheDocument()
    expect(within(dialog).queryByRole('checkbox', { name: 'Als belegt zeigen' })).toBeNull()
  })
})
