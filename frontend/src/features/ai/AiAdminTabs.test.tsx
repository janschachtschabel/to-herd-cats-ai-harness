import { screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const names = (nav: HTMLElement) =>
  within(nav)
    .getAllByRole('link')
    .map((link) => link.textContent)

test('the AI administration has three groups, the open one with its pages below', async () => {
  mockApi({
    ...shellRoutes(makeMe(['ai.manage']), []),
    'GET /api/ai/mcp-servers': page([]),
    'GET /api/ai/connections': page([]),
  })
  const { user } = await renderApp('/admin/ai/mcp-servers')
  const groups = await screen.findByRole('navigation', { name: 'KI-Verwaltung' })
  expect(names(groups)).toEqual(['Modelle', 'Verbrauch und Limits', 'Externe Werkzeuge (MCP)'])
  expect(within(groups).getByRole('link', { name: 'Externe Werkzeuge (MCP)' })).toHaveAttribute(
    'aria-current',
    'true',
  )
  const pages = screen.getByRole('navigation', { name: 'Externe Werkzeuge (MCP)' })
  expect(names(pages)).toEqual(['MCP-Zugang', 'MCP-Server', 'Konnektoren', 'Katalog'])

  await user.click(within(groups).getByRole('link', { name: 'Modelle' }))
  const models = await screen.findByRole('navigation', { name: 'Modelle' })
  expect(names(models)).toEqual(['Verbindungen', 'Zuordnung', 'Semantischer Index'])
})
