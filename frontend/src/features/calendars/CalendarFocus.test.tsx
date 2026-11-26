import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarKeys } from './keys'

// Module review M10a, findings M10a-C-2 and M10a-C-6 (WCAG 2.4.3): closing the look at
// an event or „Neuer Termin“ gives the focus back to what opened it, or, where that is
// gone, to the period's heading; opening a day of the month puts it on the heading.
const me = makeMe([], { id: 'user-me' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const meeting = makeEvent({ id: 'meeting', calendar_id: 'cal-team', space_id: 'space-team' })
const shown = makeOccurrence({
  event_id: 'meeting',
  calendar_id: 'cal-team',
  space_id: 'space-team',
  title: 'Planung',
})

beforeEach(() => localStorage.clear())

function calendarApi(listed: () => unknown[], found: () => object = () => meeting) {
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': () => page(listed()),
    'GET /api/events/meeting': () => found(),
    'GET /api/events/meeting/attendees': page([]),
  })
}

describe('M10a-C-2: the focus after a dialog closes', () => {
  test.each(['agenda', 'day', 'week', 'month'])(
    'closing an event gives the focus back to its chip (%s)',
    async (view) => {
      calendarApi(() => [shown])
      const { user } = await renderApp(`/calendar?view=${view}&date=2026-11-19`)
      const chip = await screen.findByRole('button', { name: /Planung/ })
      await user.click(chip)
      await screen.findByRole('dialog', { name: 'Teamrunde' })
      await user.keyboard('{Escape}')
      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
      expect(chip).toHaveFocus()
    },
  )

  test('closing „Neuer Termin“ gives the focus back to its button', async () => {
    calendarApi(() => [])
    const { user } = await renderApp('/calendar?view=agenda&date=2026-11-19')
    const button = await screen.findByRole('button', { name: 'Neuer Termin' })
    await user.click(button)
    await screen.findByRole('dialog', { name: 'Neuer Termin' })
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(button).toHaveFocus()
  })

  test('an event gone meanwhile gives the focus to the period’s heading', async () => {
    const weekly = { ...meeting, rrule: 'FREQ=WEEKLY' }
    let listed = [{ ...shown, recurring: true, recurrence_id: '2026-11-19T10:00:00' }]
    calendarApi(
      () => listed,
      () => weekly,
    )
    const { user, queryClient } = await renderApp('/calendar?view=agenda&date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Planung/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    listed = []
    await queryClient.invalidateQueries({ queryKey: calendarKeys.all })
    const gone = await within(dialog).findByRole('alert')
    await user.click(within(gone).getByRole('button', { name: 'Schließen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByRole('heading', { level: 2, name: /2026/ })).toHaveFocus()
  })
})

describe('M10a-C-6: opening a day of the month from the keyboard', () => {
  test('Enter on a day puts the focus on the day’s heading', async () => {
    calendarApi(() => [shown])
    const { user, router } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('gridcell', { name: /26\. November 2026/ }))
    await user.keyboard('{Enter}')
    await waitFor(() => expect(router.state.location.search).toMatchObject({ view: 'day' }))
    await waitFor(() =>
      expect(screen.getByRole('heading', { level: 2, name: /26\. November 2026/ })).toHaveFocus(),
    )
  })
})
