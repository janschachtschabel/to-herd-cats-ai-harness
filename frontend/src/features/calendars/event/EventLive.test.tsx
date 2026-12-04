import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarKeys } from '../keys'

// Module review M10a, finding M10a-C-1: the opened occurrence's times follow the
// event as it is refreshed (live `calendar.changed`, any write): a single event's or
// an override's from the stored row, a series occurrence's from the window by its
// recurrence id. One that is gone says so; the edit form never saves from times the
// person did not see.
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

// A weekly series; its Thursday occurrence 19 November, 10:00–11:00 in Berlin.
const weekly = { ...meeting, id: 'weekly', rrule: 'FREQ=WEEKLY', version: 3 }
const thursday = makeOccurrence({
  event_id: 'weekly',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  recurring: true,
  recurrence_id: '2026-11-19T10:00:00',
})

async function openSeries() {
  let listed = [thursday]
  let found: object = weekly
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': () => page(listed),
    'GET /api/events/weekly': () => found,
    'GET /api/events/weekly/attendees': page([]),
  })
  const view = await renderApp('/calendar?view=day&date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: /Planung/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Planung' })
  await within(dialog).findByRole('button', { name: 'Bearbeiten' })
  const refresh = async (next: typeof listed, row: object = weekly) => {
    listed = next
    found = row
    await view.queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  }
  return { ...view, api, dialog, refresh }
}

describe('M10a-C-1: a series occurrence while it is open', () => {
  test('the form says when the opened times changed and loads the new ones', async () => {
    const { user, dialog, refresh } = await openSeries()
    await user.click(within(dialog).getByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    expect((within(form).getByLabelText('Beginnt um') as HTMLInputElement).value).toBe('10:00')
    // The window now gives this occurrence (same recurrence id) at 14:00.
    await refresh([{ ...thursday, start: '2026-11-19T13:00:00Z', end: '2026-11-19T14:00:00Z' }])
    expect(await screen.findByText(/während du ihn bearbeitest/)).toBeInTheDocument()
    expect((within(form).getByLabelText('Beginnt um') as HTMLInputElement).value).toBe('10:00')
    await user.click(within(form).getByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() =>
      expect((screen.getByLabelText('Beginnt um') as HTMLInputElement).value).toBe('14:00'),
    )
    expect(screen.queryByText(/während du ihn bearbeitest/)).not.toBeInTheDocument()
  })

  test('an occurrence that is gone says so and offers to close', async () => {
    const { user, dialog, refresh } = await openSeries()
    await refresh([])
    const gone = await within(dialog).findByRole('alert')
    expect(gone).toHaveTextContent('Diesen Termin gibt es so nicht mehr.')
    expect(within(dialog).queryByRole('button', { name: 'Bearbeiten' })).not.toBeInTheDocument()
    await user.click(within(gone).getByRole('button', { name: 'Schließen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  test('an event deleted meanwhile says so too', async () => {
    const { dialog, refresh } = await openSeries()
    await refresh([], apiError(404, 'event.not_found'))
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'Diesen Termin gibt es so nicht mehr.',
    )
  })
})
