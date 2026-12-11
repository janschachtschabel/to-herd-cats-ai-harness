import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarKeys } from '../keys'

// Review of M10 task 11: the edit form while the event changes under it.
const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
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
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([third]),
    'GET /api/events/series': series,
    'GET /api/events/series/attendees': page([]),
    ...extra,
  })
}

async function openForm() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: /Jour fixe/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Jour fixe' })
  await view.user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
  const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
  return { ...view, form }
}

describe('review task 11: the edit form and a changing event', () => {
  test('R11-3: a refresh of the event never drops what one typed without saying so', async () => {
    let version = 4
    const api = eventApi({ 'GET /api/events/series': () => ({ ...series, version }) })
    const { user, form, queryClient } = await openForm()
    await user.type(within(form).getByLabelText('Ort'), 'Raum 2')
    // Someone else changes the event: `calendar.changed` refreshes it (as does the
    // window's focus).
    version = 5
    await queryClient.invalidateQueries({ queryKey: calendarKeys.events })
    await waitFor(() => expect(api.find('GET', '/api/events/series')).toHaveLength(2))
    const now = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    const kept = (within(now).getByLabelText('Ort') as HTMLInputElement).value === 'Raum 2'
    const told = screen.queryByText(/Der Termin wurde inzwischen geändert/) !== null
    expect(kept || told).toBe(true)
  })

  test('R11-4: a 409 of the dry run reloads the event like a 409 on saving', async () => {
    let version = 4
    const api = eventApi({
      'GET /api/events/series': () => ({ ...series, version }),
      'PATCH /api/events/series': () => {
        version = 5
        return apiError(409, 'event.version_conflict')
      },
    })
    const { user, form } = await openForm()
    await user.click(within(form).getByRole('checkbox', { name: 'Dienstag' }))
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    // The scope dialog opens on „Dieser und alle folgenden“ (a new rule blocks „nur
    // dieser“) and counts at once; its 409 closes the dialog, maybe before a test
    // could see it, so nothing here waits for the dialog.
    await waitFor(() => expect(api.find('PATCH', '/api/events/series')).toHaveLength(1))
    const [dryRun] = api.find('PATCH', '/api/events/series')
    expect(dryRun!.query.get('dry_run')).toBe('true')
    expect(dryRun!.query.get('scope')).toBe('following')
    // The form holds a version that can never be saved: it must be read again.
    await waitFor(() => expect(api.find('GET', '/api/events/series')).toHaveLength(2))
    expect(await screen.findByText(/Der Termin wurde inzwischen geändert/)).toBeInTheDocument()
    expect(screen.queryByRole('dialog', { name: 'Serientermin ändern' })).toBeNull()
  })

  test('R11-5: „dieser und folgende“ with a new rule says what it drops before saving', async () => {
    const api = eventApi({
      'PATCH /api/events/series': { event: series, dropped_overrides: 2, dropped_exdates: 0 },
    })
    const { user, form } = await openForm()
    await user.click(within(form).getByRole('checkbox', { name: 'Dienstag' }))
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin ändern' })
    await user.click(within(scope).getByRole('radio', { name: 'Dieser und alle folgenden' }))
    await waitFor(() => expect(api.find('PATCH', '/api/events/series')).toHaveLength(1))
    const [call] = api.find('PATCH', '/api/events/series')
    expect(call!.query.get('scope')).toBe('following')
    expect(call!.query.get('dry_run')).toBe('true')
  })
})
