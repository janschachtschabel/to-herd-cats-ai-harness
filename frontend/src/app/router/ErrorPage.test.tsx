import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiError, mockApi } from '@/test/api'
import { renderApp } from '@/test/render'
import { renderWithRouter } from '@/test/withRouter'
import { ErrorPage } from './ErrorPage'

describe('the app’s error page (G4-1)', () => {
  afterEach(() => vi.restoreAllMocks())

  it('asks again on „Erneut versuchen“ and opens the page once the server answers', async () => {
    let fails = true
    mockApi({
      'GET /api/auth/me': () => (fails ? apiError(500, 'internal') : null),
    })
    const { user } = await renderApp('/login')
    expect(await screen.findByText('Hier ist etwas schiefgegangen.')).toBeInTheDocument()
    expect(screen.getByText('Auf dem Server ist ein Fehler aufgetreten.')).toBeInTheDocument()
    fails = false
    await user.click(screen.getByRole('button', { name: 'Erneut versuchen' }))
    expect(await screen.findByRole('button', { name: 'Anmelden' })).toBeInTheDocument()
    expect(screen.queryByText('Hier ist etwas schiefgegangen.')).toBeNull()
  })

  it('offers loading the app anew when a page’s code is gone', async () => {
    const reload = vi.fn()
    vi.spyOn(window, 'location', 'get').mockReturnValue({ ...window.location, reload })
    const error = new TypeError('Failed to fetch dynamically imported module: /assets/x.js')
    const { user } = await renderWithRouter(<ErrorPage error={error} reset={() => {}} />)
    expect(screen.getByRole('alert')).toHaveTextContent('Ein Teil der App ließ sich nicht laden.')
    expect(screen.queryByRole('button', { name: 'Erneut versuchen' })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Neu laden' }))
    expect(reload).toHaveBeenCalledOnce()
  })
})
