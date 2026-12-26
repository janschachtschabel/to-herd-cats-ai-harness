import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, type Call } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const admin = makeMe(['calendar.manage'], { id: 'user-admin' })

function settingsApi(extra: Record<string, unknown> = {}, me = admin) {
  return mockApi({
    ...shellRoutes(me),
    'GET /api/admin/calendar-settings': { sync_enabled: false, feeds_enabled: false, version: 1 },
    ...extra,
  })
}

async function openSettings() {
  const view = await renderApp('/admin/calendar')
  const form = await screen.findByRole('form', { name: 'Abgleich und Feeds' })
  return { ...view, form }
}

describe('the calendar settings of the administration', () => {
  test('a switch turned on is saved alone, at the version read', async () => {
    const api = settingsApi({
      'PUT /api/admin/calendar-settings': { sync_enabled: false, feeds_enabled: true, version: 2 },
    })
    const { form, user } = await openSettings()
    expect(screen.getByRole('link', { name: 'Kalender-Einstellungen' })).toHaveAttribute(
      'href',
      '/admin/calendar',
    )
    const feeds = within(form).getByRole('checkbox', { name: /Feeds für andere Kalender-Apps/ })
    expect(feeds).not.toBeChecked()
    await user.click(feeds)
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/admin/calendar-settings')[0]?.body).toEqual({
        feeds_enabled: true,
        version: 1,
      }),
    )
  })

  test('turning feeds off asks first: every feed ends', async () => {
    const api = settingsApi({
      'GET /api/admin/calendar-settings': { sync_enabled: true, feeds_enabled: true, version: 4 },
      'PUT /api/admin/calendar-settings': { sync_enabled: true, feeds_enabled: false, version: 5 },
    })
    const { form, user } = await openSettings()
    await user.click(within(form).getByRole('checkbox', { name: /Feeds für andere Kalender-Apps/ }))
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    const confirm = await screen.findByRole('alertdialog', { name: 'Feeds ausschalten?' })
    expect(api.find('PUT', '/api/admin/calendar-settings')).toHaveLength(0)
    await user.click(within(confirm).getByRole('button', { name: 'Ausschalten' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/admin/calendar-settings')[0]?.body).toEqual({
        feeds_enabled: false,
        version: 4,
      }),
    )
  })

  test('a 409 loads the current version and keeps the choice', async () => {
    let version = 1
    const api = settingsApi({
      'GET /api/admin/calendar-settings': () => ({
        sync_enabled: false,
        feeds_enabled: false,
        version,
      }),
      'PUT /api/admin/calendar-settings': (call: Call) =>
        (call.body as { version: number }).version === 1
          ? apiError(409, 'calendar.settings_version_conflict')
          : { sync_enabled: true, feeds_enabled: false, version: 3 },
    })
    const { form, user } = await openSettings()
    await user.click(within(form).getByRole('checkbox', { name: /Eigene Kalender verbinden/ }))
    version = 2
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await user.click(await within(form).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/admin/calendar-settings')).toHaveLength(2))
    expect(api.find('PUT', '/api/admin/calendar-settings')[1]!.body).toEqual({
      sync_enabled: true,
      version: 2,
    })
  })

  test('after a 409 a switch one left alone shows the fresh row and asks nothing', async () => {
    let stored = { sync_enabled: false, feeds_enabled: false, version: 1 }
    const api = settingsApi({
      'GET /api/admin/calendar-settings': () => stored,
      'PUT /api/admin/calendar-settings': (call: Call) =>
        (call.body as { version: number }).version === stored.version
          ? { ...stored, ...(call.body as object), version: stored.version + 1 }
          : apiError(409, 'calendar.settings_version_conflict'),
    })
    const { form, user } = await openSettings()
    const sync = within(form).getByRole('checkbox', { name: /Eigene Kalender verbinden/ })
    const feeds = within(form).getByRole('checkbox', { name: /Feeds für andere Kalender-Apps/ })
    await user.click(sync)
    stored = { sync_enabled: false, feeds_enabled: true, version: 2 }
    await user.click(within(form).getByRole('button', { name: 'Speichern' }))
    await user.click(await within(form).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() => expect(feeds).toBeChecked())
    expect(sync).toBeChecked()
    // Ticking sync off again leaves nothing of hers to send.
    await user.click(sync)
    expect(within(form).getByRole('button', { name: 'Speichern' })).toBeDisabled()
    expect(api.find('PUT', '/api/admin/calendar-settings')).toHaveLength(1)
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  test('without calendar.manage the page does not exist', async () => {
    settingsApi({}, makeMe(['user.manage']))
    await renderApp('/admin/calendar')
    expect(await screen.findByText(/nicht gefunden/i)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Kalender-Einstellungen' })).toBeNull()
  })
})
