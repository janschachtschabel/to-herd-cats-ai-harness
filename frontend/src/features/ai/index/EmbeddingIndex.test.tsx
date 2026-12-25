import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, test } from 'vitest'
import type { Permission, Schemas } from '@/lib/api'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import { ordered, percent } from './progress'
import { pollDelay } from './queries'

type State = Schemas['EmbeddingIndexOut']
type Install = Schemas['ModelInstallOut']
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

const GIB = 1024 ** 3

function install(overrides: Partial<Install> = {}): Install {
  return {
    offered: false,
    installed: false,
    running: false,
    bytes_done: 0,
    bytes_total: 300 * 1024 ** 2,
    error: null,
    obstacle: 'embedding_model.not_here',
    load_problem: null,
    disk_needed: 0.5 * GIB,
    disk_free: 20 * GIB,
    memory_needed: 1.5 * GIB,
    memory_free: 8 * GIB,
    ...overrides,
  }
}

const HERE = { offered: true, obstacle: null }
const MISSING = {
  model_present: false,
  model_problem: 'search.model_missing',
  semantic: false,
  generations: [],
}

function state(overrides: Partial<State> = {}): State {
  return {
    model: MODEL,
    model_present: true,
    model_problem: null,
    semantic: true,
    install: install(),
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

describe('installing the model', () => {
  const open = async (now: State | (() => State), more: Parameters<typeof mockApi>[0] = {}) => {
    const api = mockApi({
      ...shell(['ai.manage']),
      'GET /api/ai/embedding-index': now,
      ...more,
    })
    await renderApp('/admin/ai/index')
    return api
  }

  test('asks first, then shows how far it is and can be cancelled', async () => {
    const missing = state({ ...MISSING, install: install(HERE) })
    const running = state({
      ...MISSING,
      install: install({ ...HERE, running: true, bytes_done: 75 * 1024 ** 2 }),
    })
    let now = missing
    const api = await open(() => now, {
      'POST /api/ai/embedding-index/model': () => {
        now = running
        return { status: 202, body: running }
      },
      'DELETE /api/ai/embedding-index/model': () => {
        now = missing
        return { body: missing }
      },
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Modell installieren' }))
    const dialog = await screen.findByRole('dialog', { name: 'Embedding-Modell installieren?' })
    expect(dialog).toHaveTextContent('einmalig 300 MB von huggingface.co')
    expect(api.calls.some((c) => c.method === 'POST')).toBe(false)
    await userEvent.click(within(dialog).getByRole('button', { name: 'Modell installieren' }))
    expect(
      await screen.findByRole('progressbar', { name: 'Fortschritt der Installation des Modells' }),
    ).toHaveAttribute('value', '25')
    expect(screen.getByText('75 MB von 300 MB (25 %)')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Installation abbrechen' }))
    expect(await screen.findByRole('button', { name: 'Modell installieren' })).toBeEnabled()
  })

  test('too little memory: says how much is missing and does not begin', async () => {
    await open(
      state({
        ...MISSING,
        install: install({
          offered: true,
          obstacle: 'embedding_model.memory_low',
          memory_free: 0.5 * GIB,
        }),
      }),
    )
    expect(await screen.findByText(/Gebraucht werden 1,5 GB, frei sind 512 MB/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Modell installieren' })).toBeDisabled()
  })

  test('a failed download is said and can be tried again', async () => {
    const error = 'embedding_model.unreachable'
    await open(state({ ...MISSING, install: install({ ...HERE, error }) }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Der Download von huggingface.co ist fehlgeschlagen.',
    )
    expect(screen.getByRole('button', { name: 'Noch einmal versuchen' })).toBeEnabled()
  })

  test('installed but not loaded for want of memory: says so', async () => {
    await open(
      state({
        semantic: false,
        install: install({
          offered: true,
          installed: true,
          obstacle: 'embedding_model.present',
          load_problem: 'search.memory_low',
        }),
      }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent('gerade nicht in Gebrauch')
    expect(screen.queryByText(/Noch kein Index dieses Modells/)).not.toBeInTheDocument()
  })

  test('removing asks first', async () => {
    const here = install({
      offered: true,
      installed: true,
      obstacle: 'embedding_model.present',
    })
    const api = await open(state({ install: here }), {
      'DELETE /api/ai/embedding-index/model': {
        body: state({ ...MISSING, install: install(HERE) }),
      },
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Modell entfernen' }))
    const dialog = await screen.findByRole('dialog', { name: 'Embedding-Modell entfernen?' })
    await userEvent.click(within(dialog).getByRole('button', { name: 'Modell entfernen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(api.calls.filter((c) => c.method === 'DELETE')).toHaveLength(1)
  })

  test('where the operator puts it there is no button', async () => {
    await open(state(MISSING))
    expect(await screen.findByText(/Wer ihn betreibt, legt es in das Verzeichnis/)).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Modell installieren' })).not.toBeInTheDocument()
  })

  test('the page asks again while something moves', () => {
    expect(pollDelay(state())).toBe(false)
    expect(pollDelay(state({ install: install({ running: true }) }))).toBe(2_000)
    expect(pollDelay(state({ generations: [] }))).toBe(5_000)
    expect(pollDelay(state(MISSING))).toBe(false)
    const held = install({ load_problem: 'search.memory_low' })
    expect(pollDelay(state({ generations: [], install: held }))).toBe(false)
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
