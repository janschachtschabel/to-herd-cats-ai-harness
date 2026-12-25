import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

// A file of its own: the page behind the tab must be loaded for the first time here.
test('the second row changes with the page, so no tab is swapped away under a click', async () => {
  mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'directory.read', 'user.manage']),
    'GET /api/spaces': page([]),
  })
  const { user } = await renderApp('/admin/ai')
  await user.click(await screen.findByRole('link', { name: 'Verbrauch und Limits' }))
  const first = await screen.findByRole('link', { name: 'Budgets' })
  await screen.findByRole('heading', { level: 1, name: /Verbrauch/ })
  expect(first).toBeInTheDocument()
})
