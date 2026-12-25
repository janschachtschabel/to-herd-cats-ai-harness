import type { Permission, Schemas } from '@/lib/api'
import { makeMe, page } from './api'

/** What the tests of the semantic index's page answer with. */
type State = Schemas['EmbeddingIndexOut']
type Install = Schemas['ModelInstallOut']
type Generation = Schemas['GenerationOut']

export const MODEL =
  'Snowflake/snowflake-arctic-embed-m-v2.0@95c2741480856aa9666782eb4afe11959938017f'

export function generation(overrides: Partial<Generation> = {}): Generation {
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

export const GIB = 1024 ** 3

export function install(overrides: Partial<Install> = {}): Install {
  return {
    offered: false,
    installed: false,
    running: false,
    cancelling: false,
    bytes_done: 0,
    bytes_total: 300 * 1024 ** 2,
    error: null,
    obstacle: 'embedding_model.not_here',
    load_problem: null,
    loading: false,
    disk_needed: 0.5 * GIB,
    disk_free: 20 * GIB,
    memory_needed: 1.5 * GIB,
    memory_free: 8 * GIB,
    ...overrides,
  }
}

export const HERE = { offered: true, obstacle: null }
export const MISSING = {
  model_present: false,
  model_problem: 'search.model_missing',
  semantic: false,
  generations: [],
}

export function state(overrides: Partial<State> = {}): State {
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

export const shell = (permissions: Permission[]) => ({
  'GET /api/auth/me': makeMe(permissions),
  'GET /api/spaces': page([]),
})
