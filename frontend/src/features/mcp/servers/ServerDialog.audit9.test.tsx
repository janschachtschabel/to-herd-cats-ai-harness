import { screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeConnector, makeServer } from '@/test/mcp'
import { renderApp } from '@/test/render'

// Audit 9, AU9-2 and AU9-3: changing an external server.

const SRV = 'srv-9'

test('loading the current version after a conflict keeps what was typed', async () => {
  const now = { server: makeServer({ id: SRV, connector_scope: 'none', version: 1 }) }
  mockApi({
    'GET /api/auth/me': makeMe(['ai.manage']),
    'GET /api/spaces': page([]),
    [`GET /api/ai/mcp-servers/${SRV}`]: () => now.server,
    [`GET /api/ai/mcp-servers/${SRV}/tools`]: page([]),
    [`PATCH /api/ai/mcp-servers/${SRV}`]: () => {
      now.server = { ...now.server, version: 2 }
      return apiError(409, 'mcp_server.version_conflict')
    },
  })
  const { user } = await renderApp(`/admin/ai/mcp-servers/${SRV}`)
  await user.click(await screen.findByRole('button', { name: 'Bearbeiten' }))
  const name = within(await screen.findByRole('dialog')).getByLabelText('Name')
  await user.clear(name)
  await user.type(name, 'Mein neuer Name')
  await user.click(screen.getByRole('button', { name: 'Speichern' }))
  // The message promises: load the current version, your input is kept.
  await user.click(await screen.findByRole('button', { name: 'Aktuelle Fassung laden' }))
  await waitFor(() =>
    expect(screen.queryByRole('button', { name: 'Aktuelle Fassung laden' })).toBeNull(),
  )
  expect(within(screen.getByRole('dialog')).getByLabelText('Name')).toHaveValue('Mein neuer Name')
})

test('the form shows the shared connector the server uses', async () => {
  const connector = makeConnector({ id: 'con-9', name: 'Firmen-Token' })
  mockApi({
    'GET /api/auth/me': makeMe(['ai.manage']),
    'GET /api/spaces': page([]),
    [`GET /api/ai/mcp-servers/${SRV}`]: makeServer({ id: SRV, connector_id: 'con-9' }),
    [`GET /api/ai/mcp-servers/${SRV}/tools`]: page([]),
    'GET /api/ai/connectors/con-9': connector,
    'GET /api/ai/connectors': page([connector]),
  })
  const { user } = await renderApp(`/admin/ai/mcp-servers/${SRV}`)
  await user.click(await screen.findByRole('button', { name: 'Bearbeiten' }))
  const dialog = await screen.findByRole('dialog')
  const option = await within(dialog).findByRole<HTMLOptionElement>('option', {
    name: 'Firmen-Token',
  })
  expect(option.selected).toBe(true)
})
