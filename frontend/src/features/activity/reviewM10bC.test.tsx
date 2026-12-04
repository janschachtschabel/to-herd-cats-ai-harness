import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

/** Module review M10b, finding M10b-C-3: an account that failed five times was told
 *  (`calendar_sync`); then the switch went off, or she paused it herself. The entry
 *  shows what holds now (`messaging/activity_sync.py`), and the sentence falls through
 *  to „wird wieder abgeglichen“, though nothing is synced. */
test.each([
  ['paused for her (the switch, her standing)', 'calendar_sync.timeout'],
  ['paused by herself', 'calendar_sync.paused_by_person'],
])('a paused account is not said to be synced again: %s', async (_name, lastCode) => {
  mockApi({
    ...shellRoutes(makeMe([])),
    'GET /api/activity': page([
      makeActivity({
        reason: 'calendar_sync',
        conversation: null,
        message_id: null,
        author: null,
        snippet: '',
        calendar_account: {
          id: 'acc-paused',
          provider: 'google',
          state: 'paused',
          last_code: lastCode,
          conflicts: 0,
          too_large: 0,
          gone: 0,
        },
      }),
    ]),
  })
  await renderApp('/activity')
  const said = await screen.findByText(/Google-Kalender/)
  expect(said).not.toHaveTextContent('Dein Google-Kalender wird wieder abgeglichen.')
})
