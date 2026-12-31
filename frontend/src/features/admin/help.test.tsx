import { createMemoryHistory } from '@tanstack/react-router'
import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { createQueryClient } from '@/app/queryClient'
import { createAppRouter } from '@/app/router/router'
import type { Permission } from '@/lib/api'
import { makeMe, mockApi, page } from '@/test/api'
import { state as embeddingIndex } from '@/test/embeddingIndex'
import { makeServer } from '@/test/mcp'
import { renderApp } from '@/test/render'

/** Every right of the administration: an owner who also has every derived right. */
const EVERY_RIGHT: Permission[] = [
  'user.manage',
  'group.manage',
  'audit.read',
  'tag.manage',
  'dm.inspect',
  'ai.manage',
  'agent.manage',
  'skill.manage',
  'backup.manage',
  'calendar.manage',
  'board.manage',
  'drive.manage',
  'mail.manage',
  'ai.use',
  'directory.read',
  'space.create',
  'mcp.use',
]
const ID = '00000000-0000-7000-8000-00000000abcd'

/** What the pages that show one thing need: their thing, the rest answers an empty page. */
const ONE_THING: Record<string, unknown> = {
  'GET /api/admin/board-settings': { enabled: true, version: 1 },
  'GET /api/admin/system': {
    version: '1.0.0',
    groups: [
      {
        key: 'general',
        settings: [{ name: 'HERD_PUBLIC_URL', value: null, shown: 'unset', default: true }],
      },
    ],
  },
  'GET /api/admin/assistant': {
    agent_id: null,
    enabled: false,
    name: null,
    instructions: '',
    areas: [{ area: 'wiki', mode: 'ask', modes: ['off', 'read', 'ask', 'write'] }],
    version: 0,
  },
  'GET /api/agents/:id': {
    id: ID,
    name: 'Hilda',
    intro: '',
    kind: 'internal',
    instructions: '',
    connection_id: null,
    model: null,
    responsible_user_id: null,
    responsible_name: null,
    owner_user_id: null,
    status: 'active',
    max_steps: 25,
    max_runtime_seconds: 600,
    level: 1,
    version: 1,
    created_at: '2026-11-13T08:00:00Z',
    updated_at: '2026-11-13T08:00:00Z',
  },
  'GET /api/agents/:id/tools': { agent_id: ID, level: 1, max_level: 3, version: 1, tools: [] },
  'GET /api/agents/:id/skills': { version: 1, skills: [] },
  'GET /api/ai/mcp-servers/:id': makeServer({ id: ID }),
  'GET /api/admin/groups/:id': {
    id: ID,
    name: 'Redaktion',
    description: '',
    is_team: true,
    version: 1,
  },
  'GET /api/ai/embedding-index': embeddingIndex({ generations: [] }),
  'GET /api/admin/demo': {
    enabled: true,
    fresh: true,
    backup_possible: true,
    load: null,
    people: [],
  },
}

/** Every page under `/admin`, read from the router itself (never listed by hand). */
function adminPaths(): string[] {
  const router = createAppRouter(createQueryClient(), createMemoryHistory())
  return Object.keys(router.routesByPath)
    .filter((path) => path.startsWith('/admin'))
    .map((path) => path.replace(/\$\w+/g, ID).replace(/\/$/, '') || '/admin')
    .sort()
}

/** Fields of a page that need no help text, each with its reason. */
const FILTER = 'a filter of the list below: its label says what it narrows, the list shows it'
const NO_HELP_NEEDED: Record<string, string> = {
  '/admin/ai/usage Aufteilen nach': FILTER,
  '/admin/ai/usage Von': FILTER,
  '/admin/ai/usage Bis': FILTER,
  '/admin/skills Name enthält': FILTER,
  '/admin/skills Zustand': FILTER,
  '/admin/skills Wo': FILTER,
}

function described(element: Element): boolean {
  const ids = element.getAttribute('aria-describedby')?.split(/\s+/) ?? []
  return ids.some((id) => (document.getElementById(id)?.textContent ?? '').trim() !== '')
}

function fieldName(element: Element): string {
  const id = element.getAttribute('id')
  const label = id ? document.querySelector(`label[for="${id}"]`)?.textContent : null
  return (label ?? element.getAttribute('aria-label') ?? element.outerHTML.slice(0, 60)).trim()
}

describe('help texts of the administration', () => {
  test.each(adminPaths())('%s has a description and every field its help text', async (path) => {
    mockApi({
      'GET /api/auth/me': makeMe(EVERY_RIGHT),
      ...ONE_THING,
      'GET /api/.*': page([]),
    })
    await renderApp(path)
    const heading = await screen.findByRole('heading', { level: 1 })
    await waitFor(() => expect(document.querySelector('[aria-busy="true"]')).toBeNull())
    const description = heading.parentElement?.querySelector(':scope > p')
    expect(description?.textContent?.trim(), `${path}: page description`).toBeTruthy()
    const main = screen.getByRole('main')
    const fields = main.querySelectorAll(
      '[role="switch"], [role="radiogroup"], input:not([type="hidden"]), select, textarea',
    )
    const missing = Array.from(fields)
      .filter(
        (field) => !field.closest('[role="radiogroup"]') || field.matches('[role="radiogroup"]'),
      )
      .filter((field) => !described(field))
      .map(fieldName)
      .filter((name) => !(`${path} ${name}` in NO_HELP_NEEDED))
    expect(missing, `${path}: fields without a help text`).toEqual([])
  })
})
