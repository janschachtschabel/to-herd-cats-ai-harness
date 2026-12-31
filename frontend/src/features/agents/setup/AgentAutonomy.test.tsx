import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { renderApp } from '@/test/render'

type Agent = Schemas['AgentOut']

const CONNECTION = '00000000-0000-7000-8000-00000000c001'
const ID = '00000000-0000-7000-8000-0000000000a1'
const me = makeMe(['ai.use', 'agent.manage', 'ai.manage', 'skill.manage', 'directory.read'])
const handbook = makeSpace({ id: 'space-1', name: 'Handbuch', my_role: 'admin' })
const sales = makeSpace({ id: 'space-2', name: 'Vertrieb', my_role: 'admin' })
const foreign = makeSpace({ id: 'space-3', name: 'Fremd', my_role: 'viewer' })

function makeAgent(overrides: Partial<Agent> = {}): Agent {
  return {
    id: ID,
    name: 'Hilda',
    intro: 'Hilft beim Handbuch.',
    kind: 'internal',
    autonomous: false,
    instructions: 'Antworte kurz.',
    connection_id: CONNECTION,
    model: 'gpt-6-luna',
    responsible_user_id: '00000000-0000-7000-8000-0000000000b9',
    responsible_name: 'Paul Pfeffer',
    owner_user_id: null,
    status: 'active',
    max_steps: 25,
    max_runtime_seconds: 600,
    reads_open_spaces: true,
    level: 2,
    version: 4,
    created_at: '2026-11-13T08:00:00Z',
    updated_at: '2026-11-13T08:00:00Z',
    ...overrides,
  }
}

function setUp(agent: Agent | (() => Agent), extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': me,
    'GET /api/spaces': page([handbook, sales, foreign]),
    'GET /api/ai/connections': page([
      {
        id: CONNECTION,
        name: 'OpenAI',
        models: ['gpt-6-luna', 'gpt-6-sol'],
        purpose: 'chat',
        enabled: true,
      },
    ]),
    'GET /api/agents/:id': agent,
    'GET /api/agents/:id/tools': { agent_id: ID, level: 2, max_level: 3, version: 4, tools: [] },
    'GET /api/agents/:id/spaces': page([
      {
        id: 'space-1',
        name: 'Handbuch',
        kind: 'team',
        role: 'viewer',
        agent_write_policy: 'propose',
      },
    ]),
    'GET /api/agents/:id/skills': { version: 4, skills: [] },
    'GET /api/agents/:id/automations': page([]),
    'PATCH /api/agents/:id': (call: Call) => ({
      ...(typeof agent === 'function' ? agent() : agent),
      ...(call.body as object),
      version: 5,
    }),
    ...extra,
  })
}

const region = (name: string) => screen.findByRole('region', { name })

/** What lets an agent work by itself (design 2026-12-30): the switch, each space's rule
 *  and its tasks taken from its instructions. */
