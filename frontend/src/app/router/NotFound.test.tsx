import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

const NOT_FOUND = 'Seite nicht gefunden'

test('an unknown address keeps the sidebar of who is signed in', async () => {
  mockApi({ 'GET /api/auth/me': makeMe([]), 'GET /api/spaces': page([]) })
  await renderApp('/unbekannt')
  expect(await screen.findByRole('heading', { name: NOT_FOUND })).toBeInTheDocument()
  expect(await screen.findByRole('navigation', { name: 'Hauptnavigation' })).toBeInTheDocument()
  expect(screen.getAllByRole('main')).toHaveLength(1)
})

test('without anyone signed in it stands alone', async () => {
  mockApi({ 'GET /api/auth/me': apiError(401, 'auth.required') })
  await renderApp('/unbekannt')
  expect(await screen.findByRole('heading', { name: NOT_FOUND })).toBeInTheDocument()
  expect(screen.queryByRole('navigation', { name: 'Hauptnavigation' })).toBeNull()
})
