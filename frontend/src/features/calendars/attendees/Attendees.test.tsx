import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeEntry, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeAttendee, makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarEventKeys } from '../live'

const me = makeMe(['directory.read'], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const meeting = makeOccurrence({
  event_id: 'ev-1',
  calendar_id: 'cal-team',
  space_id: 'space-team',
})
const event = makeEvent({
  id: 'ev-1',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  organizer: { type: 'user', id: 'user-me' },
  version: 3,
})
const lea = makeAttendee({ principal_id: 'user-lea', name: 'Lea Löwe', response: 'accepted' })
const outside = makeAttendee({
  type: 'email',
  principal_id: null,
  email: 'kunde@example.com',
  name: 'Kunde',
  delivery: 'not_sent',
})
const helper = makeAttendee({
  type: 'agent',
  principal_id: 'agent-1',
  name: 'Protokollant',
  response: 'accepted',
})

beforeEach(() => localStorage.clear())

function eventApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([meeting]),
    'GET /api/events/ev-1': event,
    'GET /api/events/ev-1/attendees': page([lea, outside, helper]),
    ...extra,
  })
}

async function openEvent() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
  return { ...view, dialog }
}

describe('attendees', () => {
  test('each with an answer; an address outside the system is „nicht zugestellt“', async () => {
    eventApi()
    const { dialog } = await openEvent()
    const list = await within(dialog).findByRole('list', { name: 'Eingeladene' })
    const rows = within(list).getAllByRole('listitem')
    expect(rows[0]).toHaveTextContent('Lea Löwe')
    expect(rows[0]).toHaveTextContent('zugesagt')
    expect(rows[1]).toHaveTextContent('Kunde')
    expect(rows[1]).toHaveTextContent('kunde@example.com')
    expect(rows[1]).toHaveTextContent('nicht zugestellt')
    expect(rows[1]).toHaveTextContent('gib ihnen den Termin selbst weiter')
    expect(rows[2]).toHaveTextContent('Protokollant')
    expect(rows[2]).toHaveTextContent('Agent')
    // A person of the system is told in the activity view: never „nicht zugestellt“.
    expect(rows[0]).not.toHaveTextContent('nicht zugestellt')
    // The event's file, to pass on to the address (plan M10 Task 7b).
    const file = within(dialog).getByRole('link', { name: 'Termin als .ics-Datei herunterladen' })
    expect(file).toHaveAttribute('href', '/api/events/ev-1.ics')
  })

  test('without an address outside the system there is no file to pass on', async () => {
    eventApi({ 'GET /api/events/ev-1/attendees': page([lea, helper]) })
    const { dialog } = await openEvent()
    await within(dialog).findByRole('list', { name: 'Eingeladene' })
    // The event's own export stays (task 12b); the hint to pass it on does not.
    expect(
      within(dialog).queryByRole('link', { name: 'Termin als .ics-Datei herunterladen' }),
    ).toBeNull()
  })

  test('an address the linked Google calendar tells is „über Google zugestellt“', async () => {
    const told = { ...outside, delivery: 'provider' as const }
    eventApi({ 'GET /api/events/ev-1/attendees': page([lea, told]) })
    const { dialog } = await openEvent()
    const list = await within(dialog).findByRole('list', { name: 'Eingeladene' })
    const rows = within(list).getAllByRole('listitem')
    expect(rows[1]).toHaveTextContent('über Google zugestellt')
    expect(rows[1]).not.toHaveTextContent('nicht zugestellt')
    // Nothing to pass on by hand.
    expect(
      within(dialog).queryByRole('link', { name: 'Termin als .ics-Datei herunterladen' }),
    ).toBeNull()
  })

  // Module review M10b, C-2: until the round has sent the event, Google has not invited
  // the address yet; it is „wird über Google zugestellt“, never „nicht zugestellt“ with
  // the advice to pass the event on. The round's settle announces the event
  // (`calendar.changed`), and the open dialog shows „über Google zugestellt“.
  test('an address Google will invite is „wird über Google zugestellt“ until it is sent', async () => {
    let delivery = 'pending'
    const api = eventApi({
      'GET /api/events/ev-1/attendees': () => page([lea, { ...outside, delivery }]),
    })
    const { dialog, queryClient } = await openEvent()
    const list = await within(dialog).findByRole('list', { name: 'Eingeladene' })
    const row = () => within(list).getAllByRole('listitem')[1]!
    expect(row()).toHaveTextContent('wird über Google zugestellt')
    expect(row()).not.toHaveTextContent('nicht zugestellt')
    expect(row()).not.toHaveTextContent('selbst weiter')
    expect(
      within(dialog).queryByRole('link', { name: 'Termin als .ics-Datei herunterladen' }),
    ).toBeNull()
    delivery = 'provider'
    for (const queryKey of calendarEventKeys('space-team'))
      await queryClient.invalidateQueries({ queryKey })
    await waitFor(() =>
      expect(api.find('GET', '/api/events/ev-1/attendees').length).toBeGreaterThan(1),
    )
    await waitFor(() => expect(row()).not.toHaveTextContent('wird über'))
    expect(row()).toHaveTextContent('über Google zugestellt')
  })

  test('invite a person found in the directory and an address, remove one, save the list', async () => {
    const ben = makeEntry({ id: 'user-ben', name: 'Ben Berg' })
    const group = makeEntry({ type: 'group', id: 'group-1', name: 'Bereich Berg' })
    const api = eventApi({
      'GET /api/directory': page([ben, group]),
      'PUT /api/events/ev-1/attendees': { version: 4 },
    })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Eingeladene bearbeiten' }))
    await user.type(
      within(dialog).getByRole('combobox', { name: 'Person oder Agent einladen' }),
      'Be',
    )
    const listbox = await within(dialog).findByRole('listbox')
    await within(listbox).findByText('Ben Berg')
    const options = within(listbox).getAllByRole('option')
    // Groups are not invited.
    expect(options.map((o) => o.textContent)).toEqual([expect.stringContaining('Ben Berg')])
    await user.click(options[0]!)
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'gast@example.org')
    await user.type(within(dialog).getByLabelText('Name (optional)'), 'Gast')
    await user.click(within(dialog).getByRole('button', { name: 'Adresse hinzufügen' }))
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'KUNDE@example.com')
    await user.click(within(dialog).getByRole('button', { name: 'Adresse hinzufügen' }))
    expect(within(dialog).getByText('Steht schon auf der Liste.')).toBeInTheDocument()
    await user.clear(within(dialog).getByLabelText('E-Mail-Adresse'))
    await user.click(within(dialog).getByRole('button', { name: '„Lea Löwe“ entfernen' }))
    await user.selectOptions(within(dialog).getByLabelText('Teilnahme von Gast'), 'optional')
    await user.click(within(dialog).getByRole('button', { name: 'Eingeladene speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/events/ev-1/attendees')).toHaveLength(1))
    expect(api.find('PUT', '/api/events/ev-1/attendees')[0]!.body).toEqual({
      version: 3,
      attendees: [
        { type: 'email', email: 'kunde@example.com', name: 'Kunde', role: 'required' },
        { type: 'agent', id: 'agent-1', role: 'required' },
        { type: 'user', id: 'user-ben', role: 'required' },
        { type: 'email', email: 'gast@example.org', name: 'Gast', role: 'optional' },
      ],
    })
    expect(
      await within(dialog).findByRole('button', { name: 'Eingeladene bearbeiten' }),
    ).toBeVisible()
  })

  test('without the directory, only addresses can be added', async () => {
    mockApi({
      ...shellRoutes(makeMe([], { id: 'user-me' }), [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([meeting]),
      'GET /api/events/ev-1': event,
      'GET /api/events/ev-1/attendees': page([]),
    })
    const { user, dialog } = await openEvent()
    expect(await within(dialog).findByText('Niemand eingeladen.')).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Eingeladene bearbeiten' }))
    expect(within(dialog).queryByRole('combobox')).toBeNull()
    expect(within(dialog).getByLabelText('E-Mail-Adresse')).toBeInTheDocument()
  })

  test('an address typed before cancelling does not hold up the next save', async () => {
    const api = eventApi({ 'PUT /api/events/ev-1/attendees': { version: 4 } })
    const { user, dialog } = await openEvent()
    await user.click(await within(dialog).findByRole('button', { name: 'Eingeladene bearbeiten' }))
    await user.type(within(dialog).getByLabelText('E-Mail-Adresse'), 'gast@example.org')
    await user.click(within(dialog).getByRole('button', { name: 'Abbrechen' }))
    await user.click(await within(dialog).findByRole('button', { name: 'Eingeladene bearbeiten' }))
    await user.click(within(dialog).getByRole('button', { name: '„Lea Löwe“ entfernen' }))
    await user.click(within(dialog).getByRole('button', { name: 'Eingeladene speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/events/ev-1/attendees')).toHaveLength(1))
  })
})
