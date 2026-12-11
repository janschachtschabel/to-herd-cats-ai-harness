import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })

describe('an agent’s proposal in the activity (plan M10 task 19)', () => {
  test('names the agent and the event, its start; „Öffnen“ leads to its day', async () => {
    mockApi({
      ...shellRoutes(me),
      'GET /api/activity': page([
        makeActivity({
          reason: 'event_proposal',
          conversation: null,
          message_id: null,
          snippet: '',
          author: { type: 'agent', id: 'agent-1', name: 'Ava' },
          event_proposal: {
            id: 'prop-1',
            title: 'Planung',
            starts_at: '2026-11-16T23:30:00Z',
            ends_at: '2026-11-17T00:30:00Z',
            all_day: false,
          },
        }),
      ]),
    })
    const { user, router } = await renderApp('/activity')
    const entry = (await screen.findByText(/schlägt dir einen Termin vor/)).closest('li')!
    expect(entry).toHaveTextContent('Ava')
    expect(entry).toHaveTextContent('„Planung“')
    expect(entry).toHaveTextContent('17.11.2026, 00:30')
    await user.click(within(entry).getByRole('button', { name: 'Öffnen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/calendar'))
    expect(router.state.location.search).toEqual({ view: 'day', date: '2026-11-17' })
  })
})
