import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { apiError, mockApi } from '@/test/api'
import { renderApp } from '@/test/render'
import index from '../../index.html?raw'
import de from './de/common.json'
import en from './en/common.json'

const NAME = 'To Herd Cats'

test('the app goes by its full name in both languages', () => {
  expect([de.app.name, en.app.name]).toEqual([NAME, NAME])
})

test('the page that loads the app already bears the name', () => {
  expect(index).toContain(`<title>${NAME}</title>`)
})

test('the sign-in names the app', async () => {
  mockApi({ 'GET /api/auth/me': apiError(401, 'auth.required') })
  await renderApp('/login')
  expect(await screen.findByText(NAME)).toBeInTheDocument()
})
