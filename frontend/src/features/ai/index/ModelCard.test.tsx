import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, mockApi } from '@/test/api'
import { GIB, HERE, install, MISSING, shell, state } from '@/test/embeddingIndex'
import { renderApp } from '@/test/render'
import { pollDelay } from './queries'

type State = Schemas['EmbeddingIndexOut']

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
      'POST /api/ai/embedding-index/model/cancel': () => {
        now = missing
        return { body: missing }
      },
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Modell installieren' }))
    const dialog = await screen.findByRole('alertdialog', {
      name: 'Embedding-Modell installieren?',
    })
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
    expect(await screen.findByText(/^Zu wenig freier Arbeitsspeicher\./)).toBeInTheDocument()
    expect(screen.getByText('Arbeitsspeicher: 1,5 GB nötig, 512 MB frei')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Modell installieren' })).toBeDisabled()
  })

  test('what it needs and what the server has is said also when there is enough', async () => {
    await open(state({ ...MISSING, install: install(HERE) }))
    expect(await screen.findByText('Speicherplatz: 512 MB nötig, 20 GB frei')).toBeInTheDocument()
    expect(screen.getByText('Arbeitsspeicher: 1,5 GB nötig, 8 GB frei')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Modell installieren' })).toBeEnabled()
  })

  test('a load that took the app down is said and can be tried again or removed', async () => {
    const here = { offered: true, installed: true, obstacle: 'embedding_model.present' }
    const loading = state({ semantic: false, install: install({ ...here, loading: true }) })
    let now = state({
      semantic: false,
      install: install({ ...here, load_problem: 'search.load_interrupted' }),
    })
    const api = await open(() => now, {
      'POST /api/ai/embedding-index/model/load': () => {
        now = loading
        return { body: loading }
      },
    })
    expect(await screen.findByRole('alert')).toHaveTextContent('unerwartet beendet')
    expect(screen.getByRole('button', { name: 'Modell entfernen' })).toBeEnabled()
    await userEvent.click(screen.getByRole('button', { name: 'Modell noch einmal laden' }))
    expect(await screen.findByText(/^Das Modell wird geladen\./)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Embedding-Modell' })).toHaveFocus()
    expect(api.calls.filter((c) => c.method === 'POST')).toHaveLength(1)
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
    const dialog = await screen.findByRole('alertdialog', { name: 'Embedding-Modell entfernen?' })
    await userEvent.click(within(dialog).getByRole('button', { name: 'Modell entfernen' }))
    await waitFor(() => expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument())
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
    // Installed again: the index of before is ready, the model not loaded yet.
    expect(pollDelay(state({ install: install({ loading: true }) }))).toBe(2_000)
    expect(pollDelay(state({ generations: [] }))).toBe(5_000)
    expect(pollDelay(state(MISSING))).toBe(false)
    const held = install({ load_problem: 'search.memory_low' })
    expect(pollDelay(state({ generations: [], install: held }))).toBe(60_000)
  })

  test('a 409 because somebody else began it answers the question for good', async () => {
    const missing = state({ ...MISSING, install: install(HERE) })
    let now = missing
    await open(() => now, {
      'POST /api/ai/embedding-index/model': () => {
        now = state({ ...MISSING, install: install({ ...HERE, running: true }) })
        return apiError(409, 'embedding_model.running')
      },
      'POST /api/ai/embedding-index/model/cancel': () => {
        now = missing
        return { body: missing }
      },
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Modell installieren' }))
    const dialog = await screen.findByRole('alertdialog')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Modell installieren' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Installation abbrechen' }))
    await waitFor(() => expect(screen.queryByRole('progressbar')).not.toBeInTheDocument())
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument()
  })

  test('the focus goes to the card once its button is gone', async () => {
    const missing = state({ ...MISSING, install: install(HERE) })
    let now = state({ ...MISSING, install: install({ ...HERE, running: true }) })
    await open(() => now, {
      'POST /api/ai/embedding-index/model/cancel': () => {
        now = missing
        return { body: missing }
      },
    })
    await userEvent.click(await screen.findByRole('button', { name: 'Installation abbrechen' }))
    await screen.findByRole('button', { name: 'Modell installieren' })
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Embedding-Modell' })).toHaveFocus(),
    )
  })
})
