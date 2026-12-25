import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { Permission } from '@/lib/api'

const stored = { drive_enabled: false, mail_enabled: false, obsidian_enabled: false, version: 3 }

function api(permissions: Permission[], extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(makeMe(permissions)),
    'GET /api/admin/integration-settings': stored,
    'GET /api/admin/drive/oauth-clients': page([]),
    'GET /api/admin/drive-accounts': page([]),
    'GET /api/spaces': page([]),
    ...extra,
  })
}

async function form() {
  return screen.findByRole('form', { name: 'Schalter' })
}

describe('the integration switches', () => {
  test('only the switch she touched is sent, at the version read', async () => {
    const mocked = api(['drive.manage', 'mail.manage'], {
      'PUT /api/admin/integration-settings': { ...stored, drive_enabled: true, version: 4 },
    })
    const { user } = await renderApp('/admin/integrations')
    const switches = await form()
    await user.click(within(switches).getByRole('checkbox', { name: /Google Drive/ }))
    await user.click(within(switches).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(mocked.find('PUT', '/api/admin/integration-settings')).toHaveLength(1),
    )
    expect(mocked.find('PUT', '/api/admin/integration-settings')[0]!.body).toEqual({
      version: 3,
      drive_enabled: true,
    })
  })

  test('a switch touched back is not sent, and nothing to save is not offered', async () => {
    api(['drive.manage', 'mail.manage'])
    const { user } = await renderApp('/admin/integrations')
    const switches = await form()
    const mail = within(switches).getByRole('checkbox', { name: /E-Mail/ })
    await user.click(mail)
    await user.click(mail)
    expect(within(switches).getByRole('button', { name: 'Speichern' })).toBeDisabled()
  })

  test('the Obsidian switch is its own, with its own right', async () => {
    const mocked = api(['mail.manage', 'obsidian.manage'], {
      'PUT /api/admin/integration-settings': { ...stored, obsidian_enabled: true, version: 4 },
    })
    const { user } = await renderApp('/admin/integrations')
    const switches = await form()
    await user.click(within(switches).getByRole('checkbox', { name: /Obsidian/ }))
    await user.click(within(switches).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(mocked.find('PUT', '/api/admin/integration-settings')[0]?.body).toEqual({
        version: 3,
        obsidian_enabled: true,
      }),
    )
  })

  test('the mail switch alone: Drive is shown, not changeable, and its apps are not asked', async () => {
    const mocked = api(['mail.manage'])
    await renderApp('/admin/integrations')
    const switches = await form()
    expect(within(switches).getByRole('checkbox', { name: /Google Drive/ })).toBeDisabled()
    expect(within(switches).getByRole('checkbox', { name: /E-Mail/ })).toBeEnabled()
    expect(within(switches).getByRole('checkbox', { name: /Obsidian/ })).toBeDisabled()
    expect(mocked.find('GET', '/api/admin/drive/oauth-clients')).toHaveLength(0)
  })

  test('a conflict is said and, reloaded, her switch stays and the new version is sent', async () => {
    let round = 0
    const mocked = api(['drive.manage', 'mail.manage'], {
      'GET /api/admin/integration-settings': () =>
        round === 0 ? stored : { ...stored, mail_enabled: true, version: 5 },
      'PUT /api/admin/integration-settings': () =>
        round++ === 0
          ? apiError(409, 'integrations.settings_version_conflict')
          : { drive_enabled: true, mail_enabled: true, version: 6 },
    })
    const { user } = await renderApp('/admin/integrations')
    const switches = await form()
    await user.click(within(switches).getByRole('checkbox', { name: /Google Drive/ }))
    await user.click(within(switches).getByRole('button', { name: 'Speichern' }))
    expect(
      await within(switches).findByText(/Jemand hat diesen Eintrag inzwischen geändert/),
    ).toBeInTheDocument()
    await user.click(within(switches).getByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() =>
      expect(within(switches).getByRole('checkbox', { name: /E-Mail/ })).toBeChecked(),
    )
    expect(within(switches).getByRole('checkbox', { name: /Google Drive/ })).toBeChecked()
    await user.click(within(switches).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(mocked.find('PUT', '/api/admin/integration-settings')).toHaveLength(2),
    )
    expect(mocked.find('PUT', '/api/admin/integration-settings')[1]!.body).toEqual({
      version: 5,
      drive_enabled: true,
    })
  })

  test('without either manage right the page is not there', async () => {
    api([])
    await renderApp('/admin/integrations')
    expect(await screen.findByRole('heading', { level: 1 })).not.toHaveTextContent('Integrationen')
  })
})
