import { fireEvent, screen, waitFor, within } from '@testing-library/react'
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

describe('event view: changing', () => {
  test('without calendar.write in the space there is no „Bearbeiten“', async () => {
    const reading = makeOccurrence({
      event_id: 'ev-open',
      calendar_id: 'cal-open',
      title: 'Lesung',
    })
    eventApi({
      'GET /api/calendar/events': page([reading]),
      'GET /api/events/ev-open': makeEvent({
        id: 'ev-open',
        calendar_id: 'cal-open',
        title: 'Lesung',
      }),
      'GET /api/events/ev-open/attendees': page([]),
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Lesung/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Lesung' })
    expect(await within(dialog).findByText('Niemand eingeladen.')).toBeInTheDocument()
    expect(within(dialog).queryByRole('button', { name: 'Bearbeiten' })).toBeNull()
    expect(within(dialog).queryByRole('button', { name: 'Löschen' })).toBeNull()
  })

  test('a series asks the scope on saving; „nur dieser“ changes the opened occurrence', async () => {
    const api = eventApi({
      'PATCH /api/events/series': {
        event: makeEvent({ id: 'override', series_id: 'series' }),
        dropped_overrides: 0,
        dropped_exdates: 0,
      },
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    const title = within(form).getByLabelText('Titel')
    expect(title).toHaveValue('Jour fixe')
    expect(within(form).getByLabelText('Wiederholung')).toHaveValue('weekly')
    await user.clear(title)
    await user.type(title, 'Jour fixe (verlegt)')
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin ändern' })
    expect(within(scope).getByRole('radio', { name: 'Nur dieser Termin' })).toBeChecked()
    await user.click(within(scope).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PATCH', '/api/events/series')).toHaveLength(1))
    const [call] = api.find('PATCH', '/api/events/series')
    expect(call!.query.get('scope')).toBe('this')
    expect(call!.query.get('occurrence')).toBe('2026-11-19T10:00:00')
    expect(call!.query.get('dry_run')).toBe('false')
    expect(call!.body).toEqual({ version: 4, title: 'Jour fixe (verlegt)' })
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  test('a 409 on saving reloads the event and says so', async () => {
    let version = 4
    let release = () => {}
    const fresh = { ...series, version: 5, title: 'Neu' }
    const api = eventApi({
      'GET /api/events/series': () =>
        version === 4 ? series : new Promise((resolve) => (release = () => resolve(fresh))),
      'PATCH /api/events/series': () => {
        version = 5
        return apiError(409, 'event.version_conflict')
      },
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    await user.type(within(form).getByLabelText('Ort'), 'Raum 2')
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin ändern' })
    await user.click(within(scope).getByRole('radio', { name: 'Alle Termine der Serie' }))
    await user.click(within(scope).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('GET', '/api/events/series')).toHaveLength(2))
    // Until the fresh event is there, nothing claims it was reloaded.
    expect(screen.queryByText(/Der Termin wurde inzwischen geändert/)).toBeNull()
    release()
    const reloaded = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    expect(
      await within(reloaded).findByText(
        /Der Termin wurde inzwischen geändert\. Die aktuelle Fassung/,
      ),
    ).toBeInTheDocument()
    // The notice comes with the fresh values, never above the old ones.
    expect(within(reloaded).getByLabelText('Titel')).toHaveValue('Neu')
    expect(within(reloaded).getByLabelText('Ort')).toHaveValue('')
  })

  test('deleting „dieser und alle folgenden“ ends the series at the occurrence', async () => {
    const api = eventApi({ 'DELETE /api/events/series': { status: 204 } })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Löschen' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin löschen' })
    await user.click(within(scope).getByRole('radio', { name: 'Dieser und alle folgenden' }))
    await user.click(within(scope).getByRole('button', { name: 'Löschen' }))
    await waitFor(() => expect(api.find('DELETE', '/api/events/series')).toHaveLength(1))
    const [call] = api.find('DELETE', '/api/events/series')
    expect(call!.query.get('scope')).toBe('following')
    expect(call!.query.get('occurrence')).toBe('2026-11-19T10:00:00')
    expect(call!.query.get('version')).toBe('4')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  test('moving one occurrence to another day keeps „nur dieser“ open', async () => {
    const api = eventApi({
      'PATCH /api/events/series': { event: series, dropped_overrides: 0, dropped_exdates: 0 },
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    fireEvent.change(within(form).getByLabelText('Beginnt am'), { target: { value: '2026-11-20' } })
    expect(within(form).getByRole('checkbox', { name: 'Donnerstag' })).toBeChecked()
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin ändern' })
    const only = within(scope).getByRole('radio', { name: 'Nur dieser Termin' })
    expect(only).toBeEnabled()
    expect(only).toBeChecked()
    await user.click(within(scope).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PATCH', '/api/events/series')).toHaveLength(1))
    expect(api.find('PATCH', '/api/events/series')[0]!.body).not.toHaveProperty('rrule')
  })

  test('an override whose series one cannot read offers no series editor', async () => {
    const override = makeEvent({
      id: 'override',
      series_id: 'hidden-series',
      recurrence_id: '2026-11-19T10:00:00',
      calendar_id: 'cal-team',
      title: 'Jour fixe',
    })
    eventApi({
      'GET /api/calendar/events': page([
        {
          ...third,
          event_id: 'override',
          recurring: false,
          recurrence_id: null,
          series_id: 'hidden-series',
        },
      ]),
      'GET /api/events/override': override,
      'GET /api/events/override/attendees': page([]),
      'GET /api/events/hidden-series': apiError(404, 'event.not_found'),
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    expect(within(form).getByLabelText('Titel')).toHaveValue('Jour fixe')
    expect(within(form).queryByLabelText('Wiederholung')).toBeNull()
  })

  test('the private mark: only its organiser or someone with calendar.manage changes it', async () => {
    eventApi()
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    expect(within(form).getByRole('checkbox', { name: 'Privat' })).toBeDisabled()
  })

  test('an admin (calendar.manage) may change the private mark of another’s event', async () => {
    mockApi({
      ...shellRoutes(makeMe(['calendar.manage'], { id: 'user-me' }), [team, open]),
      'GET /api/calendars': page([apfel, manual]),
      'GET /api/calendar/events': page([third]),
      'GET /api/events/series': series,
      'GET /api/events/series/attendees': page([]),
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
    const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
    expect(within(form).getByRole('checkbox', { name: 'Privat' })).toBeEnabled()
  })

  test('a delete closes at once, without waiting for the views to reload', async () => {
    let windows = 0
    eventApi({
      'GET /api/calendar/events': () => (++windows === 1 ? page([third]) : new Promise(() => {})),
      'DELETE /api/events/series': { status: 204 },
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Löschen' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin löschen' })
    await user.click(within(scope).getByRole('radio', { name: 'Alle Termine der Serie' }))
    await user.click(within(scope).getByRole('button', { name: 'Löschen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(windows).toBeGreaterThan(1)
  })

  test('a 409 on deleting reloads the event, so a second try has its version', async () => {
    let version = 4
    const api = eventApi({
      'GET /api/events/series': () => ({ ...series, version }),
      'DELETE /api/events/series': () => {
        if (version === 5) return { status: 204 }
        version = 5
        return apiError(409, 'event.version_conflict')
      },
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Löschen' }))
    const scope = await screen.findByRole('dialog', { name: 'Serientermin löschen' })
    await user.click(within(scope).getByRole('radio', { name: 'Alle Termine der Serie' }))
    await user.click(within(scope).getByRole('button', { name: 'Löschen' }))
    await waitFor(() => expect(api.find('GET', '/api/events/series')).toHaveLength(2))
    await user.click(within(scope).getByRole('button', { name: 'Löschen' }))
    await waitFor(() => expect(api.find('DELETE', '/api/events/series')).toHaveLength(2))
    expect(api.find('DELETE', '/api/events/series')[1]!.query.get('version')).toBe('5')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })
})

describe('event view: an organiser outside the system (plan M10 Task 7b)', () => {
  test('an imported event names its organiser by address', async () => {
    eventApi({ 'GET /api/events/series': { ...series, organizer_email: 'chefin@example.org' } })
    const { dialog } = await openEvent()
    const term = await within(dialog).findByText('Organisiert von')
    expect(term.nextElementSibling).toHaveTextContent('chefin@example.org')
  })

  test('without one, no line', async () => {
    eventApi()
    const { dialog } = await openEvent()
    await within(dialog).findByText('Apfel')
    expect(within(dialog).queryByText('Organisiert von')).toBeNull()
  })
})
