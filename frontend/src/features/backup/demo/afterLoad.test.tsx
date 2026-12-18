import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { expect, test, vi } from 'vitest'
import { useReloadAfterLoad } from './afterLoad'

function setUp(state: string | undefined) {
  const queryClient = new QueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries').mockResolvedValue()
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
  const hook = renderHook(({ s }: { s: string | undefined }) => useReloadAfterLoad(s), {
    wrapper,
    initialProps: { s: state },
  })
  return { hook, invalidate }
}

test('a load that ends while the page watches reloads what the page holds', () => {
  // The sidebar's spaces and channels were read before „Team Nord“ existed.
  const { hook, invalidate } = setUp('running')
  hook.rerender({ s: 'running' })
  expect(invalidate).not.toHaveBeenCalled()
  hook.rerender({ s: 'done' })
  expect(invalidate).toHaveBeenCalledTimes(1)
  hook.rerender({ s: 'done' })
  expect(invalidate).toHaveBeenCalledTimes(1)
})

test('a load that had ended before the page opened reloads nothing', () => {
  const { hook, invalidate } = setUp(undefined)
  hook.rerender({ s: 'done' })
  hook.rerender({ s: 'failed' })
  expect(invalidate).not.toHaveBeenCalled()
})

test('a failed load reloads too: what it made until then stays', () => {
  const { hook, invalidate } = setUp('running')
  hook.rerender({ s: 'failed' })
  expect(invalidate).toHaveBeenCalledTimes(1)
})
