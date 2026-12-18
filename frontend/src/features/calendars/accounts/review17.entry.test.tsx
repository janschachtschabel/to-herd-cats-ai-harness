// Review of M10 task 17 (R17-7): proof, expected to fail until fixed.
import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

beforeEach(() => localStorage.clear())

describe('review 17: the way to my accounts', () => {
  test('R17-7 with syncing off, an account I still hold can be reached from the calendar', async () => {
    // `docs/de/KALENDER.md`: „Ist der Abgleich für sie aus, sieht sie ihre Konten weiter und
    // kann sie trennen oder anhalten“. The only way there needs `calendar.sync`.
    const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
    const mine = makeSpace({ id: 'space-me', kind: 'personal', owner_user_id: 'user-me' })
    const work = makeCalendar({
      id: 'cal-ext',
      space_id: 'space-me',
      name: 'Arbeit',
      kind: 'external',
    })
    mockApi({
      ...shellRoutes(me, [mine]),
      'GET /api/calendars': page([work]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/overlays': page([]),
      'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1', state: 'paused' })]),
      'GET /api/calendar/accounts/:id/links': page([makeLink({ account_id: 'acc-1' })]),
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await screen.findByRole('button', { name: 'Aktionen für Arbeit' })
    const manage = screen.queryByRole('button', { name: 'Kalender verwalten' })
    expect(manage).not.toBeNull()
    await user.click(manage!)
    expect(await screen.findByRole('menuitem', { name: /Verbundene Kalender/ })).toBeInTheDocument()
  })
})
