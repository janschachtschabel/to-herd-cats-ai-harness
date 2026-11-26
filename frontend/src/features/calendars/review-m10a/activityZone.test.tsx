import { screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeCalendar, makeOccurrence } from '@/test/calendars'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// Module review M10a, finding M10a-C-3: the calendar shows times in the person's own
// zone (plan decision 9 as changed in task 12a) and names it; the activity's
// invitations and reminders (task 11) still use the browser's zone and name none. With
// a profile zone other than the browser's, the two pages give different clock times
// for one event.
const tokyo = makeMe([], { id: 'user-me', time_zone: 'Asia/Tokyo' })
// 09:00 UTC is 18:00 in Tokyo; this test process (the „browser“) stands on UTC.
const START = '2026-11-23T09:00:00Z'

describe('M10a-C-3: one event, one clock time on every page', () => {
  test('the calendar shows the event at 18:00, the profile’s zone', async () => {
    mockApi({
      ...shellRoutes(tokyo, []),
      'GET /api/calendars': page([makeCalendar({ id: 'cal-1' })]),
      'GET /api/calendar/events': page([
        makeOccurrence({ title: 'Planung', start: START, end: '2026-11-23T10:00:00Z' }),
      ]),
    })
    await renderApp('/calendar?view=agenda&date=2026-11-23')
    expect(await screen.findByRole('button', { name: /Planung/ })).toHaveTextContent('18:00')
  })

  test.each(['invitation', 'event_reminder'] as const)(
    'the activity shows a(n) %s at 18:00 too',
    async (reason) => {
      mockApi({
        ...shellRoutes(tokyo, []),
        'GET /api/activity': page([
          makeActivity({
            reason,
            conversation: null,
            message_id: null,
            author: null,
            snippet: '',
            calendar_event: {
              id: 'ev-1',
              title: 'Planung',
              starts_at: START,
              ends_at: '2026-11-23T10:00:00Z',
              all_day: false,
              cancelled: false,
              response: 'needs_action',
              occurs_at: reason === 'event_reminder' ? START : null,
              redacted: false,
            },
          }),
        ]),
      })
      await renderApp('/activity')
      const entry = (await screen.findByText(/Planung/)).closest('li')!
      expect(entry).toHaveTextContent('18:00')
    },
  )
})
