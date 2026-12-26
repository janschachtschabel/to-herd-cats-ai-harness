import { expect, test } from 'vitest'
import { typedSince, type SettingsValue } from './settings'

const value = (patch: Partial<SettingsValue> = {}): SettingsValue => ({
  enabled: true,
  name: 'KI-Chat',
  instructions: '',
  areas: { wiki: 'ask', mail: 'ask' },
  ...patch,
})

test('nothing typed since the save: the form follows the saved row again', () => {
  expect(typedSince(value(), value(), value({ name: 'Kati' }))).toBeNull()
})

test('what was typed during the save stays, the rest is the saved row’s', () => {
  const sent = value({ name: 'Kati' })
  const now = value({ name: 'Kati', instructions: 'Kurz', areas: { wiki: 'ask', mail: 'off' } })
  const saved = value({ name: 'Kati', areas: { wiki: 'read', mail: 'ask' } })
  expect(typedSince(sent, now, saved)).toEqual({
    enabled: true,
    name: 'Kati',
    instructions: 'Kurz',
    areas: { wiki: 'read', mail: 'off' },
  })
})