describe('an agent that works on its own', () => {
  test('the switch says what is still asked, and a low level is pointed out', async () => {
    const api = setUp(makeAgent())
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Selbstständig arbeiten')
    expect(within(section).getByText(/Gefragt wird weiterhin/)).toBeInTheDocument()
    expect(within(section).queryByRole('status')).toBeNull()
    await user.click(within(section).getByRole('checkbox', { name: 'Arbeitet selbstständig' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${ID}`)[0]?.body).toEqual({
        autonomous: true,
        version: 4,
      }),
    )
  })

  test('on level 2 it only proposes: said beside the switch', async () => {
    setUp(makeAgent({ autonomous: true }))
    await renderApp(`/admin/agents/${ID}`)
    const section = await region('Selbstständig arbeiten')
    expect(within(section).getByRole('status')).toHaveTextContent(/Auf Stufe 2/)
  })

  test("a space's rule is changed by who manages it, and only read by others", async () => {
    const member = { kind: 'team', role: 'editor', agent_write_policy: 'propose' }
    const api = setUp(makeAgent(), {
      'GET /api/agents/:id/spaces': page([
        { ...member, id: 'space-1', name: 'Handbuch' },
        { ...member, id: 'space-3', name: 'Fremd' },
      ]),
      'PATCH /api/spaces/:id': { ...handbook, agent_write_policy: 'direct' },
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wissensbereiche')
    const rule = await within(section).findByRole('combobox', { name: 'Agenten in Handbuch' })
    await user.selectOptions(rule, 'schreiben selbst')
    // Agents that write themselves concern everyone in the space: asked first.
    const question = await screen.findByRole('alertdialog', { name: /Agenten in Handbuch selbst/ })
    expect(api.find('PATCH', '/api/spaces/space-1')).toHaveLength(0)
    await user.click(within(question).getByRole('button', { name: 'Selbst schreiben lassen' }))
    await waitFor(() =>
      expect(api.find('PATCH', '/api/spaces/space-1')[0]?.body).toEqual({
        agent_write_policy: 'direct',
        version: handbook.version,
      }),
    )
    expect(within(section).queryByRole('combobox', { name: 'Agenten in Fremd' })).toBeNull()
    expect(within(section).getByText(/Das ändert, wer den Bereich verwaltet/)).toBeInTheDocument()
  })

  test('tasks from its instructions: asked for in my direct message with it', async () => {
    const api = setUp(makeAgent(), {
      'POST /api/dms': { status: 201, body: { id: 'dm-1', kind: 'dm' } },
      'POST /api/conversations/:id/messages': { status: 201, body: {} },
    })
    const { user, router } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wann der Agent aktiv wird')
    await user.click(
      within(section).getByRole('button', { name: 'Aus den Anweisungen einrichten' }),
    )
    await waitFor(() => expect(router.state.location.pathname).toBe('/c/dm-1'))
    expect(api.find('POST', '/api/conversations/dm-1/messages')[0]?.body).toMatchObject({
      body_md: expect.stringContaining('Lies deine Anweisungen'),
      mentions: [],
    })
  })

  test('without instructions there is nothing to set up', async () => {
    setUp(makeAgent({ instructions: ' ' }))
    await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wann der Agent aktiv wird')
    expect(
      within(section).getByRole('button', { name: 'Aus den Anweisungen einrichten' }),
    ).toBeDisabled()
    expect(within(section).getByText(/Schreibe zuerst in die Anweisungen/)).toBeInTheDocument()
  })

  test('a space changed meanwhile is read again, then its rule can be saved', async () => {
    let stored = { ...handbook, agent_write_policy: 'direct' as const }
    const api = setUp(makeAgent(), {
      'GET /api/agents/:id/spaces': page([
        {
          id: 'space-1',
          name: 'Handbuch',
          kind: 'team',
          role: 'editor',
          agent_write_policy: 'direct',
        },
      ]),
      'GET /api/spaces': () => page([stored, sales, foreign]),
      'PATCH /api/spaces/:id': (call: Call) =>
        (call.body as { version: number }).version === stored.version
          ? { ...stored, agent_write_policy: 'propose', version: stored.version + 1 }
          : apiError(409, 'spaces.version_conflict'),
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wissensbereiche')
    const rule = await within(section).findByRole('combobox', { name: 'Agenten in Handbuch' })
    stored = { ...stored, version: handbook.version + 1 }
    await user.selectOptions(rule, 'machen nur Vorschläge')
    await user.click(await within(section).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() => expect(within(section).queryByRole('alert')).toBeNull())
    await user.selectOptions(rule, 'machen nur Vorschläge')
    await waitFor(() => expect(api.find('PATCH', '/api/spaces/space-1')).toHaveLength(2))
    expect(api.find('PATCH', '/api/spaces/space-1')[1]?.body).toMatchObject({
      version: handbook.version + 1,
    })
  })

  test('on level 1 it only reads: said so, not that it proposes', async () => {
    setUp(makeAgent({ level: 1, autonomous: true }))
    await renderApp(`/admin/agents/${ID}`)
    const section = await region('Selbstständig arbeiten')
    expect(within(section).getByRole('status')).toHaveTextContent(/liest der Agent nur/)
  })

  test("someone else's personal agent is not set to work on its own", async () => {
    setUp(makeAgent({ owner_user_id: 'someone-else' }))
    await renderApp(`/admin/agents/${ID}`)
    const section = await region('Selbstständig arbeiten')
    expect(within(section).getByRole('checkbox', { name: 'Arbeitet selbstständig' })).toBeDisabled()
    expect(within(section).getByText(/Nur wem er gehört/)).toBeInTheDocument()
  })

  test('but it may be taken back', async () => {
    setUp(makeAgent({ owner_user_id: 'someone-else', autonomous: true }))
    await renderApp(`/admin/agents/${ID}`)
    const section = await region('Selbstständig arbeiten')
    expect(within(section).getByRole('checkbox', { name: 'Arbeitet selbstständig' })).toBeEnabled()
  })

  test('why its tasks cannot be set up now: paused, or instructions not saved', async () => {
    setUp(makeAgent({ status: 'paused' }))
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wann der Agent aktiv wird')
    const button = within(section).getByRole('button', { name: 'Aus den Anweisungen einrichten' })
    expect(button).toBeDisabled()
    expect(within(section).getByText(/erst, wenn der Agent aktiv ist/)).toBeInTheDocument()
    await user.type(screen.getByRole('textbox', { name: 'Anweisungen' }), ' Montags berichten.')
    expect(button).toBeDisabled()
    expect(within(section).getByText(/Speichere zuerst die Anweisungen/)).toBeInTheDocument()
  })
})
