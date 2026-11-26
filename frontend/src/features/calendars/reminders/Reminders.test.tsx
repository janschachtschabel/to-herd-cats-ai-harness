import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { apiError, type Call, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { reminderText } from './wording'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'viewer' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const event = makeEvent({ id: 'ev', calendar_id: 'cal-team', space_id: 'space-team', version: 4 })
const opened = makeOccurrence({ event_id: 'ev', calendar_id: 'cal-team', space_id: 'space-team' })

beforeEach(() => localStorage.clear())

function reminderApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([opened]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/events/ev': event,
    'GET /api/events/ev/attendees': page([]),
    'GET /api/events/ev/reminders': { minutes: [10] },
    ...extra,
  })
}

async function openEvent() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
  const section = await within(dialog).findByRole('region', { name: 'Erinnerungen' })
  return { ...view, dialog, section }
}

describe('reminders in the event view', () => {
  test('one changes and adds reminders and saves them at the event’s version', async () => {
    const api = reminderApi({ 'PUT /api/events/ev/reminders': { minutes: [10, 60] } })
    const { user, section } = await openEvent()
    const first = await within(section).findByRole('combobox', { name: 'Erinnerung 1' })
    expect(first).toHaveValue('10')
    await user.click(within(section).getByRole('button', { name: 'Erinnerung hinzufügen' }))
    await user.selectOptions(
      within(section).getByRole('combobox', { name: 'Erinnerung 2' }),
      '1 Stunde vorher',
    )
    await user.click(within(section).getByRole('button', { name: 'Erinnerungen speichern' }))
    expect(await within(section).findByText('Erinnerungen gespeichert.')).toBeInTheDocument()
    expect(api.find('PUT', '/api/events/ev/reminders')[0]!.body).toEqual({
      minutes: [10, 60],
      version: 4,
    })
  })

  test('at most three, each once; removing the last leaves none', async () => {
    const api = reminderApi({ 'PUT /api/events/ev/reminders': { minutes: [] } })
    const { user, section } = await openEvent()
    await within(section).findByRole('combobox', { name: 'Erinnerung 1' })
    const add = within(section).getByRole('button', { name: 'Erinnerung hinzufügen' })
    await user.click(add)
    await user.click(add)
    expect(add).toBeDisabled()
    const values = within(section)
      .getAllByRole('combobox')
      .map((select) => (select as HTMLSelectElement).value)
    expect(new Set(values).size).toBe(3)
    // Another row's choice is not offered again.
    const second = within(section).getByRole('combobox', { name: 'Erinnerung 2' })
    expect(within(second).queryByRole('option', { name: '10 Minuten vorher' })).toBeNull()
    for (const n of [3, 2, 1])
      await user.click(within(section).getByRole('button', { name: `Erinnerung ${n} entfernen` }))
    expect(within(section).getByText('Keine Erinnerung.')).toBeInTheDocument()
    await user.click(within(section).getByRole('button', { name: 'Erinnerungen speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/events/ev/reminders')[0]!.body).toEqual({
        minutes: [],
        version: 4,
      }),
    )
  })

  test('a 409 reloads the event, says so, and the next save goes at the new version', async () => {
    let version = 4
    const api = reminderApi({
      'GET /api/events/ev': () => ({ ...event, version }),
      'PUT /api/events/ev/reminders': (call: Call) =>
        (call.body as { version: number }).version === version
          ? { minutes: [0] }
          : apiError(409, 'event.version_conflict'),
    })
    const { user, section } = await openEvent()
    await user.selectOptions(
      await within(section).findByRole('combobox', { name: 'Erinnerung 1' }),
      'Zu Beginn',
    )
    expect(api.find('GET', '/api/events/ev')).toHaveLength(1)
    version = 5 // someone changed the event meanwhile
    await user.click(within(section).getByRole('button', { name: 'Erinnerungen speichern' }))
    expect(
      await within(section).findByText(/Der Termin wurde inzwischen geändert/),
    ).toBeInTheDocument()
    await waitFor(() => expect(api.find('GET', '/api/events/ev')).toHaveLength(2))
    // The choice stayed; saving again goes out at the version read anew.
    expect(within(section).getByRole('combobox', { name: 'Erinnerung 1' })).toHaveValue('0')
    await user.click(within(section).getByRole('button', { name: 'Erinnerungen speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/events/ev/reminders').map((c) => c.body)).toEqual([
        { minutes: [0], version: 4 },
        { minutes: [0], version: 5 },
      ]),
    )
  })

  test('an event outside one’s lists has no reminders section', async () => {
    reminderApi({ 'GET /api/events/ev/reminders': apiError(404, 'event.not_found') })
    const view = await renderApp('/calendar?date=2026-11-19')
    await view.user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    await within(dialog).findByText('Apfel')
    await waitFor(() =>
      expect(within(dialog).queryByRole('region', { name: 'Erinnerungen' })).toBeNull(),
    )
  })
})

describe('reminder wording', () => {
  const t = i18n.getFixedT('de')
  test.each([
    [0, 'Zu Beginn'],
    [5, '5 Minuten vorher'],
    [1, '1 Minute vorher'],
    [60, '1 Stunde vorher'],
    [90, '90 Minuten vorher'],
    [120, '2 Stunden vorher'],
    [1440, '1 Tag vorher'],
    [2880, '2 Tage vorher'],
    [10080, '1 Woche vorher'],
    [40320, '4 Wochen vorher'],
  ])('%i minutes', (minutes, text) => expect(reminderText(t, minutes)).toBe(text))
})
