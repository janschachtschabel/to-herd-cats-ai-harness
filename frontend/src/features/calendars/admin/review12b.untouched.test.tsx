// Review of M10 task 12b (R12b-1): the calendar switches.
import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, type Call } from '@/test/api'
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

describe('R12b-1: a switch one never touched is not written back after a 409', () => {
  // I only tick „Eigene Kalender verbinden“. Meanwhile another admin switched the
  // feeds; my save is refused (409) and I load the current version. What I send then
  // is my one change, not the other switch as I saw it when the page opened.
  test.each([
    // The other admin switched feeds OFF (every feed ended): mine must not switch
    // them back on.
    { opened: true, theirs: false },
    // The other admin switched feeds ON: mine must not end every feed.
    { opened: false, theirs: true },
  ])('feeds opened $opened, switched to $theirs by someone else', async ({ opened, theirs }) => {
    let stored = { sync_enabled: false, feeds_enabled: opened, version: 1 }
    const api = mockApi({
      ...shellRoutes(admin),
      [GET]: () => stored,
      [PUT]: (call: Call) =>
        (call.body as { version: number }).version === stored.version
          ? { ...stored, sync_enabled: true, version: stored.version + 1 }
          : apiError(409, 'calendar.settings_version_conflict'),
    })
    const { form, user } = await openSettings()
    await user.click(within(form).getByRole('checkbox', { name: /Eigene Kalender verbinden/ }))
    stored = { sync_enabled: false, feeds_enabled: theirs, version: 2 }
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await user.click(await within(form).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() => expect(within(form).queryByText(/Aktuelle Fassung laden/)).toBeNull())
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/admin/calendar-settings')).toHaveLength(2))
    expect(api.find('PUT', '/api/admin/calendar-settings')[1]!.body).toEqual({
      sync_enabled: true,
      version: 2,
    })
  })
})

describe('M11 R7-2: after a reload, a switch someone else set can be set back', () => {
  test('feeds switched on by someone else can be switched off again', async () => {
    let stored = { sync_enabled: false, feeds_enabled: false, version: 1 }
    mockApi({
      ...shellRoutes(admin),
      [GET]: () => stored,
      [PUT]: (call: Call) =>
        (call.body as { version: number }).version === stored.version
          ? { ...stored, ...(call.body as object), version: stored.version + 1 }
          : apiError(409, 'calendar.settings_version_conflict'),
    })
    const { form, user } = await openSettings()
    await user.click(within(form).getByRole('checkbox', { name: /Eigene Kalender verbinden/ }))
    stored = { sync_enabled: false, feeds_enabled: true, version: 2 }
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await user.click(await within(form).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    const feeds = within(form).getByRole('checkbox', { name: /Feeds/ })
    await waitFor(() => expect(feeds).toBeChecked())
    await user.click(feeds)
    expect(feeds).not.toBeChecked()
  })
})
