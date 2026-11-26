import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
const open = makeSpace({ id: 'space-open', name: 'Handbuch', kind: 'open', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const manual = makeCalendar({ id: 'cal-open', space_id: 'space-open', name: 'Termine' })
const holidays = makeCalendar({
  id: 'cal-sub',
  space_id: 'space-team',
  name: 'Feiertage',
  kind: 'subscription',
})

const ICS = 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n'

beforeEach(() => localStorage.clear())

function transferApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team, open]),
    'GET /api/calendars': page([apfel, holidays, manual]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    ...extra,
  })
}

async function menuOf(name: string) {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: `Aktionen für ${name}` }))
  const menu = await screen.findByRole('menu')
  return { ...view, menu }
}

async function openImport() {
  const view = await menuOf('Apfel')
  await view.user.click(within(view.menu).getByRole('menuitem', { name: 'Termine importieren …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Termine in „Apfel“ importieren' })
  // jsdom's File is not a body the test's fetch accepts: a Blob with a name stands in.
  const file = Object.assign(await new Response(ICS).blob(), { name: 'termine.ics' })
  const input = within(dialog).getByLabelText('iCalendar-Datei (.ics)')
  Object.defineProperty(input, 'files', { value: [file], configurable: true })
  fireEvent.change(input)
  await view.user.click(within(dialog).getByRole('button', { name: 'Importieren' }))
  return { ...view, dialog }
}

describe('importing and exporting a calendar', () => {
  test('the file goes as the raw body and the result names what was skipped, by code', async () => {
    const api = transferApi({
      'POST /api/calendars/cal-team/import': {
        created: 3,
        updated: 1,
        unchanged: 2,
        skipped: { 'ical.rrule_unsupported': 2, 'ical.some_new_code': 1 },
      },
    })
    const { dialog } = await openImport()
    const result = await within(dialog).findByRole('status')
    expect(result).toHaveTextContent('3 Termine angelegt')
    expect(result).toHaveTextContent('1 Termin aktualisiert')
    expect(result).toHaveTextContent('2 Termine unverändert')
    const skipped = within(result).getByRole('list', { name: 'Nicht übernommen' })
    const items = within(skipped)
      .getAllByRole('listitem')
      .map((item) => item.textContent)
    expect(items).toEqual([
      'Termine mit einer Wiederholung, die der Kalender nicht kennt (etwa stündlich), wurden übergangen. (2)',
      'Übergangen mit dem Code ical.some_new_code. (1)',
    ])
    const [call] = api.find('POST', '/api/calendars/cal-team/import')
    expect(call!.headers.get('Content-Type')).toBe('text/calendar')
    expect(call!.body).toBe(ICS)
  })

  test('a result without skips says everything came over', async () => {
    transferApi({
      'POST /api/calendars/cal-team/import': { created: 1, updated: 0, unchanged: 0, skipped: {} },
    })
    const { dialog } = await openImport()
    expect(await within(dialog).findByText('Alles wurde übernommen.')).toBeInTheDocument()
  })

  test.each([
    [apiError(429, 'calendar.import_busy'), /Gerade laufen andere Kalender-Importe/],
    [apiError(422, 'calendar.import_too_costly'), /kostet zu viel Arbeit/],
    [apiError(413, 'request.too_large'), /zu groß für einen Kalender-Import/],
  ])('a refusal is worded and the file can be sent again (%#)', async (reply, text) => {
    const api = transferApi({ 'POST /api/calendars/cal-team/import': reply })
    const { dialog, user } = await openImport()
    expect(await within(dialog).findByText(text)).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Importieren' }))
    await waitFor(() => expect(api.find('POST', '/api/calendars/cal-team/import')).toHaveLength(2))
  })

  test('the calendar exports as a link to its .ics file', async () => {
    transferApi()
    const { menu } = await menuOf('Apfel')
    const link = within(menu).getByRole('menuitem', { name: 'Als .ics-Datei exportieren' })
    expect(link).toHaveAttribute('href', '/api/calendars/cal-team/export.ics')
    expect(link).toHaveAttribute('download')
  })

  test('importing needs moderate, and never into a subscription', async () => {
    transferApi()
    const editor = await menuOf('Termine')
    expect(within(editor.menu).getByRole('menuitem', { name: /exportieren/ })).toBeInTheDocument()
    expect(within(editor.menu).queryByRole('menuitem', { name: /importieren/ })).toBeNull()
    await editor.user.keyboard('{Escape}')
    await editor.user.click(screen.getByRole('button', { name: 'Aktionen für Feiertage' }))
    const menu = await screen.findByRole('menu')
    expect(within(menu).queryByRole('menuitem', { name: /importieren/ })).toBeNull()
  })
})

describe('exporting one event', () => {
  test('the opened event offers its .ics file', async () => {
    const event = makeEvent({ id: 'ev', calendar_id: 'cal-team', space_id: 'space-team' })
    transferApi({
      'GET /api/calendar/events': page([
        makeOccurrence({ event_id: 'ev', calendar_id: 'cal-team', space_id: 'space-team' }),
      ]),
      'GET /api/events/ev': event,
      'GET /api/events/ev/attendees': page([]),
      'GET /api/events/ev/reminders': { minutes: [] },
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    const link = await within(dialog).findByRole('link', { name: 'Als .ics-Datei herunterladen' })
    expect(link).toHaveAttribute('href', '/api/events/ev.ics')
  })
})
