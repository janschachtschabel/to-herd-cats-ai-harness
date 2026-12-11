import { describe, expect, test } from 'vitest'
import {
  type Anchor,
  defaultRecurrence,
  monthlyChoices,
  parseRecurrence,
  type Recurrence,
  ruleChanged,
  writeRecurrence,
} from './rrule'

// Thursday, 19 November 2026 at 10:00 in Berlin: the 3rd Thursday of its month.
const thursday: Anchor = { day: '2026-11-19', allDay: false, zone: 'Europe/Berlin' }
// Thursday, 26 November 2026: the 4th and the last Thursday.
const lastThursday: Anchor = { day: '2026-11-26', allDay: false, zone: 'Europe/Berlin' }
const allDay: Anchor = { day: '2026-11-19', allDay: true, zone: 'UTC' }

const form = (patch: Partial<Recurrence>, anchor = thursday): Recurrence => ({
  ...defaultRecurrence('daily', anchor),
  ...patch,
})

describe('the series editor’s rule (form ↔ RRULE)', () => {
  test('no repetition is no rule', () => {
    expect(writeRecurrence(defaultRecurrence('none', thursday), thursday)).toBeNull()
    expect(parseRecurrence(null, [], thursday).kind).toBe('none')
  })

  test('daily, every other day', () => {
    const daily = form({ kind: 'daily', interval: 2 })
    expect(writeRecurrence(daily, thursday)).toBe('FREQ=DAILY;INTERVAL=2')
    expect(parseRecurrence('FREQ=DAILY;INTERVAL=2', [], thursday)).toMatchObject({
      kind: 'daily',
      interval: 2,
      end: 'never',
    })
  })

  test('weekly on chosen days, written in the week’s order', () => {
    const weekly = form({ kind: 'weekly', weekdays: ['FR', 'MO', 'TH'] })
    expect(writeRecurrence(weekly, thursday)).toBe('FREQ=WEEKLY;BYDAY=MO,TH,FR')
    expect(parseRecurrence('FREQ=WEEKLY;BYDAY=MO,TH,FR', [], thursday)).toMatchObject({
      kind: 'weekly',
      weekdays: ['MO', 'TH', 'FR'],
    })
    // Without BYDAY a weekly rule repeats on the start's weekday.
    expect(parseRecurrence('FREQ=WEEKLY', [], thursday).weekdays).toEqual(['TH'])
    expect(defaultRecurrence('weekly', thursday).weekdays).toEqual(['TH'])
  })

  test('monthly on the start’s day of the month', () => {
    const monthly = form({ kind: 'monthly', monthly: 'day' })
    expect(writeRecurrence(monthly, thursday)).toBe('FREQ=MONTHLY;BYMONTHDAY=19')
    expect(parseRecurrence('FREQ=MONTHLY;BYMONTHDAY=19', [], thursday)).toMatchObject({
      kind: 'monthly',
      monthly: 'day',
    })
    expect(parseRecurrence('FREQ=MONTHLY', [], thursday).monthly).toBe('day')
  })

  test('monthly on the start’s n-th or last weekday', () => {
    expect(writeRecurrence(form({ kind: 'monthly', monthly: 'weekday' }), thursday)).toBe(
      'FREQ=MONTHLY;BYDAY=3TH',
    )
    expect(parseRecurrence('FREQ=MONTHLY;BYDAY=3TH', [], thursday).monthly).toBe('weekday')
    expect(
      writeRecurrence(form({ kind: 'monthly', monthly: 'last' }, lastThursday), lastThursday),
    ).toBe('FREQ=MONTHLY;BYDAY=-1TH')
    expect(parseRecurrence('FREQ=MONTHLY;BYDAY=-1TH', [], lastThursday).monthly).toBe('last')
    // „The last“ is offered only in a month's last seven days.
    expect(monthlyChoices(thursday)).toEqual(['day', 'weekday'])
    expect(monthlyChoices(lastThursday)).toEqual(['day', 'weekday', 'last'])
  })

  test('a fifth weekday is written as the last, so the rule keeps every month (RC11-1)', () => {
    // Tuesday, 29 December 2026: the 5th and last Tuesday.
    const fifth: Anchor = { day: '2026-12-29', allDay: false, zone: 'Europe/Berlin' }
    expect(monthlyChoices(fifth)).toEqual(['day', 'last'])
    expect(writeRecurrence(form({ kind: 'monthly', monthly: 'weekday' }, fifth), fifth)).toBe(
      'FREQ=MONTHLY;BYDAY=-1TU',
    )
    expect(parseRecurrence('FREQ=MONTHLY;BYDAY=-1TU', [], fifth).monthly).toBe('last')
    // a rule on the fifth weekday alone skips months: the form shows it as custom
    expect(parseRecurrence('FREQ=MONTHLY;BYDAY=5TU', [], fifth).kind).toBe('custom')
  })

  test('„the last“ chosen in a month’s last week becomes the n-th once the start leaves it', () => {
    const last = form({ kind: 'monthly', monthly: 'last' }, lastThursday)
    // Moved to Thursday 19 November (the 3rd): „the last“ is no longer offered.
    expect(writeRecurrence(last, thursday)).toBe('FREQ=MONTHLY;BYDAY=3TH')
  })

  test('yearly', () => {
    expect(writeRecurrence(form({ kind: 'yearly' }), thursday)).toBe('FREQ=YEARLY')
    expect(parseRecurrence('FREQ=YEARLY;INTERVAL=2', [], thursday)).toMatchObject({
      kind: 'yearly',
      interval: 2,
    })
  })

  test('ends after a number of times', () => {
    const counted = form({ kind: 'daily', end: 'count', count: 10 })
    expect(writeRecurrence(counted, thursday)).toBe('FREQ=DAILY;COUNT=10')
    expect(parseRecurrence('FREQ=DAILY;COUNT=10', [], thursday)).toMatchObject({
      end: 'count',
      count: 10,
    })
  })

  test('ends on a day: the end of that day in the event’s zone, in UTC', () => {
    const until = form({ kind: 'weekly', weekdays: ['TH'], end: 'until', until: '2026-12-31' })
    // 31 December 23:59:59 in Berlin (UTC+1) is 22:59:59 UTC.
    expect(writeRecurrence(until, thursday)).toBe('FREQ=WEEKLY;UNTIL=20261231T225959Z;BYDAY=TH')
    expect(
      parseRecurrence('FREQ=WEEKLY;UNTIL=20261231T225959Z;BYDAY=TH', [], thursday),
    ).toMatchObject({ end: 'until', until: '2026-12-31' })
  })

  test('an all-day series ends on a date', () => {
    const until = form({ kind: 'daily', end: 'until', until: '2026-12-31' }, allDay)
    expect(writeRecurrence(until, allDay)).toBe('FREQ=DAILY;UNTIL=20261231')
    expect(parseRecurrence('FREQ=DAILY;UNTIL=20261231', [], allDay)).toMatchObject({
      end: 'until',
      until: '2026-12-31',
    })
  })

  test('what the form writes reads back as the same rule', () => {
    const rules = [
      'FREQ=DAILY',
      'FREQ=DAILY;COUNT=5;INTERVAL=3',
      'FREQ=WEEKLY;INTERVAL=2;BYDAY=TU,TH',
      'FREQ=MONTHLY;BYMONTHDAY=19',
      'FREQ=MONTHLY;BYDAY=3TH',
      'FREQ=YEARLY;UNTIL=20301118T225959Z',
    ]
    for (const rule of rules) {
      expect(writeRecurrence(parseRecurrence(rule, [], thursday), thursday)).toBe(rule)
    }
  })

  test.each([
    ['FREQ=MONTHLY;BYDAY=MO,TU;BYSETPOS=-1'],
    ['FREQ=WEEKLY;BYDAY=MO;WKST=SU'],
    ['FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=29'],
    ['FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR'],
    ['FREQ=MONTHLY;BYMONTHDAY=1,15'],
    // Not the start's day or weekday: the form could not show it.
    ['FREQ=MONTHLY;BYMONTHDAY=3'],
    ['FREQ=MONTHLY;BYDAY=2TH'],
    ['FREQ=WEEKLY;BYDAY=1MO'],
    ['FREQ=SECONDLY'],
    ['not a rule'],
    ['FREQ=DAILY;INTERVAL=0'],
  ])('a rule the form cannot show (%s) is „Eigene Regel“ and saved unchanged', (rule) => {
    const parsed = parseRecurrence(rule, [], thursday)
    expect(parsed.kind).toBe('custom')
    expect(writeRecurrence(parsed, thursday)).toBe(rule)
    expect(ruleChanged(parsed, parsed, thursday, thursday)).toBe(false)
  })

  test('a series with RDATEs is „Eigene Regel“, its rule kept as it is', () => {
    const parsed = parseRecurrence('FREQ=WEEKLY;BYDAY=TH', ['2026-11-21T10:00:00'], thursday)
    expect(parsed.kind).toBe('custom')
    expect(writeRecurrence(parsed, thursday)).toBe('FREQ=WEEKLY;BYDAY=TH')
    // RDATEs alone, without a rule, are a series too.
    const dates = parseRecurrence(null, ['2026-11-21T10:00:00'], thursday)
    expect(dates.kind).toBe('custom')
    expect(writeRecurrence(dates, thursday)).toBeNull()
  })

  test('a rule counts as changed only when what it writes changes', () => {
    const weekly = parseRecurrence('FREQ=WEEKLY', [], thursday)
    // Unchanged: the same form writes the same rule (even if the stored text was shorter).
    expect(ruleChanged(weekly, weekly, thursday, thursday)).toBe(false)
    expect(ruleChanged(weekly, { ...weekly, interval: 2 }, thursday, thursday)).toBe(true)
    // A custom rule turned into a form rule is a change.
    const custom = parseRecurrence('FREQ=WEEKLY;WKST=SU', [], thursday)
    expect(ruleChanged(custom, defaultRecurrence('weekly', thursday), thursday, thursday)).toBe(
      true,
    )
  })
})
