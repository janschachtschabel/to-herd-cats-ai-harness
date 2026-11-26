import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarKeys } from '../keys'

// Module review M10a, finding M10a-C-1: the opened event keeps the occurrence the
// window gave when it was clicked (`CalendarPage` holds it in state), while the stored
// event and its version are refreshed (live `calendar.changed`, any write). After
// someone else moved the event, the look at it and the edit form show the old times
// beside the new version: no 409 guards the save, and the form's times are sent as a
// difference from times that are no longer true.
const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
// Thursday 19 November 2026, 10:00–11:00 in Berlin.
const meeting = makeEvent({
  id: 'meeting',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  starts_at: '2026-11-19T09:00:00Z',
  ends_at: '2026-11-19T10:00:00Z',
  version: 2,
})
const shown = makeOccurrence({
  event_id: 'meeting',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
})
// A colleague moved it to 14:00–15:00.
const moved = {
  ...meeting,
  starts_at: '2026-11-19T13:00:00Z',
  ends_at: '2026-11-19T14:00:00Z',
  version: 3,
}
const movedShown = { ...shown, start: moved.starts_at, end: moved.ends_at }

beforeEach(() => localStorage.clear())

async function openThenMovedByAnother() {
  let stored = meeting
  let listed = shown
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': () => page([listed]),
    'GET /api/events/meeting': () => stored,
    'GET /api/events/meeting/attendees': page([]),
    'PATCH /api/events/meeting': () => stored,
  })
  const view = await renderApp('/calendar?view=day&date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: /Planung/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Planung' })
  await within(dialog).findByRole('button', { name: 'Bearbeiten' })
  // What a `calendar.changed` does: the windows and the events are asked again.
  stored = moved
  listed = movedShown
  await view.queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  await waitFor(() => expect(api.find('GET', '/api/events/meeting').length).toBeGreaterThan(1))
  await waitFor(() =>
    // The page behind the dialog (hidden from the accessibility tree) shows the move.
    expect(screen.getAllByRole('button', { name: /Planung/, hidden: true })[0]).toHaveTextContent(
      '14:00',
    ),
  )
  return { ...view, api, dialog }
}

describe('M10a-C-1: an event moved by someone else while it is open', () => {
  test('the look at it names the new times', async () => {
    const { dialog } = await openThenMovedByAnother()
    await waitFor(() => expect(dialog).toHaveTextContent('14:00'))
    expect(dialog).not.toHaveTextContent('10:00')
  })

  test('the edit form starts from the new times', async () => {
    const { user, dialog } = await openThenMovedByAnother()
    await user.click(within(dialog).getByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    expect((within(form).getByLabelText('Beginnt um') as HTMLInputElement).value).toBe('14:00')
  })

  test('a new start is saved as the time the form shows', async () => {
    const { user, api, dialog } = await openThenMovedByAnother()
    await user.click(within(dialog).getByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    fireEvent.change(within(form).getByLabelText('Beginnt um'), { target: { value: '16:00' } })
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PATCH', '/api/events/meeting')).toHaveLength(1))
    // 16:00 in Berlin is 15:00 UTC: what the person typed and read.
    expect(api.find('PATCH', '/api/events/meeting')[0]!.body).toMatchObject({
      version: 3,
      starts_at: '2026-11-19T15:00:00.000Z',
    })
  })
})
