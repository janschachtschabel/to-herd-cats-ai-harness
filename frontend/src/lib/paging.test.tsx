import { QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { createQueryClient } from '@/app/queryClient'
import { ApiError, type Page } from './api'
import { pagedQuery, usePaged } from './paging'

// Audit 9: one way for every paged list. A further page that fails is not the list's
// failure: what was read stays, also while the list is read again.

type Fetch = (cursor: string | undefined) => Promise<Page<string>>

function List({ fetchPage }: { fetchPage: Fetch }) {
  const list = usePaged(pagedQuery(['list'], fetchPage))
  return (
    <>
      <p>{list.isError || list.error ? 'failed' : list.items.join(' ')}</p>
      <p data-testid="more">{list.moreError ? 'more failed' : 'fine'}</p>
      <button onClick={list.loadMore}>more</button>
    </>
  )
}

function shown(fetchPage: Fetch) {
  const client = createQueryClient()
  client.setDefaultOptions({ queries: { retry: false } })
  render(
    <QueryClientProvider client={client}>
      <List fetchPage={fetchPage} />
    </QueryClientProvider>,
  )
  return client
}

const broken = () => new ApiError('internal', 500)

test('a failed first page is the list’s failure', async () => {
  shown(() => Promise.reject(broken()))
  expect(await screen.findByText('failed')).toBeInTheDocument()
  expect(screen.getByTestId('more')).toHaveTextContent('fine')
})

test('a failed further page leaves the list, also while the list is read again', async () => {
  let hold: Promise<void> | null = null
  let release = () => {}
  const client = shown(async (cursor) => {
    if (cursor) throw broken()
    if (hold) await hold
    return { items: ['one'], next_cursor: 'c-2' }
  })
  await screen.findByText('one')
  act(() => screen.getByRole('button').click())
  expect(await screen.findByText('more failed')).toBeInTheDocument()
  expect(screen.getByText('one')).toBeInTheDocument()

  hold = new Promise((resolve) => (release = resolve))
  const again = client.refetchQueries()
  await waitFor(() => expect(client.isFetching()).toBe(1))
  expect(screen.getByText('one')).toBeInTheDocument()
  release()
  await act(() => again)
  expect(await screen.findByText('fine')).toBeInTheDocument()
  expect(screen.getByText('one')).toBeInTheDocument()
})
