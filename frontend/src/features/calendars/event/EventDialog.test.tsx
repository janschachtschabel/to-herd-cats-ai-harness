import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { viewerZone } from '@/features/automations/zoned'
import { apiError, type Call, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me' })
const mine = makeSpace({
  id: 'space-me',
  name: 'Mia Muster',
  kind: 'personal',
  owner_user_id: 'user-me',
  my_role: 'admin',
})
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const open = makeSpace({ id: 'space-open', name: 'Handbuch', kind: 'open', my_role: 'viewer' })
const own = makeCalendar({ id: 'cal-me', space_id: 'space-me', name: null, is_default: true })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const manual = makeCalendar({ id: 'cal-open', space_id: 'space-open', name: 'Termine' })

beforeEach(() => localStorage.clear())

function calendarApi(extra: Record<string, unknown> = {}, calendars = [own, apfel, manual]) {
  return mockApi({
    ...shellRoutes(me, [mine, team, open]),
    'GET /api/calendars': page(calendars),
    'GET /api/calendar/events': page([]),
    'POST /api/calendars/:id/events': (call: Call, params: Record<string, string>) => ({
      status: 201,
      body: makeEvent({ id: 'new', calendar_id: params.id!, ...(call.body as object) }),
    }),
    ...extra,
  })
}

async function openCreate() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
  const dialog = await screen.findByRole('dialog', { name: 'Neuer Termin' })
  return { ...view, dialog }
}

