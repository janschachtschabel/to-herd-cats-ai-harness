import i18next from 'i18next'
import { describe, expect, test } from 'vitest'
import { keptView } from './kept'

const t = i18next.t

function series(event: Record<string, unknown>, overrides: Record<string, unknown> = {}) {
  return {
    uid: 'u',
    event: {
      start: '2026-11-23T09:00:00',
      seconds: 3600,
      zone: 'Europe/Berlin',
      all_day: false,
      rule: 'FREQ=WEEKLY;BYDAY=MO',
      rdates: [],
      exdates: [],
      status: 'confirmed',
      busy: true,
      title: 'Teamrunde',
      location: 'Raum 4',
      description: null,
      visibility: 'default',
      addresses: [],
      ...event,
    },
    overrides,
  }
}

const row = (view: ReturnType<typeof keptView>, label: string) =>
  view.rows.find((r) => r.label === label)

describe('the kept version in words', () => {
  test('a rule the editor knows is worded, any other is its own rule with its text', () => {
    const weekly = keptView(series({}), 'de', 'Europe/Berlin', t)
    expect(row(weekly, 'Wiederholung')).toEqual({
      label: 'Wiederholung',
      value: 'Wöchentlich am Montag',
    })
    const every = keptView(
      series({ rule: 'FREQ=WEEKLY;INTERVAL=2;BYDAY=MO;COUNT=6' }),
      'de',
      'Europe/Berlin',
      t,
    )
    expect(row(every, 'Wiederholung')?.value).toBe('Alle 2 Wochen am Montag, 6-mal')
    const odd = keptView(series({ rule: 'FREQ=WEEKLY;BYSETPOS=1;BYDAY=MO,TU' }), 'de', 'UTC', t)
    expect(row(odd, 'Wiederholung')).toEqual({
      label: 'Wiederholung',
      value: 'Eigene Regel',
      code: 'FREQ=WEEKLY;BYSETPOS=1;BYDAY=MO,TU',
    })
  })

  test('extra dates and her own answer are named', () => {
    const view = keptView(
      series({ rdates: ['2026-11-26T09:00:00'], own: 'tentative' }),
      'de',
      'Europe/Berlin',
      t,
    )
    expect(row(view, 'Zusätzlich')?.value).toMatch(/26\.11\.2026/)
    expect(row(view, 'Deine Antwort')?.value).toBe('vielleicht')
  })

  test('an occurrence shows only what differs from the series, its time only if moved', () => {
    const view = keptView(
      series(
        {},
        {
          '2026-11-30T09:00:00': {
            at: '2026-11-30T08:00:00+00:00',
            seconds: 3600,
            status: 'confirmed',
            busy: true,
            title: 'Teamrunde',
            location: 'Großer Saal',
            description: null,
            visibility: 'default',
            addresses: [],
          },
          '2026-12-07T09:00:00': {
            at: '2026-12-07T13:00:00+00:00',
            seconds: 3600,
            status: 'cancelled',
            busy: true,
            title: 'Teamrunde',
            location: 'Raum 4',
            description: null,
            visibility: 'default',
            addresses: [],
          },
        },
      ),
      'de',
      'Europe/Berlin',
      t,
    )
    const [same, moved] = view.overrides
    expect(same?.rows).toEqual([{ label: 'Ort', value: 'Großer Saal' }])
    expect(moved?.rows.map((r) => r.label)).toEqual(['Wann', 'Status'])
  })

  test('a multi-day all-day series says how many days each occurrence takes', () => {
    const view = keptView(
      series({ start: '2026-11-23T00:00:00', seconds: 3 * 86400, zone: null, all_day: true }),
      'de',
      'Europe/Berlin',
      t,
    )
    expect(row(view, 'Dauer')?.value).toBe('jeweils 3 Tage')
  })
})

describe('a kept version in a zone this browser does not know (G4-5)', () => {
  test('is still worded, its occurrences read in UTC', () => {
    const view = keptView(
      series(
        { zone: 'Mars/Olympus' },
        {
          '2026-11-30T09:00:00': {
            at: '2026-11-30T09:00:00+00:00',
            seconds: 3600,
            status: 'cancelled',
            busy: true,
            title: 'Teamrunde',
            location: 'Raum 4',
            description: null,
            visibility: 'default',
            addresses: [],
          },
        },
      ),
      'de',
      'Europe/Berlin',
      t,
    )
    expect(row(view, 'Wiederholung')?.value).toBe('Wöchentlich am Montag')
    expect(view.overrides).toHaveLength(1)
  })
})
