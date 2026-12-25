import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import type { Schemas } from '@/lib/api'
import { makeMe, mockApi, page } from '@/test/api'
import { makeMessage, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { makeEvent, makeRun } from '@/test/runs'
import { renderWithRouter } from '@/test/withRouter'
import { stopText } from './display'
import { RunStoppedNotice } from './RunStoppedNotice'

const t = i18n.t.bind(i18n)

function notice(reason: string, stop_detail: Schemas['Fault'] | null) {
  return makeMessage({
    kind: 'system',
    author: null,
    body_md: '',
    system: {
      key: 'run.stopped',
      actor: { id: 'a1', name: 'Hilda', type: 'agent' },
      number: null,
      old: null,
      new: { value: reason, name: null },
      stop_detail,
    },
  })
}

describe('a run stopped by a failed model call', () => {
  test('says what went wrong and who puts it right, in German and English', async () => {
    expect(stopText(t, 'error', 'tools_refused')).toMatch(/kann nicht mit Werkzeugen arbeiten/)
    expect(stopText(t, 'provider_refused', 'unauthorized')).toMatch(/nimmt den Schlüssel/)
    await i18n.changeLanguage('en')
    expect(stopText(t, 'error', 'effort_refused')).toMatch(
      /does not work with tools at this reasoning effort/,
    )
  })

  test('keeps the general sentence for a detail it does not know, or of another reason', () => {
    expect(stopText(t, 'error', 'RuntimeError')).toBe(stopText(t, 'error'))
    expect(stopText(t, 'budget', 'timeout')).toBe(stopText(t, 'budget'))
  })

  test('the notice leads administrators of AI to the connections, nobody else', async () => {
    mockApi({ 'GET /api/auth/me': makeMe(['ai.use', 'ai.manage']) })
    const first = await renderWithRouter(
      <RunStoppedNotice message={notice('provider_refused', 'unauthorized')} />,
    )
    expect(screen.getByText(/nimmt den Schlüssel der KI-Verbindung nicht an/)).toBeInTheDocument()
    expect(await screen.findByRole('link', { name: 'KI-Verbindungen öffnen' })).toHaveAttribute(
      'href',
      '/admin/ai',
    )
    first.unmount()

    mockApi({ 'GET /api/auth/me': makeMe(['ai.use']) })
    const { queryClient } = await renderWithRouter(
      <RunStoppedNotice message={notice('error', 'tools_refused')} />,
    )
    expect(screen.getByText(/kann nicht mit Werkzeugen arbeiten/)).toBeInTheDocument()
    await waitFor(() => expect(queryClient.isFetching()).toBe(0))
    expect(screen.queryByRole('link')).not.toBeInTheDocument()
  })

  test('the run page words it too', async () => {
    const me = makeMe(['directory.read', 'ai.use'])
    const run = makeRun({ stop_reason: 'error' })
    mockApi({
      ...shellRoutes(me),
      'GET /api/runs/:id': run,
      'GET /api/runs/:id/events': page([
        makeEvent({ kind: 'stop', seq: 0, content: { reason: 'error', detail: 'timeout' } }),
      ]),
    })
    await renderApp(`/runs/${run.id}`)
    expect(await screen.findByText(/hat nicht rechtzeitig geantwortet/)).toBeInTheDocument()
  })
})
