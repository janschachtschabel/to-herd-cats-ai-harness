import { beforeEach, describe, expect, it } from 'vitest'
import i18n from './i18n'
import { whenText } from './when'

// Wall times of the browser's zone, whatever the machine's is.
const at = (year: number, month: number, day: number, hour = 12, minute = 0, second = 0) =>
  new Date(year, month - 1, day, hour, minute, second)
const NOW = at(2026, 12, 26, 14, 30).getTime()
const say = (date: Date, locale = 'de') => whenText(date.toISOString(), NOW, locale, i18n.t)

describe('whenText', () => {
  beforeEach(() => i18n.changeLanguage('de'))

  it.each([
    [at(2026, 12, 26, 14, 29, 40), 'gerade eben'],
    [at(2026, 12, 26, 14, 30, 20), 'gerade eben'],
    [at(2026, 12, 26, 14, 25), 'vor 5 Minuten'],
    [at(2026, 12, 26, 9, 5), 'heute, 09:05'],
    [at(2026, 12, 25, 23, 59), 'gestern, 23:59'],
    [at(2026, 12, 24, 14, 5), '24. Dez., 14:05'],
    [at(2025, 12, 24, 14, 5), '24.12.2025, 14:05'],
  ])('says %s as "%s"', (date, text) => {
    expect(say(date)).toBe(text)
  })

  it('never says how long until something', () => {
    expect(say(at(2026, 12, 26, 14, 33))).toBe('heute, 14:33')
    expect(say(at(2027, 1, 2, 8, 0))).toBe('02.01.2027, 08:00')
  })

  it('speaks English', async () => {
    await i18n.changeLanguage('en')
    expect(say(at(2026, 12, 26, 14, 25), 'en')).toBe('5 minutes ago')
    expect(say(at(2026, 12, 25, 9, 5), 'en')).toMatch(/^yesterday, 9:05/)
  })
})
