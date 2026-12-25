import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const space = makeSpace({ id: 's-1', name: 'Team Nord', my_role: 'admin' })

function spaceApi(permissions: Parameters<typeof makeMe>[0] = ['ai.use']) {
  return mockApi({
    ...shellRoutes(makeMe(permissions), [space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([]),
    'GET /api/spaces/:id/proposals': page([]),
    'GET /api/spaces/:id/automations': page([]),
    'GET /api/spaces/:id/members': page([]),
    'GET /api/tags': page([]),
    'GET /api/skills': page([]),
    'GET /api/spaces/:id/epics': page([]),
  })
}

const names = (nav: HTMLElement) =>
  within(nav)
    .getAllByRole('link')
    .map((link) => link.textContent)

describe('the tabs of a space', () => {
  test('are few: tickets and AI hold their views in a row of their own', async () => {
    spaceApi()
    await renderApp('/spaces/s-1')
    const tabs = await screen.findByRole('navigation', { name: 'Ansichten des Bereichs' })
    expect(names(tabs)).toEqual(['Wiki', 'Dateien', 'Vorschläge', 'Tickets', 'Kalender', 'KI'])
  })

  test('the ticket views stand below „Tickets“ while one of them is open', async () => {
    spaceApi()
    await renderApp('/spaces/s-1/epics')
    const views = await screen.findByRole('navigation', { name: 'Tickets' })
    expect(names(views)).toEqual(['Board', 'Epics', 'Sprints', 'Vorrat'])
    expect(within(views).getByRole('link', { name: 'Epics' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    const tabs = screen.getByRole('navigation', { name: 'Ansichten des Bereichs' })
    expect(within(tabs).getByRole('link', { name: 'Tickets' })).toHaveAttribute(
      'aria-current',
      'true',
    )
  })

  test('„KI“ leads to the skills and the automatic tasks', async () => {
    spaceApi()
    const { user } = await renderApp('/spaces/s-1')
    const tabs = await screen.findByRole('navigation', { name: 'Ansichten des Bereichs' })
    await user.click(within(tabs).getByRole('link', { name: 'KI' }))
    const views = await screen.findByRole('navigation', { name: 'KI' })
    expect(names(views)).toEqual(['Skills', 'Automatische Aufgaben'])
  })

  test('members and settings are named as such and stand without the page tree', async () => {
    spaceApi()
    const { user } = await renderApp('/spaces/s-1')
    await user.click(await screen.findByRole('link', { name: 'Mitglieder und Einstellungen' }))
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Mitglieder und Einstellungen' })).toBeVisible(),
    )
    expect(screen.queryByRole('complementary', { name: 'Seiten' })).toBeNull()
  })
})
