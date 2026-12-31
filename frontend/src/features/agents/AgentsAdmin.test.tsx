import { cleanup, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, makeUser, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

type Agent = Schemas['AgentOut']

const CONNECTION = {
  id: '00000000-0000-7000-8000-00000000c001',
  name: 'Stub',
  kind: 'local',
  base_url: 'http://127.0.0.1:8099/v1',
  secret: { set: false, kind: null },
  models: ['gpt-6-luna', 'gpt-6-luna-mini'],
  param_family: 'max_tokens',
  extra_body: {},
  supports_tools: true,
  data_location: 'local',
  max_concurrency: 4,
  requests_per_minute: 60,
  purpose: 'chat',
  enabled: true,
  prices: {},
  streaming: true,
  version: 1,
  created_at: '2026-11-13T08:00:00Z',
  updated_at: '2026-11-13T08:00:00Z',
} satisfies Schemas['ConnectionOut']

const ID = '00000000-0000-7000-8000-0000000000a1'
const me = makeMe(['ai.manage', 'agent.manage', 'directory.read', 'user.manage'])

function makeAgent(overrides: Partial<Agent> = {}): Agent {
  return {
    id: ID,
    name: 'Hilda',
    intro: 'Hilft beim Handbuch.',
    kind: 'internal',
    autonomous: false,
    instructions: 'Antworte kurz.',
    connection_id: CONNECTION.id,
    model: 'gpt-6-luna',
    responsible_user_id: me.user.id,
    responsible_name: 'Mia Muster',
    owner_user_id: null,
    status: 'active',
    max_steps: 25,
    max_runtime_seconds: 600,
    reads_open_spaces: true,
    level: 2,
    version: 2,
    created_at: '2026-11-13T08:00:00Z',
    updated_at: '2026-11-13T08:00:00Z',
    ...overrides,
  }
}

describe('agents administration', () => {
  test('an admin creates an agent with name, description and status, then sets it up on its page', async () => {
    const api = mockApi({
      'GET /api/auth/me': me,
      'GET /api/spaces': page([]),
      'GET /api/ai/connections': page([CONNECTION]),
      'GET /api/agents': page([]),
      'GET /api/agents/:id': makeAgent({ status: 'draft', instructions: '' }),
      'GET /api/agents/:id/spaces': page([]),
      'GET /api/agents/:id/skills': { version: 1, skills: [] },
      'GET /api/agents/:id/tools': {
        agent_id: 'a',
        level: 2,
        max_level: 3,
        version: 1,
        tools: [],
      },
      'POST /api/agents': { status: 201, body: makeAgent({ status: 'draft' }) },
    })
    const { user, router } = await renderApp('/admin/agents')
    expect(await screen.findByText('Noch keine Agenten.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Agent anlegen' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).queryByLabelText('Anweisungen')).not.toBeInTheDocument()
    await user.type(within(dialog).getByLabelText('Name'), 'Hilda')
    await user.type(within(dialog).getByLabelText('Beschreibung'), 'Hilft beim Handbuch.')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe(`/admin/agents/${ID}`))
    expect(api.find('POST', '/api/agents')[0]?.body).toEqual({
      name: 'Hilda',
      intro: 'Hilft beim Handbuch.',
      status: 'draft',
      connection_id: CONNECTION.id,
      model: 'gpt-6-luna',
      responsible_user_id: me.user.id,
    })
    expect(await screen.findByRole('link', { name: 'Es fehlen Anweisungen.' })).toBeInTheDocument()
  })

  test('the lists of agents say that tasks make them work by themselves, with the way there', async () => {
    const user = makeMe(['ai.use', 'agent.manage', 'ai.manage', 'agent.create_personal'])
    for (const path of ['/admin/agents', '/my-agents']) {
      mockApi({
        'GET /api/auth/me': user,
        'GET /api/spaces': page([]),
        'GET /api/ai/connections': page([CONNECTION]),
        'GET /api/agents': page([]),
      })
      await renderApp(path)
      expect(await screen.findByText(/durch Aufgaben aktiv/)).toBeInTheDocument()
      expect(screen.getByRole('link', { name: 'Zu „Automatische Aufgaben“' })).toHaveAttribute(
        'href',
        '/automations',
      )
      cleanup()
    }
  })

  test('pausing sends the version; deleting one that talked explains to pause instead', async () => {
    const agent = makeAgent()
    const api = mockApi({
      'GET /api/auth/me': me,
      'GET /api/spaces': page([]),
      'GET /api/ai/connections': page([CONNECTION]),
      'GET /api/agents': page([agent]),
      'GET /api/admin/users': page([makeUser({ id: me.user.id, name: 'Mia Muster' })]),
      'PATCH /api/agents/:id': { ...agent, status: 'paused', version: 3 },
      'DELETE /api/agents/:id': apiError(409, 'agent.in_use'),
    })
    const { user } = await renderApp('/admin/agents')
    const card = await screen.findByRole('article', { name: 'Hilda' })
    expect(
      within(card).getByText('Modell gpt-6-luna über Stub · höchstens 25 Schritte, 600 s'),
    ).toBeInTheDocument()
    await user.click(within(card).getByRole('button', { name: 'Pausieren' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${agent.id}`)[0]?.body).toEqual({
        status: 'paused',
        version: 2,
      }),
    )
    await user.click(within(card).getByRole('button', { name: 'Agent Hilda löschen' }))
    const confirm = await screen.findByRole('alertdialog')
    await user.click(within(confirm).getByRole('button', { name: 'Löschen' }))
    expect(await within(confirm).findByText(/Pausiere ihn stattdessen/)).toBeInTheDocument()
  })

  test('editing the basics sends only what changed, at the version of the agent', async () => {
    const agent = makeAgent()
    const api = mockApi({
      'GET /api/auth/me': me,
      'GET /api/spaces': page([]),
      'GET /api/ai/connections': page([CONNECTION]),
      'GET /api/agents': page([agent]),
      'GET /api/agents/:id': agent,
      'GET /api/agents/:id/tools': {
        agent_id: agent.id,
        level: agent.level,
        max_level: 3,
        version: agent.version,
        tools: [],
      },
      'GET /api/agents/:id/spaces': page([]),
      'GET /api/agents/:id/skills': { version: agent.version, skills: [] },
      'GET /api/agents/:id/automations': page([]),
      'GET /api/admin/users': page([makeUser({ id: me.user.id, name: 'Mia Muster' })]),
      'PATCH /api/agents/:id': (call) => ({ ...agent, ...(call.body as object), version: 3 }),
    })
    const { user } = await renderApp('/admin/agents')
    const card = await screen.findByRole('article', { name: 'Hilda' })
    expect(within(card).queryByRole('button', { name: 'Bearbeiten' })).toBeNull()
    await user.click(within(card).getByRole('link', { name: 'Einrichten' }))
    await user.click(await screen.findByRole('button', { name: 'Name und Status' }))
    const dialog = await screen.findByRole('dialog')
    await user.clear(within(dialog).getByLabelText('Name'))
    await user.type(within(dialog).getByLabelText('Name'), 'Hilde')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${agent.id}`)[0]?.body).toEqual({
        name: 'Hilde',
        version: 2,
      }),
    )
  })
})
