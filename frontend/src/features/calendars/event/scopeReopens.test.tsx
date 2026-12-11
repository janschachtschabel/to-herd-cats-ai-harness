import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// Review M10a, A-3 (re-check nit): a series made public again, or taking place again,
// keeps its private and cancelled exceptions so; the scope dialog says it.
const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const weekly = makeEvent({
  id: 'weekly',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  rrule: 'FREQ=WEEKLY',
  visibility: 'private',
  status: 'cancelled',
  organizer: { type: 'user', id: 'user-me' },
})
const thursday = makeOccurrence({
  event_id: 'weekly',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
  recurring: true,
  recurrence_id: '2026-11-19T10:00:00',
})

beforeEach(() => localStorage.clear())

type User = Awaited<ReturnType<typeof renderApp>>['user']

async function saveWith(change: (form: HTMLElement, user: User) => Promise<void>) {
  mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([thursday]),
    'GET /api/events/weekly': weekly,
    'GET /api/events/weekly/attendees': page([]),
  })
  const view = await renderApp('/calendar?view=day&date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: /Planung/ }))
  const dialog = await screen.findByRole('dialog', { name: 'Planung' })
  await view.user.click(await within(dialog).findByRole('button', { name: 'Bearbeiten' }))
  const form = await screen.findByRole('dialog', { name: 'Termin bearbeiten' })
  await change(form, view.user)
  await view.user.click(within(form).getByRole('button', { name: 'Speichern' }))
  const scope = await screen.findByRole('dialog', { name: 'Serientermin ändern' })
  return { ...view, scope }
}

describe('A-3: the scope dialog names the exceptions a series leaves as they are', () => {
  test('made public: private exceptions stay private, for „alle“ but not „nur dieser“', async () => {
    const { user, scope } = await saveWith((form, user) =>
      user.click(within(form).getByRole('checkbox', { name: /Privat/ })),
    )
    await user.click(within(scope).getByLabelText('Alle Termine der Serie'))
    expect(scope).toHaveTextContent('Einzelne Termine der Serie, die privat sind, bleiben privat')
    expect(scope).not.toHaveTextContent('bleiben abgesagt')
    await user.click(within(scope).getByLabelText('Nur dieser Termin'))
    expect(scope).not.toHaveTextContent('bleiben privat')
  })

  test('taking place again: cancelled exceptions stay cancelled', async () => {
    const { user, scope } = await saveWith(async (form, user) => {
      await user.selectOptions(within(form).getByLabelText('Status'), 'confirmed')
    })
    await user.click(within(scope).getByLabelText('Dieser und alle folgenden'))
    expect(scope).toHaveTextContent('Einzeln abgesagte Termine der Serie bleiben abgesagt')
  })
})
