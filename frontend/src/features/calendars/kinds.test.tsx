import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'admin' })
const holidays = makeCalendar({
  id: 'cal-sub',
  space_id: 'space-team',
  name: 'Feiertage',
  kind: 'subscription',
})
const linked = makeCalendar({
  id: 'cal-ext',
  space_id: 'space-team',
  name: 'Verbunden',
  kind: 'external',
})
const event = makeEvent({
  id: 'ev',
  calendar_id: 'cal-sub',
  space_id: 'space-team',
  title: 'Neujahr',
  organizer: { type: 'system', id: '00000000-0000-0000-0000-000000000000' },
})
const occurrence = makeOccurrence({
  event_id: 'ev',
  calendar_id: 'cal-sub',
  space_id: 'space-team',
  title: 'Neujahr',
})

beforeEach(() => localStorage.clear())

function kindsApi(calendars = [holidays, linked]) {
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page(calendars),
    'GET /api/calendar/events': page([occurrence]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/events/ev': event,
    'GET /api/events/ev/attendees': page([]),
    'GET /api/events/ev/reminders': { minutes: [] },
  })
}

describe('subscription and external calendars are read-only', () => {
  test('they offer no new event, even to a space admin, and say what they are', async () => {
    kindsApi()
    await renderApp('/calendar?date=2026-11-19')
    expect(await screen.findByRole('checkbox', { name: 'Feiertage Abo' })).toBeInTheDocument()
    expect(screen.getByRole('checkbox', { name: 'Verbunden nur lesen' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Neuer Termin' })).toBeNull()
  })

  test('their events cannot be edited or deleted', async () => {
    kindsApi()
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Neujahr/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Neujahr' })
    await within(dialog).findByRole('region', { name: 'Erinnerungen' })
    expect(within(dialog).queryByRole('button', { name: 'Bearbeiten' })).toBeNull()
    expect(within(dialog).queryByRole('button', { name: 'Löschen' })).toBeNull()
  })

  test('a new event never goes into one', async () => {
    const local = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
    kindsApi([holidays, local])
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
    const dialog = await screen.findByRole('dialog', { name: 'Neuer Termin' })
    const choice = within(dialog).getByRole('combobox', { name: 'Kalender' })
    const options = within(choice)
      .getAllByRole('option')
      .map((option) => option.textContent)
    expect(options).toEqual(['Apfel'])
  })
})
