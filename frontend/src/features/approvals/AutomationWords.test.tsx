import { screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi } from '@/test/api'
import { makeConversation } from '@/test/messaging'
import { makeApproval } from '@/test/runs'
import { renderWithRouter } from '@/test/withRouter'
import { ApprovalWords } from './ApprovalWords'

const SPACE = '00000000-0000-7000-8000-000000000001'

async function show(args: Record<string, unknown>, summary = 'create_automation: kind=event') {
  mockApi({
    'GET /api/auth/me': makeMe(['ai.use']),
    'GET /api/spaces/:id': makeSpace({ id: SPACE, name: 'Support' }),
    'GET /api/conversations/:id': makeConversation({ id: 'c-1', name: 'eingang' }),
  })
  const approval = makeApproval({
    tool: 'create_automation',
    summary,
    args: { instruction: 'Beantworte Fragen.', ...args },
  })
  await renderWithRouter(<ApprovalWords approval={approval} />)
}

describe('the release of an automatic task in words', () => {
  test('what it does, what wakes it, where it listens and answers', async () => {
    await show({
      kind: 'event',
      event_type: 'message.posted',
      space_id: SPACE,
      report_to_channel_id: 'c-1',
    })
    expect(await screen.findByText('Auftrag: Beantworte Fragen.')).toBeInTheDocument()
    expect(screen.getByText(/Wann: .*Neue Nachricht in einem Kanal/)).toBeInTheDocument()
    expect(await screen.findByText('Hört mit und antwortet in Kanal: #eingang')).toBeInTheDocument()
    expect(await screen.findByText('Bereich: Support')).toBeInTheDocument()
  })

  test('a schedule reads as in "Meine Aufgaben"', async () => {
    // The call names no zone: the server says which one applies.
    await show(
      { kind: 'recurring', cron: '0 9 * * 1-5', time_zone: null },
      'create_automation: time_zone=Europe/Berlin',
    )
    expect(await screen.findByText(/^Wann: .*09:00/)).toBeInTheDocument()
    expect(screen.getByText('Zeitzone: Europe/Berlin')).toBeInTheDocument()
  })

  test('arguments that do not read are left to the list below', async () => {
    await show({ kind: 'heartbeat', interval_minutes: 'oft' })
    expect(await screen.findByText('Auftrag: Beantworte Fragen.')).toBeInTheDocument()
    expect(screen.queryByText(/^Wann:/)).toBeNull()
  })
})
