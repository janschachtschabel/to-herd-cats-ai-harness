import { screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Permission } from '@/lib/api'
import { makeMe, mockApi, page } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import { Mailboxes } from './Mailboxes'

function api(permissions: Permission[]) {
  return mockApi({
    'GET /api/auth/me': makeMe(permissions),
    'GET /api/spaces': page([]),
    'GET /api/mailboxes': page([]),
  })
}

test('without mail.connect and with none, a person sees nothing of it', async () => {
  const mocked = api([])
  await renderWithRouter(<Mailboxes />)
  await waitFor(() => expect(mocked.find('GET', '/api/mailboxes')).toHaveLength(1))
  expect(screen.queryByRole('heading')).toBeNull()
})

test('who may switch mail on is told that it is off', async () => {
  api(['mail.manage'])
  await renderWithRouter(<Mailboxes />)
  expect(await screen.findByText(/in dieser Installation ausgeschaltet/)).toBeInTheDocument()
})
