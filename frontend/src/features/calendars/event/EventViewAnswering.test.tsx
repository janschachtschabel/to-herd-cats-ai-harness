import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeAttendee, makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const open = makeSpace({ id: 'space-open', name: 'Handbuch', kind: 'open', my_role: 'viewer' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const manual = makeCalendar({ id: 'cal-open', space_id: 'space-open', name: 'Termine' })

// A weekly series in Apfel; its occurrence of Thursday 19 November is opened.
const series = makeEvent({
  id: 'series',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Jour fixe',
  rrule: 'FREQ=WEEKLY;BYDAY=TH',
  starts_at: '2026-11-05T09:00:00Z',
  ends_at: '2026-11-05T10:00:00Z',
  version: 4,
})
const third = makeOccurrence({
  event_id: 'series',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Jour fixe',
  recurring: true,
  recurrence_id: '2026-11-19T10:00:00',
})

beforeEach(() => localStorage.clear())

function eventApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team, open]),
    'GET /api/calendars': page([apfel, manual]),
    'GET /api/calendar/events': page([third]),
    'GET /api/events/series': series,
    'GET /api/events/series/attendees': page([]),
    ...extra,
  })
}

async function openEvent(name = /Jour fixe/) {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name }))
  const dialog = await screen.findByRole('dialog', { name: 'Jour fixe' })
  return { ...view, dialog }
}

describe('event view: answering', () => {
  const invited = makeAttendee({ principal_id: 'user-me', name: 'Mia Muster' })

  test('an invited person answers at the version read', async () => {
    const api = eventApi({
      'GET /api/events/series/attendees': page([invited]),
      'POST /api/events/series/response': { ...invited, response: 'accepted' },
    })
    const { user, dialog } = await openEvent()
    const answers = await within(dialog).findByRole('group', { name: 'Deine Antwort' })
    await user.click(within(answers).getByRole('button', { name: 'Zusagen' }))
    expect(await within(dialog).findByText('Deine Antwort ist gespeichert.')).toBeInTheDocument()
    expect(api.find('POST', '/api/events/series/response')[0]!.body).toEqual({
      response: 'accepted',
      version: 4,
    })
  })

  test('a 409 on answering reloads the event and says so', async () => {
    const api = eventApi({
      'GET /api/events/series/attendees': page([invited]),
      'POST /api/events/series/response': apiError(409, 'event.version_conflict'),
    })
    const { user, dialog } = await openEvent()
    const answers = await within(dialog).findByRole('group', { name: 'Deine Antwort' })
    expect(api.find('GET', '/api/events/series')).toHaveLength(1)
    await user.click(within(answers).getByRole('button', { name: 'Absagen' }))
    expect(
      await within(dialog).findByText(
        /Der Termin wurde inzwischen geändert\. Die aktuelle Fassung/,
      ),
    ).toBeInTheDocument()
    await waitFor(() => expect(api.find('GET', '/api/events/series')).toHaveLength(2))
  })
})
