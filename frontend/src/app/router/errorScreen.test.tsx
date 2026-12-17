import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiError, mockApi } from '@/test/api'
import { renderApp } from '@/test/render'

// Review G4-1: no route has an errorComponent and the router no defaultErrorComponent,
// so whatever a `beforeLoad`, a loader, a lazy page's import or a render throws lands
// on TanStack Router's own screen: "Something went wrong!" with "Show Error", English
// only, outside i18n, without the backend's code or a way to try again.
describe('a failure no page catches (G4-1)', () => {
  afterEach(() => vi.restoreAllMocks())

  it('is worded by the app when the session cannot be read', async () => {
    mockApi({ 'GET /api/auth/me': () => apiError(500, 'internal') })
    await renderApp('/spaces')
    expect(screen.queryByText('Something went wrong!')).toBeNull()
    expect(screen.queryByRole('button', { name: /Show Error|Hide Error/ })).toBeNull()
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })

  it('is worded by the app when the server cannot be reached', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    await renderApp('/login')
    expect(screen.queryByText('Something went wrong!')).toBeNull()
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })
})
