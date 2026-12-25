import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const fold = () => screen.findByRole('button', { name: 'Kalender und Anzeige' })

function api(calendars: object) {
  mockApi({
    ...shellRoutes(makeMe([]), []),
    'GET /api/calendars': calendars,
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
  })
}

test('on a narrow screen the choice of calendars is folded', async () => {
  api(page([]))
  await renderApp('/calendar?date=2026-11-19')
  expect(await fold()).toHaveAttribute('aria-expanded', 'false')
})

test('a list that could not be read opens the fold: its error is never hidden', async () => {
  api(apiError(400, 'internal'))
  await renderApp('/calendar?date=2026-11-19')
  await screen.findByRole('button', { name: 'Erneut versuchen' })
  expect(await fold()).toHaveAttribute('aria-expanded', 'true')
})
