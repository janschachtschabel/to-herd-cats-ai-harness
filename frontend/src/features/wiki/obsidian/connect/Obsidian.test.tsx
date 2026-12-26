import { screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const start = makePage({ space_id: 'space-1', title: 'Start', slug: 'start', path: 'start' })
const laptop = {
  id: 'c-1',
  space_id: 'space-1',
  space_name: 'Handbuch',
  name: 'Laptop',
  created_at: '2027-05-01T10:00:00Z',
  last_used_at: null,
  revoked_at: null,
}
const other = { ...laptop, id: 'c-2', space_id: 'space-2', space_name: 'Privat', name: 'PC' }

async function openMenu(
  rights: Parameters<typeof makeMe>[0] = ['obsidian.connect'],
  more: object = {},
  role = 'editor',
) {
  const space = makeSpace({ id: 'space-1', name: 'Handbuch', my_role: role as 'editor' })
  const { calls } = mockApi({
    'GET /api/auth/me': makeMe(rights),
    'GET /api/auth/me/totp': { enabled_at: null, recovery_codes_left: 0 },
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(start)]),
    'GET /api/spaces/:id/pages/by-path': start,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    'GET /api/obsidian/connections': page([laptop, other]),
    ...more,
  })
  const { user } = await renderApp('/spaces/space-1')
  await user.click(await screen.findByRole('button', { name: 'Aktionen für diesen Bereich' }))
  return { user, calls }
}

async function openDialog(...args: Parameters<typeof openMenu>) {
  const opened = await openMenu(...args)
  await opened.user.click(await screen.findByRole('menuitem', { name: 'Mit Obsidian verbinden …' }))
  return {
    ...opened,
    dialog: await screen.findByRole('dialog', { name: 'Mit Obsidian verbinden' }),
  }
}

test('a space is exported for Obsidian too; connecting needs the right', async () => {
  await openMenu([])
  const item = await screen.findByRole('menuitem', { name: 'Für Obsidian exportieren (ZIP)' })
  expect(item).toHaveAttribute('href', '/api/spaces/space-1/export?format=obsidian')
  expect(screen.queryByRole('menuitem', { name: 'Mit Obsidian verbinden …' })).toBeNull()
})

test('the plugin, the steps and one’s connected vaults', async () => {
  const { dialog } = await openDialog()
  expect(within(dialog).getByRole('link', { name: 'Plugin herunterladen' })).toHaveAttribute(
    'href',
    '/api/obsidian/plugin',
  )
  expect(await within(dialog).findByRole('article', { name: 'Laptop' })).toHaveTextContent(
    'Handbuch',
  )
  expect(within(dialog).getByRole('article', { name: 'PC' })).toHaveTextContent('Privat')
  expect(dialog).not.toHaveTextContent('nur lesen')
})

test('a reader hears that changes stay in the vault', async () => {
  const { dialog } = await openDialog(['obsidian.connect'], {}, 'viewer')
  expect(dialog).toHaveTextContent('Du darfst diesen Bereich nur lesen')
})

test('a new key is shown once and closing asks first', async () => {
  const secret = 'herd_obs_geheim'
  const { user, calls, dialog } = await openDialog(['obsidian.connect'], {
    'POST /api/obsidian/connections': { ...laptop, secret },
  })
  await user.type(within(dialog).getByLabelText('Name der Verbindung'), 'Laptop')
  await user.click(within(dialog).getByRole('button', { name: 'Schlüssel anlegen' }))
  expect(await within(dialog).findByLabelText('Schlüssel')).toHaveValue(secret)
  expect(within(dialog).getByLabelText('Adresse der App')).toHaveValue(window.location.origin)
  const sent = calls.find((c) => c.method === 'POST')
  expect(sent?.body).toEqual({ space_id: 'space-1', name: 'Laptop' })

  await user.keyboard('{Escape}')
  const asked = await screen.findByRole('alertdialog', { name: 'Schlüssel übernommen?' })
  await user.click(within(asked).getByRole('button', { name: 'Trotzdem schließen' }))
  await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())
  expect(document.body.innerHTML).not.toContain(secret)
})

test('a connection is ended after a question', async () => {
  const { user, calls, dialog } = await openDialog(['obsidian.connect'], {
    'DELETE /api/obsidian/connections/c-1': null,
  })
  await user.click(await within(dialog).findByRole('button', { name: '„Laptop“ beenden' }))
  const asked = await screen.findByRole('alertdialog', { name: 'Verbindung beenden?' })
  await user.click(within(asked).getByRole('button', { name: 'Beenden' }))
  await waitFor(() => expect(calls.some((c) => c.method === 'DELETE')).toBe(true))
})

test('a refusal is worded', async () => {
  const { user, dialog } = await openDialog(['obsidian.connect'], {
    'POST /api/obsidian/connections': {
      status: 409,
      body: { error: { code: 'obsidian.connection_limit', message: 'x', trace_id: 'a' } },
    },
  })
  await user.type(within(dialog).getByLabelText('Name der Verbindung'), 'X')
  await user.click(within(dialog).getByRole('button', { name: 'Schlüssel anlegen' }))
  expect(await within(dialog).findByText(/schon zehn/)).toBeInTheDocument()
})
