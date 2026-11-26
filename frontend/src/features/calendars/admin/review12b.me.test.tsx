// Review of M10 task 12b (R12b-5): the calendar switches.
import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const admin = makeMe(['calendar.manage'], { id: 'user-admin' })
const PUT = 'PUT /api/admin/calendar-settings'
const GET = 'GET /api/admin/calendar-settings'

async function openSettings() {
  const view = await renderApp('/admin/calendar')
  const form = await screen.findByRole('form', { name: 'Abgleich und Feeds' })
  return { ...view, form }
}

describe('R12b-5: the switches change what the admin herself may do', () => {
  test('saving asks /auth/me again (calendar.feed and calendar.sync are derived)', async () => {
    const api = mockApi({
      ...shellRoutes(admin),
      [GET]: { sync_enabled: false, feeds_enabled: false, version: 1 },
      [PUT]: { sync_enabled: false, feeds_enabled: true, version: 2 },
    })
    const { form, user } = await openSettings()
    const before = api.find('GET', '/api/auth/me').length
    await user.click(within(form).getByRole('checkbox', { name: /Feeds für andere Kalender-Apps/ }))
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/admin/calendar-settings')).toHaveLength(1))
    await waitFor(() => expect(api.find('GET', '/api/auth/me').length).toBeGreaterThan(before))
  })
})
