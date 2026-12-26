import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi } from '@/test/api'
import { renderApp } from '@/test/render'
import type { AssistantSettings } from './queries'

const FOUR = ['off', 'read', 'ask', 'write'] as const
const settings = (overrides: Partial<AssistantSettings> = {}): AssistantSettings => ({
  agent_id: null,
  enabled: false,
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

  test('the first saving sends every area as shown', async () => {
    const api = routes({
      'GET /api/admin/assistant': settings(),
      'PUT /api/admin/assistant': settings({ enabled: true, name: 'KI-Chat', version: 1 }),
    })
    const { user } = await renderApp('/admin/assistant')
    await user.click(await screen.findByRole('checkbox', { name: 'KI-Chat einschalten' }))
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
})
