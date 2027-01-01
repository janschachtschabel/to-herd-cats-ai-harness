import { cleanup } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi } from './api'
import { shellRoutes } from './messaging'
import { leaveRouters, renderApp } from './render'

/** A route still loading when a file's last test ends would reach React once the browser's
 *  `window` is gone, and fail the whole run though every test passed. */
test('a route still loading at the end of a test no longer reaches the page', async () => {
  const routes = shellRoutes(makeMe([]), [makeSpace({ id: 'space-1' })])
  mockApi({ ...routes, 'GET /api/people': apiError(500, 'internal.error') } as Parameters<
    typeof mockApi
  >[0])
  const { router } = await renderApp('/spaces')
  const begun = router.startTransition
  const loading = router.invalidate()
  leaveRouters()
  cleanup()
  vi.stubGlobal('window', undefined)
  try {
    await expect(router.startTransition(() => {}, [])).resolves.toBe(false)
    await loading
    await router.invalidate()
  } finally {
    vi.unstubAllGlobals()
  }
  expect(router.startTransition).not.toBe(begun)
})
