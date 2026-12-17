import { screen, waitFor } from '@testing-library/react'
import { beforeAll, describe, expect, test } from 'vitest'
import type { Permission } from '@/test/api'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

/** Review rows R10, R11: a space's Drive and mailbox sections say why nothing can be
 *  connected while the switch is off, and who switches it on. */
describe('a space while Drive and mail are switched off', () => {
  beforeAll(async () => {
    await import('@/features/spaces/SpacePage')
  }, 60_000)

  async function open(permissions: Permission[]) {
    const space = makeSpace({ kind: 'team', my_role: 'moderator' })
    mockApi({
      'GET /api/auth/me': makeMe(permissions),
      'GET /api/spaces': page([space]),
      'GET /api/spaces/:id': space,
      'GET /api/spaces/:id/pages/tree': page([]),
      'GET /api/spaces/:id/members': page([]),
      'GET /api/spaces/:id/drive-account': apiError(404, 'drive.account_not_found'),
      'GET /api/spaces/:id/drive-links': page([]),
      'GET /api/mailboxes': page([]),
      'GET /api/spaces/:id/tags': page([]),
      'GET /api/spaces/:id/statuses': page([]),
    })
    await renderApp(`/spaces/${space.id}/settings`)
  }

  test('a moderator reads that the administration switches them on', async () => {
    await open([])
    expect(
      await screen.findByText(/Google Drive ist in dieser Installation ausgeschaltet/),
    ).toHaveTextContent('Einschalten kann die Verwaltung unter Integrationen.')
    expect(
      await screen.findByText(/E-Mail ist in dieser Installation ausgeschaltet/),
    ).toBeInTheDocument()
  })

  test('with the right to switch them on, a link leads there', async () => {
    await open(['drive.manage', 'mail.manage'])
    const name = 'Unter Integrationen einschalten'
    await waitFor(() => expect(screen.getAllByRole('link', { name })).toHaveLength(2))
    expect(screen.getAllByRole('link', { name })[0]).toHaveAttribute('href', '/admin/integrations')
  })

  test('with Drive and mail on, no note', async () => {
    await open(['drive.connect', 'mail.connect'])
    await screen.findByText('Dieser Bereich hat keine Drive-Verbindung.')
    expect(screen.queryByText(/ausgeschaltet/)).not.toBeInTheDocument()
  })
})
