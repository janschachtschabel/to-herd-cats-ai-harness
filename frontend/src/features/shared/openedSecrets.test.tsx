import { screen, waitFor } from '@testing-library/react'
import type { ReactElement } from 'react'
import { expect, test } from 'vitest'
import { ProviderDialog } from '@/features/admin/oidc/ProviderDialog'
import { ConnectionDialog } from '@/features/ai/connections/ConnectionDialog'
import { ConnectImap } from '@/features/mail/mailboxes/ConnectImap'
import { useOAuthClients } from '@/features/mcp/connectorQueries'
import { ClientDialog } from '@/features/mcp/connectors/ClientDialog'
import { makeMe, mockApi, page } from '@/test/api'
import { arrives, guarded, Live, noop } from '@/test/liveRow'
import { makeMailbox } from '@/test/mail'
import { makeClient } from '@/test/mcp'
import { connection, provider } from '@/test/openedForms'
import { renderWithRouter } from '@/test/withRouter'

// A secret typed here goes to the address the form shows, never to one somebody else
// set meanwhile: a typed secret takes its address along.

interface Case {
  name: string
  row: { id: string; version: number }
  theirs: object
  form: (row: never) => ReactElement
  sent: object
  path: string
  /** Where the row is read again, when it is not at `path`. */
  list?: string
  useList?: () => unknown
}

const client = makeClient({ id: 'cl-1' })
const box = makeMailbox({ id: 'box-1' })

const cases: Case[] = [
  {
    name: 'AI connection',
    row: connection,
    theirs: { base_url: 'https://other.example/v1' },
    form: (row) => <ConnectionDialog open connection={row} onOpenChange={noop} />,
    sent: { base_url: connection.base_url, secret: { value: 'geheim-1' } },
    path: `/api/ai/connections/${connection.id}`,
  },
  {
    name: 'sign-in provider',
    row: provider,
    theirs: { issuer: 'https://other.example' },
    form: (row) => <ProviderDialog open provider={row} onOpenChange={noop} />,
    sent: { issuer: provider.issuer, client_secret: { value: 'geheim-1' } },
    path: `/api/admin/oidc-providers/${provider.id}`,
  },
  {
    name: 'OAuth app',
    row: client,
    theirs: { token_endpoint: 'https://other.example/token' },
    form: (row) => <ClientDialog open client={row} onOpenChange={noop} />,
    sent: { token_endpoint: client.token_endpoint, client_secret: { value: 'geheim-1' } },
    path: '/api/ai/oauth-clients/cl-1',
    list: '/api/ai/oauth-clients',
    useList: useOAuthClients,
  },
  {
    name: 'mailbox',
    row: box,
    theirs: { imap_host: 'imap.other.example' },
    form: (row) => <ConnectImap mailbox={row} onDone={noop} onCancel={noop} />,
    sent: { imap_host: box.imap_host, password: 'geheim-1' },
    path: '/api/mailboxes/box-1',
    list: '/api/mailboxes',
  },
]

test.each(cases)('$name', async ({ row, theirs, form, sent, path, list, useList }) => {
  const fresh = { ...row, ...theirs, version: 2 }
  const api = mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'mail.connect']),
    [`GET ${list ?? path}`]: list ? page([fresh]) : fresh,
    [`PATCH ${path}`]: guarded(2, { ...fresh, version: 3 }),
  })
  const { user } = await renderWithRouter(
    <Live first={row} form={(r) => form(r as never)} useList={useList} />,
  )
  await screen.findByRole('button', { name: 'Speichern' })
  const typed = document.querySelector('input[type=radio][value=value]')
  if (typed) await user.click(typed)
  await user.type(document.querySelector('input[type=password]')!, 'geheim-1')
  arrives(fresh)
  await user.click(screen.getByRole('button', { name: 'Speichern' }))
  await user.click(await screen.findByRole('button', { name: 'Aktuelle Fassung laden' }))
  await screen.findByText(/^Inzwischen hat jemand anderes geändert/)
  await user.click(screen.getByRole('button', { name: 'Speichern' }))
  await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(2))
  expect(api.find('PATCH', path)[1]!.body).toMatchObject({ ...sent, version: 2 })
})
