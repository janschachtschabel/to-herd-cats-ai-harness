import { screen } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeOccurrence } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['calendar.sync'], { id: 'user-me', time_zone: 'Europe/Berlin' })
const mine = makeSpace({
  id: 'space-me',
  kind: 'personal',
  owner_user_id: 'user-me',
  my_role: 'admin',
})
const privat = makeCalendar({
  id: 'cal-privat',
  space_id: 'space-me',
  name: 'Privat',
  kind: 'external',
})

beforeEach(() => localStorage.clear())

/** Module review M10b, finding M10b-C-7: a calendar linked „Nur Verfügbarkeit“ stores
 *  times alone (`canonical.busy_draft`: an empty title, not redacted for its person),
 *  so every one of its events reads „Ohne Titel“ to her, as if she had forgotten a
 *  title, where the mode promised „belegt“. */
test('an event of a calendar linked for availability only reads as busy', async () => {
  mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([privat]),
    'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1' })]),
    'GET /api/calendar/accounts/:id/links': page([
      makeLink({ id: 'link-privat', calendar_id: 'cal-privat', mode: 'busy_only' }),
    ]),
    'GET /api/calendar/events': page([
      makeOccurrence({
        event_id: 'ev',
        calendar_id: 'cal-privat',
        space_id: 'space-me',
        title: '',
        redacted: false,
      }),
    ]),
    'GET /api/calendar/overlays': page([]),
  })
  await renderApp('/calendar?date=2026-11-19')
  const chip = await screen.findByRole('button', { name: /(Ohne Titel|Belegt).*Privat$/ })
  expect(chip).not.toHaveTextContent('Ohne Titel')
  expect(chip).toHaveTextContent('Belegt')
})
