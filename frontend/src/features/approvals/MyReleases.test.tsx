import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page, type Call } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { makeApproval, makeEvent, makeRun } from '@/test/runs'

describe('my releases', () => {
  test('the sidebar counts them; the list shows each card with where it was asked', async () => {
    const one = makeApproval({ id: 'ap-7', run_id: 'run-7' })
    const me = makeMe(['directory.read', 'ai.use'], { id: 'asker' })
    const api = mockApi({
      ...shellRoutes(me),
      'GET /api/approvals': (call: Call) =>
        page(
          call.query.get('state') === 'pending'
            ? [one]
            : [one, makeApproval({ state: 'rejected' })],
        ),
      'GET /api/runs/:id': makeRun({ id: 'run-7', state: 'waiting', stop_reason: null }),
    })
    const { user } = await renderApp('/approvals')
    const nav = await screen.findByRole('link', { name: /Freigaben/ })
    expect(await within(nav).findByText('1 Freigabe wartet')).toBeInTheDocument()
    const list = await screen.findByRole('list', { name: 'Freigaben' })
    expect(within(list).getAllByRole('region', { name: 'Freigabe' })).toHaveLength(1)
    expect(await within(list).findByRole('link', { name: 'HC-7' })).toHaveAttribute(
      'href',
      '/tickets/7',
    )
    await user.selectOptions(screen.getByLabelText('Zustand'), 'Alle')
    await waitFor(() =>
      expect(
        within(screen.getByRole('list', { name: 'Freigaben' })).getAllByRole('region'),
      ).toHaveLength(2),
    )
    expect(api.find('GET', '/api/approvals').some((c) => c.query.get('state') === null)).toBe(true)
  })

  test('nothing waiting reads as such', async () => {
    mockApi({ ...shellRoutes(makeMe(['ai.use'])) })
    await renderApp('/approvals')
    expect(await screen.findByText('Keine offenen Freigaben.')).toBeInTheDocument()
  })

  test("a run's page shows the release card at its waiting call", async () => {
    const one = makeApproval({ id: 'ap-8', run_id: 'run-8', step: 1, call_id: 'c1' })
    mockApi({
      ...shellRoutes(makeMe(['ai.use'], { id: 'asker' })),
      'GET /api/approvals': page([one]),
      'GET /api/runs/:id': makeRun({ id: 'run-8', state: 'waiting', stop_reason: null }),
      'GET /api/runs/:id/events': page([
        makeEvent({
          kind: 'model_call',
          content: { step: 1, tool_calls: [{ id: 'c1', name: 'propose_page_change', args: {} }] },
        }),
      ]),
    })
    await renderApp('/runs/run-8')
    const steps = await screen.findByRole('list', { name: 'Schritte des Laufs' })
    const shown = await within(steps).findByRole('region', { name: 'Freigabe' })
    expect(within(shown).getByRole('button', { name: 'Freigeben' })).toBeInTheDocument()
  })
})
