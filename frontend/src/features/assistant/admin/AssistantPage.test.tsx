import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi } from '@/test/api'
import { renderApp } from '@/test/render'
import type { AssistantSettings } from './queries'

const FOUR = ['off', 'read', 'ask', 'write'] as const
const settings = (overrides: Partial<AssistantSettings> = {}): AssistantSettings => ({
  agent_id: null,
  enabled: true,
  name: null,
  instructions: '',
  areas: [
    { area: 'wiki', mode: 'ask', modes: [...FOUR] },
    { area: 'mail', mode: 'ask', modes: [...FOUR] },
    { area: 'agents', mode: 'write', modes: ['off', 'write'] },
  ],
  version: 0,
  ...overrides,
})
const routes = (given: Record<string, unknown>) =>
  mockApi({
    'GET /api/auth/me': makeMe(['agent.manage']),
    ...given,
  } as Parameters<typeof mockApi>[0])

describe('setting the AI chat up', () => {
  test('it says that the areas need a model with tools, and when one’s own has none', async () => {
    routes({
      'GET /api/auth/me': makeMe(['agent.manage', 'ai.use']),
      'GET /api/admin/assistant': settings({ enabled: true, name: 'KI-Chat', version: 1 }),
      'GET /api/assistant': {
        available: true,
        can_set_up: true,
        has_model: true,
        has_chats: false,
        agent_id: 'agent-chat',
        name: 'KI-Chat',
        areas: [],
        without_tools: true,
      },
    })
    await renderApp('/admin/assistant')
    expect(await screen.findByText(/nur mit einem Modell, das Werkzeuge nutzt/)).toBeVisible()
    expect(await screen.findByText(/Dein eigenes KI-Modell kann keine Werkzeuge/)).toBeVisible()
  })

  test('it is on from the start; the first saving sends every area as shown', async () => {
    const api = routes({
      'GET /api/admin/assistant': settings(),
      'PUT /api/admin/assistant': settings({ enabled: true, name: 'KI-Chat', version: 1 }),
    })
    const { user } = await renderApp('/admin/assistant')
    expect(await screen.findByRole('checkbox', { name: 'KI-Chat einschalten' })).toBeChecked()
    await user.selectOptions(screen.getByLabelText('E-Mail'), 'Aus')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/admin/assistant')[0]?.body).toEqual({
        enabled: true,
        name: 'KI-Chat',
        instructions: '',
        areas: { wiki: 'ask', mail: 'off', agents: 'write' },
        version: 0,
      }),
    )
  })

  test('later only the area changed goes out; one set by hand says so', async () => {
    const stored = settings({ version: 4, enabled: true, name: 'Kati' })
    stored.areas[1]!.mode = null
    const api = routes({
      'GET /api/admin/assistant': stored,
      'PUT /api/admin/assistant': { ...stored, version: 5 },
    })
    const { user } = await renderApp('/admin/assistant')
    const mail = await screen.findByLabelText('E-Mail')
    expect(within(mail).getByRole('option', { selected: true })).toHaveTextContent(
      'Einzeln eingestellt',
    )
    await user.selectOptions(screen.getByLabelText('Wissen und Dateien'), 'Nur lesen')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/admin/assistant')[0]?.body).toMatchObject({
        name: 'Kati',
        areas: { wiki: 'read' },
        version: 4,
      }),
    )
  })

  test('somebody else’s change is named and not overwritten unseen', async () => {
    let stored = settings({ version: 4, enabled: true, name: 'Kati' })
    const api = routes({
      'GET /api/admin/assistant': () => stored,
      'PUT /api/admin/assistant': () => apiError(409, 'assistant.version_conflict'),
    })
    const { user } = await renderApp('/admin/assistant')
    await user.type(await screen.findByLabelText('Hinweise für den Chat'), 'Kurz.')
    stored = { ...stored, name: 'Otto', version: 5 }
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    expect(api.find('PUT', '/api/admin/assistant')[0]?.body).toMatchObject({ version: 4 })
    await user.click(await screen.findByRole('button', { name: /laden/i }))
    await user.click(await screen.findByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/admin/assistant').at(-1)?.body).toMatchObject({
        name: 'Otto',
        instructions: 'Kurz.',
        version: 5,
      }),
    )
  })

  test('its single tools stand folded and without a word about levels', async () => {
    const id = '00000000-0000-7000-8000-0000000000c1'
    const tool = (name: string, level: number, grant: string) => ({
      ...{ name, level, effect: 'write', entry: null, default: grant, effective: grant },
      ...{ external: null, via_mcp: false },
    })
    routes({
      'GET /api/admin/assistant': settings({ agent_id: id, enabled: true, version: 1 }),
      'GET /api/agents/:id': { id, name: 'KI-Chat', kind: 'internal', version: 1, level: 4 },
      'GET /api/agents/:id/skills': { version: 1, skills: [] },
      'GET /api/agents/:id/tools': {
        ...{ agent_id: id, level: 4, max_level: 4, version: 1 },
        tools: [tool('search', 1, 'allow'), tool('send_mail', 4, 'confirm')],
      },
    })
    const { user } = await renderApp('/admin/assistant')
    await user.click(await screen.findByText(/2 von 2 Werkzeugen nutzbar/))
    const table = screen.getByRole('table', { name: 'Werkzeuge des Chats' })
    const choice = within(table).getByRole('combobox', { name: 'Freigabe für E-Mail senden' })
    expect(within(choice).getAllByRole('option')[0]).toHaveTextContent('Standard (Freigabe)')
    expect(screen.queryByText(/Stufe/)).toBeNull()
  })
})
