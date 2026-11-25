import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarKeys } from '../keys'

// The edit form keeps the event as it was opened (review M10 task 11, R11-3).
const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const meeting = makeEvent({
  id: 'meeting',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  location: 'Raum 1',
  starts_at: '2026-11-19T09:00:00Z',
  ends_at: '2026-11-19T10:00:00Z',
  version: 2,
})
const occurrence = makeOccurrence({
  event_id: 'meeting',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
})

beforeEach(() => localStorage.clear())

describe('the edit form while the event changes', () => {
  test('says the event changed, keeps what one typed and reloads on request', async () => {
    let stored = meeting
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([occurrence]),
      'GET /api/events/meeting': () => stored,
      'GET /api/events/meeting/attendees': page([]),
    })
    const { user, queryClient } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Planung/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Planung' })
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    const title = within(form).getByLabelText('Titel') as HTMLInputElement
    await user.clear(title)
    await user.type(title, 'Planung neu')
    expect(screen.queryByText(/während du ihn bearbeitest/)).not.toBeInTheDocument()

    stored = { ...meeting, location: 'Raum 9', version: 3 }
    await queryClient.invalidateQueries({ queryKey: calendarKeys.events })
    expect(await screen.findByText(/während du ihn bearbeitest/)).toBeInTheDocument()
    expect((within(form).getByLabelText('Titel') as HTMLInputElement).value).toBe('Planung neu')

    await user.click(within(form).getByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() =>
      expect((screen.getByLabelText('Ort') as HTMLInputElement).value).toBe('Raum 9'),
    )
    expect((screen.getByLabelText('Titel') as HTMLInputElement).value).toBe('Planung')
    expect(screen.queryByText(/während du ihn bearbeitest/)).not.toBeInTheDocument()
  })
})
