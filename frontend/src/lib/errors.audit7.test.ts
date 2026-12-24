import { describe, expect, test } from 'vitest'
import i18n from './i18n'

/** Codes a person can meet that had no text of their own (audit AU7-8). */
const CODES = [
  'agent.external_invalid',
  'agent.personal_space_missing',
  'ai.connection_secret_required',
  'connector.auth_kind_invalid',
  'connector.secret_invalid',
  'conversation.not_archived',
  'message.too_many_mentions',
]

describe('error texts audit 7 missed', () => {
  test.each(['de', 'en'])('each code is worded in %s', (lng) => {
    expect(CODES.filter((code) => !i18n.exists(`errors.${code}`, { lng }))).toEqual([])
  })
})