describe('event dialog: creating', () => {
  test('„Neuer Termin“ is offered only where a calendar may be written', async () => {
    calendarApi({}, [manual])
    await renderApp('/calendar?date=2026-11-19')
    expect(await screen.findByText('Termine')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Neuer Termin' })).toBeNull()
  })

  test('a title is required; only writable calendars are offered', async () => {
    const api = calendarApi()
    const { user, dialog } = await openCreate()
    const calendar = within(dialog).getByLabelText('Kalender')
    const offered = within(calendar)
      .getAllByRole('option')
      .map((o) => o.textContent)
    expect(offered).toEqual(['Mein Kalender', 'Apfel'])
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    expect(await within(dialog).findByText('Bitte ausfüllen.')).toBeInTheDocument()
    expect(within(dialog).getByLabelText('Titel')).toHaveAttribute('aria-invalid', 'true')
    expect(api.find('POST', '/api/calendars/cal-me/events')).toHaveLength(0)
  })

  test('an event with a time in a chosen zone, in the chosen calendar', async () => {
    const api = calendarApi()
    const { user, dialog } = await openCreate()
    await user.selectOptions(within(dialog).getByLabelText('Kalender'), 'cal-team')
    await user.type(within(dialog).getByLabelText('Titel'), 'Planung')
    expect(within(dialog).getByLabelText('Beginnt am')).toHaveValue('2026-11-19')
    expect(within(dialog).getByLabelText('Zeitzone')).toHaveValue(viewerZone())
    fireEvent.change(within(dialog).getByLabelText('Beginnt um'), { target: { value: '10:00' } })
    // The end keeps the length it had (one hour).
    expect(within(dialog).getByLabelText('Endet um')).toHaveValue('11:00')
    await user.selectOptions(within(dialog).getByLabelText('Zeitzone'), 'America/New_York')
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/calendars/cal-team/events')).toHaveLength(1))
    expect(api.find('POST', '/api/calendars/cal-team/events')[0]!.body).toEqual({
      title: 'Planung',
      description: '',
      location: '',
      all_day: false,
      starts_at: '2026-11-19T15:00:00.000Z',
      ends_at: '2026-11-19T16:00:00.000Z',
      time_zone: 'America/New_York',
      rrule: null,
      status: 'confirmed',
      visibility: 'default',
      busy: true,
    })
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  test('an all-day event has days, no times and no zone, and is free by default', async () => {
    const api = calendarApi()
    const { user, dialog } = await openCreate()
    await user.type(within(dialog).getByLabelText('Titel'), 'Klausur')
    await user.click(within(dialog).getByLabelText('Ganztägig'))
    expect(within(dialog).queryByLabelText('Beginnt um')).toBeNull()
    expect(within(dialog).queryByLabelText('Zeitzone')).toBeNull()
    expect(within(dialog).getByLabelText('Als belegt zeigen')).not.toBeChecked()
    fireEvent.change(within(dialog).getByLabelText('Endet am'), {
      target: { value: '2026-11-20' },
    })
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/calendars/cal-me/events')).toHaveLength(1))
    expect(api.find('POST', '/api/calendars/cal-me/events')[0]!.body).toMatchObject({
      all_day: true,
      first_day: '2026-11-19',
      last_day: '2026-11-20',
      busy: false,
    })
    expect(api.find('POST', '/api/calendars/cal-me/events')[0]!.body).not.toHaveProperty(
      'time_zone',
    )
  })

  test('the series editor writes a weekly rule that ends after a number of times', async () => {
    const api = calendarApi()
    const { user, dialog } = await openCreate()
    await user.type(within(dialog).getByLabelText('Titel'), 'Jour fixe')
    await user.selectOptions(within(dialog).getByLabelText('Wiederholung'), 'weekly')
    const days = within(dialog).getByRole('group', { name: 'An diesen Tagen' })
    expect(within(days).getByRole('checkbox', { name: 'Donnerstag' })).toBeChecked()
    await user.click(within(days).getByRole('checkbox', { name: 'Montag' }))
    await user.click(within(dialog).getByRole('radio', { name: 'Nach' }))
    const count = within(dialog).getByLabelText('Anzahl der Termine')
    await user.clear(count)
    await user.type(count, '5')
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/calendars/cal-me/events')).toHaveLength(1))
    expect(api.find('POST', '/api/calendars/cal-me/events')[0]!.body).toMatchObject({
      rrule: 'FREQ=WEEKLY;COUNT=5;BYDAY=MO,TH',
    })
  })

  test('attendees are invited once the event is made, at its version', async () => {
    const api = calendarApi({
      'PUT /api/events/new/attendees': { version: 2 },
    })
    const { user, dialog } = await openCreate()
    await user.type(within(dialog).getByLabelText('Titel'), 'Planung')
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'gast@example.org')
    await user.click(within(dialog).getByRole('button', { name: 'Adresse hinzufügen' }))
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    await waitFor(() => expect(api.find('PUT', '/api/events/new/attendees')).toHaveLength(1))
    expect(api.find('PUT', '/api/events/new/attendees')[0]!.body).toEqual({
      version: 1,
      attendees: [{ type: 'email', email: 'gast@example.org', name: '', role: 'required' }],
    })
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  test('when inviting fails after the event was made, it says so and makes no second event', async () => {
    const api = calendarApi({
      'PUT /api/events/new/attendees': apiError(422, 'event.attendee_unknown'),
    })
    const { user, dialog } = await openCreate()
    await user.type(within(dialog).getByLabelText('Titel'), 'Planung')
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'gast@example.org')
    await user.click(within(dialog).getByRole('button', { name: 'Adresse hinzufügen' }))
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    expect(
      await within(dialog).findByText(
        'Der Termin ist angelegt, aber die Eingeladenen konnten nicht gespeichert werden. Öffne den Termin, um sie erneut einzuladen.',
      ),
    ).toBeInTheDocument()
    expect(
      within(dialog).getByText('Unter den Eingeladenen ist jemand, den du nicht einladen kannst.'),
    ).toBeInTheDocument()
    expect(within(dialog).queryByRole('button', { name: 'Termin anlegen' })).toBeNull()
    await user.click(within(dialog).getByRole('button', { name: 'Fertig' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/calendars/cal-me/events')).toHaveLength(1)
  })

  test('a new weekly rule starts on the weekday of the start as it is now', async () => {
    calendarApi()
    const { user, dialog } = await openCreate()
    fireEvent.change(within(dialog).getByLabelText('Beginnt am'), {
      target: { value: '2026-11-25' },
    })
    await user.selectOptions(within(dialog).getByLabelText('Wiederholung'), 'weekly')
    expect(within(dialog).getByRole('checkbox', { name: 'Mittwoch' })).toBeChecked()
    expect(within(dialog).getByRole('checkbox', { name: 'Donnerstag' })).not.toBeChecked()
  })

  test('another kind of repetition keeps the last day one chose', async () => {
    calendarApi()
    const { user, dialog } = await openCreate()
    await user.selectOptions(within(dialog).getByLabelText('Wiederholung'), 'daily')
    await user.click(within(dialog).getByRole('radio', { name: 'Am' }))
    fireEvent.change(within(dialog).getByLabelText('Letzter Tag der Serie'), {
      target: { value: '2026-12-24' },
    })
    await user.selectOptions(within(dialog).getByLabelText('Wiederholung'), 'weekly')
    expect(within(dialog).getByRole('radio', { name: 'Am' })).toBeChecked()
    expect(within(dialog).getByLabelText('Letzter Tag der Serie')).toHaveValue('2026-12-24')
  })

  test('an address typed but not added is not dropped silently', async () => {
    const api = calendarApi()
    const { user, dialog } = await openCreate()
    await user.type(within(dialog).getByLabelText('Titel'), 'Planung')
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'gast@example.org')
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    expect(
      await within(dialog).findByText(/Die eingegebene Adresse ist noch nicht hinzugefügt\./),
    ).toBeInTheDocument()
    expect(api.calls.filter((c) => c.method === 'POST')).toHaveLength(0)
  })

  test('an end before the start is refused before anything is sent', async () => {
    const api = calendarApi()
    const { user, dialog } = await openCreate()
    await user.type(within(dialog).getByLabelText('Titel'), 'Planung')
    fireEvent.change(within(dialog).getByLabelText('Endet um'), { target: { value: '08:00' } })
    await user.click(within(dialog).getByRole('button', { name: 'Termin anlegen' }))
    expect(
      await within(dialog).findByText('Das Ende muss nach dem Beginn liegen.'),
    ).toBeInTheDocument()
    expect(api.calls.filter((c) => c.method === 'POST')).toHaveLength(0)
  })
})

test('editing a single event, a new weekly rule follows its start like a new one', async () => {
  const one = { event_id: 'ev-1', calendar_id: 'cal-team', space_id: 'space-team' }
  calendarApi({
    'GET /api/calendar/events': page([makeOccurrence(one)]),
    'GET /api/events/ev-1': makeEvent({ id: 'ev-1', calendar_id: 'cal-team' }),
    'GET /api/events/ev-1/attendees': page([]),
  })
  const { user } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
  await user.click(await screen.findByRole('button', { name: 'Bearbeiten' }))
  const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
  await user.selectOptions(within(form).getByLabelText('Wiederholung'), 'weekly')
  fireEvent.change(within(form).getByLabelText('Beginnt am'), { target: { value: '2026-11-20' } })
  expect(within(form).getByRole('checkbox', { name: 'Freitag' })).toBeChecked()
  expect(within(form).getByRole('checkbox', { name: 'Donnerstag' })).not.toBeChecked()
})

describe('event dialog: no editing without full sight', () => {
  test('a redacted event offers no „Bearbeiten“', async () => {
    const busy = makeOccurrence({
      event_id: 'ev-busy',
      calendar_id: 'cal-team',
      space_id: 'space-team',
      title: null,
      redacted: true,
      visibility: 'private',
    })
    calendarApi({
      'GET /api/calendar/events': page([busy]),
      'GET /api/events/ev-busy': makeEvent({
        id: 'ev-busy',
        calendar_id: 'cal-team',
        title: null,
        description: null,
        location: null,
        organizer: null,
        redacted: true,
        visibility: 'private',
      }),
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Belegt/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Belegt' })
    expect(await within(dialog).findByText('Du siehst diesen Termin nur als belegt.')).toBeVisible()
    expect(within(dialog).queryByRole('button', { name: 'Bearbeiten' })).toBeNull()
    expect(within(dialog).queryByRole('button', { name: 'Löschen' })).toBeNull()
  })

  test('a 403 event.private on the attendees offers no „Bearbeiten“', async () => {
    const meeting = makeOccurrence({
      event_id: 'ev-1',
      calendar_id: 'cal-team',
      space_id: 'space-team',
    })
    calendarApi({
      'GET /api/calendar/events': page([meeting]),
      'GET /api/events/ev-1': makeEvent({ id: 'ev-1', calendar_id: 'cal-team' }),
      'GET /api/events/ev-1/attendees': apiError(403, 'event.private'),
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    expect(
      await within(dialog).findByText(
        'Diesen Termin siehst du nur als belegt; ändern kann ihn nur, wer seinen Inhalt sieht.',
      ),
    ).toBeVisible()
    expect(within(dialog).queryByRole('button', { name: 'Bearbeiten' })).toBeNull()
  })
})
