import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

describe('the administration overview', () => {
  test('/admin lists only the pages one may open, each with its sentence', async () => {
    mockApi({
      'GET /api/auth/me': makeMe(['audit.read', 'tag.manage']),
      'GET /api/spaces': page([]),
    })
    const { router, user } = await renderApp('/admin')
    expect(await screen.findByRole('heading', { level: 1, name: 'Verwaltung' })).toBeInTheDocument()
    const main = screen.getByRole('main')
    const links = Array.from(main.querySelectorAll('ul a')).map((a) => a.getAttribute('href'))
    expect(links).toEqual(['/admin/tags', '/admin/audit', '/admin/system'])
    expect(screen.getByText(/Was der Betrieb auf dem Server eingestellt hat/)).toBeInTheDocument()
    expect(screen.queryByText(/Sicherungen anlegen/)).not.toBeInTheDocument()
    mockApi({
      'GET /api/auth/me': makeMe(['audit.read', 'tag.manage']),
      'GET /api/spaces': page([]),
      'GET /api/admin/tags': page([]),
    })
    await user.click(screen.getByRole('link', { name: /Schlagwörter, die überall/ }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/admin/tags'))
  })
})
