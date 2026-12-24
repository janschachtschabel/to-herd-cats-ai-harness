import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, test } from 'vitest'
import type { Permission, Schemas } from '@/lib/api'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import { ordered, percent } from './progress'

type State = Schemas['EmbeddingIndexOut']
type Generation = Schemas['GenerationOut']

const MODEL = 'Snowflake/snowflake-arctic-embed-m-v2.0@95c2741480856aa9666782eb4afe11959938017f'

function generation(overrides: Partial<Generation> = {}): Generation {
  return {
    generation: 1,
    state: 'ready',
    model: MODEL,
    matches: true,
    jobs_total: 120,
    jobs_done: 120,
    jobs_failed: 0,
    created_at: '2026-12-19T08:00:00Z',
    ready_at: '2026-12-19T08:20:00Z',
    ...overrides,
  }
}

function state(overrides: Partial<State> = {}): State {
  return {
    model: MODEL,
    model_present: true,
    model_problem: null,
    semantic: true,
    generations: [generation()],
    ...overrides,
  }
}

const shell = (permissions: Permission[]) => ({
  'GET /api/auth/me': makeMe(permissions),
  'GET /api/spaces': page([]),
})

describe('the semantic index in the AI administration', () => {
  test('without ai.manage: not found, nothing asked', async () => {
    const api = mockApi(shell(['user.manage', 'ai.use']))
    await renderApp('/admin/ai/index')
    expect(await screen.findByRole('heading', { name: 'Seite nicht gefunden' })).toBeInTheDocument()
    expect(api.calls.filter((c) => c.path.startsWith('/api/ai'))).toEqual([])
  })

  test('a generation another model was building does not hold up a new one', async () => {
    const other = generation({ generation: 2, state: 'building', matches: false, ready_at: null })
    mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': state({ generations: [generation(), other] }),
    })
    await renderApp('/admin/ai/index')
    expect(await screen.findByRole('button', { name: 'Neu indexieren' })).toBeEnabled()
  })

  test('shows the model, the ready generation and asks before rebuilding', async () => {
    const building = state({
      generations: [
        generation(),
        generation({ generation: 2, state: 'building', jobs_done: 30, ready_at: null }),
      ],
    })
    let started = false
    const api = mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': () => (started ? building : state()),
      'POST /api/ai/embedding-index': () => {
        started = true
        return { status: 202, body: building }
      },
    })
    await renderApp('/admin/ai/index')
    expect(await screen.findByText('Das Modell liegt auf diesem Server.')).toBeInTheDocument()
    expect(screen.getAllByText(MODEL).length).toBeGreaterThan(0)
    const list = screen.getByRole('list', { name: 'Generationen des Index' })
    expect(within(list).getByRole('heading', { name: /Generation 1 · in Gebrauch/ })).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: 'Neu indexieren' }))
    const dialog = await screen.findByRole('dialog', { name: 'Semantischen Index neu aufbauen?' })
    expect(api.calls.some((c) => c.method === 'POST')).toBe(false)
    await userEvent.click(within(dialog).getByRole('button', { name: 'Neu indexieren' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(api.calls.filter((c) => c.method === 'POST')).toHaveLength(1)
    expect(
      await screen.findByRole('progressbar', { name: 'Fortschritt von Generation 2' }),
    ).toHaveAttribute('value', '25')
    expect(screen.getByText('30 von 120 Quellen (25 %)')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Neu indexieren' })).toBeDisabled()
  })

  test('without the model: says so and offers no rebuild', async () => {
    mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': state({
        model_present: false,
        model_problem: 'search.model_incomplete',
        semantic: false,
        generations: [],
      }),
    })
    await renderApp('/admin/ai/index')
    expect(
      await screen.findByText(
        'Im Verzeichnis des Modells fehlen Dateien: Laden Sie es neu. Bis dahin arbeitet die Suche nur mit Volltext.',
      ),
    ).toBeInTheDocument()
    // Whether an index is ready is no reason here: that line would contradict (MC5-3).
    expect(screen.queryByText(/Noch kein Index dieses Modells/)).not.toBeInTheDocument()
    expect(screen.queryByText(/nutzt den semantischen Index/)).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Neu indexieren' })).toBeDisabled()
  })

  test('a failed rebuild says how many sources failed and may start anew', async () => {
    const failed = generation({
      generation: 2,
      state: 'failed',
      jobs_done: 80,
      jobs_failed: 40,
      ready_at: null,
    })
    mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': state({ generations: [generation(), failed] }),
    })
    await renderApp('/admin/ai/index')
    expect(
      await screen.findByRole('heading', { name: 'Generation 2 · fehlgeschlagen' }),
    ).toBeVisible()
    expect(screen.getByText(/40 von 120 Quellen ließen sich nicht indexieren/)).toBeInTheDocument()
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Neu indexieren' })).toBeEnabled()
  })

  test('sources the index in use could not take in are named with their next try', async () => {
    mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': state({
        generations: [generation({ jobs_done: 119, jobs_failed: 1 })],
      }),
    })
    await renderApp('/admin/ai/index')
    expect(await screen.findByText('119 Quellen beim Aufbau indexiert')).toBeInTheDocument()
    expect(screen.getByText(/^1 Quelle .* stündlich erneut versucht/)).toBeInTheDocument()
  })

  test('a refusal stays in the dialog, worded', async () => {
    mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': state(),
      'POST /api/ai/embedding-index': apiError(409, 'embedding_index.building'),
    })
    await renderApp('/admin/ai/index')
    await userEvent.click(await screen.findByRole('button', { name: 'Neu indexieren' }))
    const dialog = await screen.findByRole('dialog')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Neu indexieren' }))
    expect(
      await within(dialog).findByText(
        'Es wird bereits eine Generation aufgebaut; warten Sie, bis sie fertig ist.',
      ),
    ).toBeInTheDocument()
  })
})

describe('progress', () => {
  test('percent rounds down and an empty ready generation is done', () => {
    expect(percent(generation({ jobs_total: 3, jobs_done: 2, state: 'building' }))).toBe(66)
    expect(percent(generation({ jobs_total: 0, jobs_done: 0 }))).toBe(100)
    expect(percent(generation({ jobs_total: 0, jobs_done: 0, state: 'building' }))).toBe(0)
  })

  test('the ready generation comes first', () => {
    const list = ordered([
      generation({ generation: 3, state: 'building' }),
      generation({ generation: 2 }),
    ])
    expect(list.map((g) => g.generation)).toEqual([2, 3])
  })
})
