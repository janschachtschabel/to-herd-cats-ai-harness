import { act, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeAutomation } from '@/test/automations'
import { renderApp } from '@/test/render'
import { makeSkill } from '@/test/skills'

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

describe("an agent's page sets everything up", () => {
  test('instructions are saved by themselves, and a conflict keeps the text', async () => {
    const api = setUp(makeAgent(), {
      'PATCH /api/agents/:id': apiError(409, 'agent.version_conflict'),
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Anweisungen')
    const text = within(section).getByLabelText('Anweisungen')
    await user.clear(text)
    await user.type(text, 'Nenne die Quelle.')
    await user.click(within(section).getByRole('button', { name: 'Anweisungen speichern' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${ID}`)[0]?.body).toEqual({
        instructions: 'Nenne die Quelle.',
        version: 4,
      }),
    )
    expect(await within(section).findByText(/inzwischen geändert/)).toBeInTheDocument()
    expect(text).toHaveValue('Nenne die Quelle.')
  })

  test('what is typed while the instructions are being saved is kept, and saved next', async () => {
    let now = makeAgent({ instructions: 'Kurz.' })
    let release = () => {}
    const api = setUp(() => now, {
      'PATCH /api/agents/:id': async (call: Call) => {
        await new Promise<void>((done) => (release = done))
        return (now = { ...now, ...(call.body as object), version: now.version + 1 })
      },
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Anweisungen')
    const text = within(section).getByLabelText('Anweisungen')
    const save = within(section).getByRole('button', { name: 'Anweisungen speichern' })
    await user.type(text, ' Eins.')
    await user.click(save)
    await user.type(text, ' Zwei.')
    await act(async () => release())
    await waitFor(() => expect(save).toBeEnabled())
    expect(text).toHaveValue('Kurz. Eins. Zwei.')
    expect(within(section).queryByText(/inzwischen/)).toBeNull()
    await user.click(save)
    await waitFor(() => expect(api.find('PATCH', `/api/agents/${ID}`)).toHaveLength(2))
    expect(api.find('PATCH', `/api/agents/${ID}`)[1]?.body).toEqual({
      instructions: 'Kurz. Eins. Zwei.',
      version: 5,
    })
    await act(async () => release())
    await waitFor(() => expect(save).toBeDisabled())
    expect(text).toHaveValue('Kurz. Eins. Zwei.')
  })

  test('skills and tasks come before the long list of tools', async () => {
    setUp(makeAgent())
    await renderApp(`/admin/agents/${ID}`)
    const tools = await screen.findByRole('heading', { name: 'Werkzeuge' })
    const tasks = document.getElementById('agent-tasks')!
    expect(tasks.compareDocumentPosition(tools)).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
  })

  test('knowledge areas: open spaces off, a role changed, one taken out, one added', async () => {
    const api = setUp(makeAgent(), {
      'PUT /api/spaces/:id/members': { status: 200, body: {} },
      'DELETE /api/spaces/:id/members/agent/:member': { status: 204 },
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wissensbereiche')
    await user.click(within(section).getByRole('checkbox', { name: 'Alle offenen Bereiche lesen' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${ID}`)[0]?.body).toEqual({
        reads_open_spaces: false,
        version: 4,
      }),
    )
    const role = await within(section).findByRole('combobox', { name: 'Rolle in Handbuch' })
    await user.selectOptions(role, 'liest und schreibt')
    await waitFor(() =>
      expect(api.find('PUT', '/api/spaces/space-1/members')[0]?.body).toEqual({
        member_type: 'agent',
        member_id: ID,
        role: 'editor',
      }),
    )
    const add = within(section).getByRole('combobox', { name: 'Bereich zuordnen' })
    // Offered: spaces whose members she manages and that it is not in yet.
    expect(
      within(add)
        .getAllByRole('option')
        .map((o) => o.textContent),
    ).toEqual(['Bereich wählen …', 'Vertrieb'])
    await user.selectOptions(add, 'Vertrieb')
    await user.click(within(section).getByRole('button', { name: 'Zuordnen' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/spaces/space-2/members')[0]?.body).toEqual({
        member_type: 'agent',
        member_id: ID,
        role: 'viewer',
      }),
    )
    await user.click(within(section).getByRole('button', { name: 'Bereich Handbuch entfernen' }))
    await waitFor(() =>
      expect(api.find('DELETE', `/api/spaces/space-1/members/agent/${ID}`)).toHaveLength(1),
    )
  })

  test('skills adopted from the library are assigned to the agent at once', async () => {
    const adopted = makeSkill({ id: 'skill-7', name: 'write-spec' })
    const api = setUp(makeAgent(), {
      'GET /api/skill-library': page([
        {
          name: 'write-spec',
          category: 'product',
          title: { de: 'Spezifikation schreiben', en: 'Write a specification' },
          summary: { de: 'Schreibt sie.', en: 'Writes it.' },
          description: 'Write a spec.',
          state: 'available',
          skill_id: null,
          skill_version: null,
          skill_language: null,
        },
      ]),
      'POST /api/skill-library/adopt': {
        adopted: [{ name: adopted.name, skill_id: adopted.id }],
        skipped: [],
      },
      'PUT /api/agents/:id/skills': { version: 5, skills: [{ ...adopted, available: true }] },
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Skills')
    await user.click(within(section).getByRole('button', { name: 'Aus Bibliothek …' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(
      await within(dialog).findByRole('checkbox', { name: /Spezifikation schreiben/ }),
    )
    await user.click(within(dialog).getByRole('button', { name: /übernehmen/ }))
    await waitFor(() =>
      expect(api.find('PUT', `/api/agents/${ID}/skills`)[0]?.body).toEqual({
        skill_ids: ['skill-7'],
        version: 4,
      }),
    )
  })

  test('its tasks: listed, made for this very agent, with the way to all of mine', async () => {
    setUp(makeAgent(), {
      'GET /api/agents/:id/automations': page([makeAutomation({ instruction: 'Wochenbericht' })]),
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Wann der Agent aktiv wird')
    expect(await within(section).findByText('Wochenbericht')).toBeInTheDocument()
    expect(
      within(section).getByRole('link', { name: 'Zu „Automatische Aufgaben“' }),
    ).toHaveAttribute('href', '/automations')
    await user.click(within(section).getByRole('button', { name: 'Neue automatische Aufgabe' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByRole('combobox', { name: 'Agent' })).toHaveValue('Hilda')
  })

  test('a draft takes on no tasks; the overview activates it and links what is missing', async () => {
    const api = setUp(makeAgent({ status: 'draft', instructions: '', reads_open_spaces: false }), {
      'GET /api/agents/:id/spaces': page([]),
    })
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const tasks = await region('Wann der Agent aktiv wird')
    expect(within(tasks).getByRole('button', { name: 'Neue automatische Aufgabe' })).toBeDisabled()
    const overview = await region('Stand der Einrichtung')
    expect(within(overview).getByRole('link', { name: 'Es fehlen Anweisungen.' })).toHaveAttribute(
      'href',
      '#agent-instructions',
    )
    expect(
      await within(overview).findByRole('link', { name: /noch keinen Wissensbereich/ }),
    ).toHaveAttribute('href', '#agent-spaces')
    await user.click(within(overview).getByRole('button', { name: 'Aktivieren' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${ID}`)[0]?.body).toEqual({
        status: 'active',
        version: 4,
      }),
    )
  })

  test('model and limits: the responsible person by name; connection and model go together', async () => {
    const api = setUp(makeAgent())
    const { user } = await renderApp(`/admin/agents/${ID}`)
    const section = await region('Modell und Grenzen')
    // The name comes with the agent: no people list (whose first page may not hold it).
    expect(await within(section).findByDisplayValue('Paul Pfeffer')).toBeInTheDocument()
    await within(section).findByRole('option', { name: 'gpt-6-sol' })
    await user.selectOptions(within(section).getByLabelText('Modell'), 'gpt-6-sol')
    await user.click(within(section).getByRole('button', { name: 'Modell und Grenzen speichern' }))
    await waitFor(() =>
      expect(api.find('PATCH', `/api/agents/${ID}`)[0]?.body).toEqual({
        connection_id: CONNECTION,
        model: 'gpt-6-sol',
        version: 4,
      }),
    )
  })

  test('a personal agent answers its owner alone, in the space called "Mein Bereich"', async () => {
    const mine = makeSpace({
      id: 'space-9',
      name: 'Mia',
      kind: 'personal',
      owner_user_id: me.user.id,
    })
    const held = { id: mine.id, name: 'Mia', kind: 'personal', role: 'editor' }
    setUp(makeAgent({ owner_user_id: me.user.id }), {
      'GET /api/spaces': page([mine]),
      'GET /api/automations': page([]),
      'GET /api/agents/:id/spaces': page([{ ...held, agent_write_policy: 'propose' }]),
    })
    await renderApp(`/my-agents/${ID}`)
    const tasks = await region('Wann der Agent aktiv wird')
    expect(within(tasks).getByText(/^Er antwortet nur dir/)).toBeInTheDocument()
    expect(within(tasks).queryByText(/wenn ihn jemand anschreibt/)).not.toBeInTheDocument()
    const main = screen.getByRole('main')
    expect(await within(main).findByRole('link', { name: 'Mein Bereich' })).toBeInTheDocument()
    expect(within(main).queryByRole('link', { name: 'Mia' })).not.toBeInTheDocument()
  })
})
