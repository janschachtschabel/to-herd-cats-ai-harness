import i18next from 'i18next'
import { describe, expect, test } from 'vitest'
import type { EventProposal } from './queries'
import { proposalRule } from './words'

const proposal = (time_zone: string | null) =>
  ({
    all_day: false,
    starts_at: '2026-11-19T13:00:00Z',
    ends_at: '2026-11-19T14:00:00Z',
    first_day: null,
    last_day: null,
    time_zone,
    rrule: 'FREQ=WEEKLY;BYDAY=TH',
  }) as EventProposal

describe('a proposal’s rule in words', () => {
  test('is worded in a zone this browser does not know too (G4-5)', () => {
    expect(proposalRule(proposal('Mars/Olympus'), 'de', i18next.t)).toBe(
      proposalRule(proposal(Intl.DateTimeFormat().resolvedOptions().timeZone), 'de', i18next.t),
    )
  })
})
