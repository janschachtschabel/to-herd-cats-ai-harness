import { screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi } from '@/test/api'
import { HILDA, makeApproval } from '@/test/runs'
import { renderWithRouter } from '@/test/withRouter'
import { ApprovalWords } from './ApprovalWords'

const AGENT = '00000000-0000-7000-8000-0000000000aa'

async function show(summary: string) {
  mockApi({
    'GET /api/auth/me': makeMe(['ai.use']),
    'GET /api/agents/:id/profile': { ...HILDA, id: AGENT },
  })
  const approval = makeApproval({
    tool: 'ask_agent',
    summary,
    args: { agent_id: AGENT, question: 'Leg die Seite an.' },
  })
  await renderWithRouter(<ApprovalWords approval={approval} />)
}

describe('the release of a question to an AI agent in words', () => {
  test('whom it goes to, what is asked, and that the agent then acts by itself', async () => {
    await show(`ask_agent: agent_id=${AGENT}, on_its_own=true`)
    expect(await screen.findByText(`KI-Agent: ${HILDA.name}`)).toBeInTheDocument()
    expect(screen.getByText('Frage: Leg die Seite an.')).toBeInTheDocument()
    expect(screen.getByText(/^Dieser Agent arbeitet selbstständig/)).toBeInTheDocument()
  })

  test('nothing of it for an agent that asks before it acts', async () => {
    await show(`ask_agent: agent_id=${AGENT}`)
    expect(await screen.findByText('Frage: Leg die Seite an.')).toBeInTheDocument()
    expect(screen.queryByText(/arbeitet selbstständig/)).toBeNull()
  })
})
