import { screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { makeEvent, makeRun } from '@/test/runs'

test('a run that waits for an agent it asked says for whom, and speaks of no release', async () => {
  const run = makeRun({
    id: 'run-1',
    state: 'waiting',
    stop_reason: null,
    asked_agent: 'Recherche',
  })
  mockApi({
    ...shellRoutes(makeMe(['directory.read', 'ai.use'])),
    'GET /api/runs/:id': run,
    'GET /api/runs/:id/events': page([
      makeEvent({
        content: {
          step: 1,
          tool_calls: [{ id: 'a', name: 'ask_agent', args: { agent_id: 'x', question: 'Wie?' } }],
        },
      }),
    ]),
    'GET /api/approvals': page([]),
  })
  await renderApp('/runs/run-1')
  const main = await screen.findByRole('main')
  expect(await within(main).findByText(/KI-Agenten fragen/)).toBeInTheDocument()
  expect(within(main).getByText('Wartet auf die Antwort von Recherche')).toBeInTheDocument()
  expect(within(main).getByText(/Sobald Recherche geantwortet hat/)).toBeInTheDocument()
  expect(within(main).queryByText(/Freigabe|Entscheidung/)).not.toBeInTheDocument()
})
