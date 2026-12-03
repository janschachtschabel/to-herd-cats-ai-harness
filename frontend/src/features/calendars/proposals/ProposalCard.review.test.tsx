import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { EventProposal } from './queries'

// Review of M10 task 19, R19-5: she accepts a proposal as her own event, so the card
// shows what accepting makes: the text, that it repeats, and how many are invited.

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })

const proposal: EventProposal = {
  id: 'prop-1',
  run_id: 'run-1',
  agent_id: 'agent-1',
  calendar_id: 'cal-team',
  title: 'Planung',
  description: 'Bitte alle Zahlen des Quartals mitbringen.',
  location: 'Raum 2',
  all_day: false,
  starts_at: '2026-11-19T13:00:00Z',
  ends_at: '2026-11-19T14:00:00Z',
  first_day: null,
  last_day: null,
  time_zone: 'Europe/Berlin',
  rrule: 'FREQ=DAILY',
  visibility: 'default',
  busy: true,
  attendees: [
    { type: 'user', id: 'user-bob', name: 'Bob' },
    { type: 'user', id: 'user-carol', name: 'Carol' },
  ],
  state: 'open',
  event_id: null,
  created_at: '2026-11-18T09:30:00Z',
  expires_at: '2026-12-03T13:00:00Z',
  version: 3,
}

beforeEach(() => localStorage.clear())

describe('R19-5: an agent’s proposal names all that accepting makes', () => {
  test('its text, its invitees and that it repeats are on the card', async () => {
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([makeOccurrence({ calendar_id: 'cal-team' })]),
      'GET /api/calendar/overlays': page([]),
      'GET /api/calendar/proposals': () => page([proposal]),
    })
    await renderApp('/calendar?view=day&date=2026-11-19')
    const card = await screen.findByRole('article', { name: 'Vorschlag: Planung' })
    expect(within(card).getByText(/Zahlen des Quartals/)).toBeInTheDocument()
    expect(within(card).getByText(/2 (Eingeladene|Personen)/)).toBeInTheDocument()
    expect(within(card).getByText(/wiederholt|Serie|täglich/i)).toBeInTheDocument()
  })
})
