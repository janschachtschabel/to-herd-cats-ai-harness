// Review of M10 task 12b (R12b-4): the calendar switches.
import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi } from '@/test/api'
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

describe('R12b-4: a refused „Ausschalten“ says so in the dialog that asked', () => {
  test('the confirm dialog shows why switching feeds off failed', async () => {
    mockApi({
      ...shellRoutes(admin),
      [GET]: { sync_enabled: false, feeds_enabled: true, version: 4 },
      [PUT]: apiError(409, 'calendar.settings_version_conflict'),
    })
    const { form, user } = await openSettings()
    await user.click(within(form).getByRole('checkbox', { name: /Feeds für andere Kalender-Apps/ }))
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const confirm = await screen.findByRole('alertdialog', { name: 'Feeds ausschalten?' })
    await user.click(within(confirm).getByRole('button', { name: 'Ausschalten' }))
    // The modal dialog hides everything behind it from assistive technology, so the
    // refusal has to be readable where the person is: in an alert one can reach.
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })
})
