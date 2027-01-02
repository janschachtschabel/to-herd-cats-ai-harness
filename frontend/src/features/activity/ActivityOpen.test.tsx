import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// Module review M10a, finding M10a-C-8: every calendar entry of the activity opens
// its subject: an event on its day in the calendar (a reminder: that occurrence), a
// paused subscription in its space with the subscription's dialog.
const EVENT = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5d'
const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })

function calendarEntry(reason: 'invitation' | 'invite_reply' | 'event_reminder') {
  return makeActivity({
    reason,
    conversation: null,
    message_id: null,
    author: null,
    snippet: '',
    calendar_event: {
      id: EVENT,
      title: 'Planung',
      starts_at: '2026-11-16T23:30:00Z',
      ends_at: '2026-11-17T00:30:00Z',
      all_day: false,
      cancelled: false,
      response: 'needs_action',
      occurs_at: reason === 'event_reminder' ? '2026-11-23T23:30:00Z' : null,
      redacted: false,
    },
  })
}

describe('M10a-C-8: „Öffnen“ on calendar entries', () => {
  test.each(['invitation', 'invite_reply'] as const)(
    'a(n) %s opens its event on its day in the person’s zone',
    async (reason) => {
      mockApi({ ...shellRoutes(me), 'GET /api/activity': page([calendarEntry(reason)]) })
      const { user, router } = await renderApp('/activity')
      const entry = (await screen.findByText(/Planung/)).closest('li')!
      await user.click(within(entry).getByRole('button', { name: 'Öffnen' }))
      await waitFor(() => expect(router.state.location.pathname).toBe('/calendar'))
      // 23:30 UTC is already the 17th in Berlin.
      expect(router.state.location.search).toEqual({
        view: 'day',
        date: '2026-11-17',
        event: EVENT,
      })
    },
  )

  test('a reminder opens the occurrence it reminds of', async () => {
    mockApi({ ...shellRoutes(me), 'GET /api/activity': page([calendarEntry('event_reminder')]) })
    const { user, router } = await renderApp('/activity')
    const entry = (await screen.findByText(/Planung/)).closest('li')!
    await user.click(within(entry).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/calendar'))
    expect(router.state.location.search).toEqual({
      view: 'day',
      date: '2026-11-24',
      event: EVENT,
      occurrence: '2026-11-23T23:30:00Z',
    })
  })

  test('a paused subscription opens its dialog in its space', async () => {
    const SPACE = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5b'
    const CAL = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5e'
    mockApi({
      ...shellRoutes(me),
      'GET /api/activity': page([
        makeActivity({
          reason: 'calendar_paused',
          conversation: null,
          message_id: null,
          author: null,
          snippet: '',
          calendar_subscription: {
            id: 'sub-1',
            calendar_id: CAL,
            space_id: SPACE,
            host: 'feiertage.example.org',
            paused: true,
          },
        }),
      ]),
    })
    const { user, router } = await renderApp('/activity')
    const entry = (await screen.findByText(/feiertage\.example\.org/)).closest('li')!
    await user.click(within(entry).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe(`/spaces/${SPACE}/calendar`))
    expect(router.state.location.search).toEqual({ subscription: CAL })
  })
})
