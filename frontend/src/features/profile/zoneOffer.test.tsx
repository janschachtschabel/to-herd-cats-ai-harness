import { cleanup, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, test, vi } from 'vitest'
import { viewerZone } from '@/features/automations/zoned'
import type { Me } from '@/lib/api'
import { IDLE_AFTER_MS, resetAttention } from '@/lib/attention'
import { apiError, type Call, makeMe, mockApi } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

afterEach(() => {
  vi.restoreAllMocks()
  resetAttention()
})

/** The app opened on a page that is not the calendar. */
async function opened(me: Me, patch?: () => unknown) {
  let stored = me
  const api = mockApi({
    ...shellRoutes(me, []),
    'GET /api/auth/me': () => stored,
    'PATCH /api/auth/me': (call: Call) => {
      if (patch) return patch()
      const body = call.body as { time_zone: string; version: number }
      stored = { ...stored, user: { ...stored.user, ...body, version: body.version + 1 } }
      return stored
    },
  })
  await renderApp('/spaces')
  await screen.findByRole('main')
  return { sent: () => api.find('PATCH', '/api/auth/me').map((c) => c.body) }
}

const settle = () => new Promise((resolve) => setTimeout(resolve, 50))
const nobody = (id: string) => makeMe([], { id, time_zone: null })

describe("the browser's time zone for a person who has none", () => {
  test('is stored once she is signed in, without the calendar', async () => {
    const app = await opened(nobody('zone-1'))
    await waitFor(() => expect(app.sent()).toEqual([{ time_zone: viewerZone(), version: 1 }]))
    await settle()
    expect(app.sent()).toHaveLength(1)
  })

  test('a stored one stays, and once cleared is not set again in this browser', async () => {
    const own = await opened(makeMe([], { id: 'zone-2', time_zone: 'Asia/Tokyo' }))
    await settle()
    cleanup()
    const cleared = await opened(nobody('zone-2'))
    await settle()
    expect([...own.sent(), ...cleared.sent()]).toEqual([])
  })

  test('one the server refuses is not sent again', async () => {
    const first = await opened(nobody('zone-3'), () => apiError(422, 'users.invalid_time_zone'))
    await waitFor(() => expect(first.sent()).toHaveLength(1))
    await settle()
    cleanup()
    const again = await opened(nobody('zone-3'))
    await settle()
    expect(first.sent()).toHaveLength(1)
    expect(again.sent()).toEqual([])
  })

  test('a failure asks again when the app is opened the next time', async () => {
    const first = await opened(nobody('zone-4'), () => apiError(500, 'internal'))
    await waitFor(() => expect(first.sent()).toHaveLength(1))
    await settle()
    expect(first.sent()).toHaveLength(1)
    cleanup()
    const again = await opened(nobody('zone-4'))
    await waitFor(() => expect(again.sent()).toHaveLength(1))
  })

  test('a tab nobody attends writes nothing', async () => {
    resetAttention(Date.now() - IDLE_AFTER_MS - 1_000)
    const app = await opened(nobody('zone-5'))
    await settle()
    expect(app.sent()).toEqual([])
  })
})
