import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { parseRecurrence } from '../recurrence/rrule'
import { changeOf, choicesFor, countRestarts, kindOf, ruleIsNew, targetOf } from './change'
import { anchorOf, createBody, moveStart, newValues, valuesOf, type EventValues } from './form'

const ZONE = 'Europe/Berlin'
// A weekly series from Thursday 5 November 2026, 10:00–11:00 in Berlin (09:00 UTC).
const series = makeEvent({
  id: 'series',
  rrule: 'FREQ=WEEKLY;BYDAY=TH',
  starts_at: '2026-11-05T09:00:00Z',
  ends_at: '2026-11-05T10:00:00Z',
  time_zone: ZONE,
  version: 4,
})
// Its occurrence of 19 November, as the window names it.
const third = { start: '2026-11-19T09:00:00Z', end: '2026-11-19T10:00:00Z' }

const edit = (values: EventValues, patch: Partial<EventValues>): EventValues => ({
  ...values,
  ...patch,
})

describe('a new event’s body', () => {
  test('one with a time: instants and its zone, the rule when it repeats', () => {
    const values = edit(newValues({ calendarId: 'cal', day: '2026-11-19', zone: ZONE }), {
      title: 'Planung',
      startTime: '10:00',
      endTime: '11:30',
    })
    values.recurrence = { ...values.recurrence, kind: 'weekly', weekdays: ['TH'] }
    expect(createBody(values)).toEqual({
      title: 'Planung',
      description: '',
      location: '',
      all_day: false,
      starts_at: '2026-11-19T09:00:00.000Z',
      ends_at: '2026-11-19T10:30:00.000Z',
      time_zone: ZONE,
      rrule: 'FREQ=WEEKLY;BYDAY=TH',
      status: 'confirmed',
      visibility: 'default',
      busy: true,
    })
  })

  test('an all-day one: its days, no zone, free by default', () => {
    const values = edit(newValues({ calendarId: 'cal', day: '2026-11-19', zone: ZONE }), {
      title: 'Klausur',
      allDay: true,
      busy: false,
      endDate: '2026-11-20',
      private: true,
    })
    expect(createBody(values)).toEqual({
      title: 'Klausur',
      description: '',
      location: '',
      all_day: true,
      first_day: '2026-11-19',
      last_day: '2026-11-20',
      rrule: null,
      status: 'confirmed',
      visibility: 'private',
      busy: false,
    })
  })
})

describe('the form of a stored event', () => {
  test('shows the opened occurrence’s wall times in the event’s zone and the series’ rule', () => {
    const values = valuesOf(series, third, series, 'America/New_York')
    expect(values).toMatchObject({
      startDate: '2026-11-19',
      startTime: '10:00',
      endDate: '2026-11-19',
      endTime: '11:00',
      zone: ZONE,
    })
    expect(values.recurrence).toMatchObject({ kind: 'weekly', weekdays: ['TH'] })
  })

  test('an all-day occurrence shows its first and last day', () => {
    const allDay = makeEvent({
      all_day: true,
      time_zone: null,
      starts_at: '2026-11-19T00:00:00Z',
      ends_at: '2026-11-21T00:00:00Z',
      first_day: '2026-11-19',
      last_day: '2026-11-20',
    })
    const values = valuesOf(allDay, null, allDay, ZONE)
    expect(values).toMatchObject({ allDay: true, startDate: '2026-11-19', endDate: '2026-11-20' })
  })
})

describe('what a change sends where', () => {
  test('kinds and the choices they offer', () => {
    expect(kindOf(makeEvent())).toBe('single')
    expect(kindOf(series)).toBe('series')
    expect(kindOf(makeEvent({ series_id: 'series', recurrence_id: '2026-11-19T10:00:00' }))).toBe(
      'override',
    )
    expect(choicesFor('single')).toEqual(['all'])
    expect(choicesFor('series')).toEqual(['this', 'following', 'all'])
  })

  test('a single event sends only what changed, at its version', () => {
    const event = makeEvent({ title: 'Alt', version: 2 })
    const initial = valuesOf(event, null, event, ZONE)
    const target = targetOf('all', { event, series: null, occurrence: null })
    expect(target).toMatchObject({ eventId: event.id, version: 2, scope: 'all' })
    expect(changeOf(initial, edit(initial, { title: 'Neu' }), target)).toEqual({
      version: 2,
      title: 'Neu',
    })
    expect(changeOf(initial, initial, target)).toBeNull()
  })

  test('„nur dieser“ moves the named occurrence to the times typed', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const target = targetOf('this', {
      event: series,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(target).toMatchObject({ scope: 'this', occurrence: '2026-11-19T10:00:00', version: 4 })
    const moved = edit(initial, { startTime: '14:00', endTime: '15:00' })
    expect(changeOf(initial, moved, target)).toEqual({
      version: 4,
      starts_at: '2026-11-19T13:00:00.000Z',
      ends_at: '2026-11-19T14:00:00.000Z',
    })
  })

  test('„alle“ moves the whole series by as much as the occurrence moved', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const target = targetOf('all', {
      event: series,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    const moved = edit(initial, { startTime: '11:00', endTime: '12:30' })
    // The series' first occurrence (5 November) moves by one hour and lasts 90 minutes.
    expect(changeOf(initial, moved, target)).toEqual({
      version: 4,
      starts_at: '2026-11-05T10:00:00.000Z',
      ends_at: '2026-11-05T11:30:00.000Z',
    })
  })

  test('a new rule is sent alone; ending the repetition sends null', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const target = targetOf('all', { event: series, series: null, occurrence: null })
    const daily = edit(initial, { recurrence: { ...initial.recurrence, kind: 'daily' } })
    expect(changeOf(initial, daily, target)).toEqual({ version: 4, rrule: 'FREQ=DAILY' })
    const none = edit(initial, { recurrence: { ...initial.recurrence, kind: 'none' } })
    expect(changeOf(initial, none, target)).toEqual({ version: 4, rrule: null })
  })

  test('a custom rule with RDATEs stays as it is when other fields change', () => {
    const custom = makeEvent({
      ...series,
      rrule: 'FREQ=MONTHLY;BYDAY=MO,TU;BYSETPOS=-1',
      rdates: ['2026-11-21T10:00:00'],
    })
    const initial = valuesOf(custom, null, custom, ZONE)
    expect(initial.recurrence.kind).toBe('custom')
    const target = targetOf('all', { event: custom, series: null, occurrence: null })
    const body = changeOf(initial, edit(initial, { title: 'Neu' }), target)
    expect(body).toEqual({ version: 4, title: 'Neu' })
  })

  test('from an override, „dieser und folgende“ and „alle“ go to its series', () => {
    const override = makeEvent({
      id: 'override',
      series_id: 'series',
      recurrence_id: '2026-11-19T10:00:00',
      starts_at: '2026-11-19T09:00:00Z',
      ends_at: '2026-11-19T10:00:00Z',
      time_zone: ZONE,
      version: 1,
    })
    const ctx = { event: override, series, occurrence: null }
    expect(targetOf('this', ctx)).toMatchObject({ eventId: 'override', scope: 'all', version: 1 })
    expect(targetOf('following', ctx)).toMatchObject({
      eventId: 'series',
      scope: 'following',
      occurrence: '2026-11-19T10:00:00',
      version: 4,
    })
    expect(targetOf('all', ctx)).toMatchObject({ eventId: 'series', scope: 'all', version: 4 })
  })

  test('switching to all-day sends the kind and its days', () => {
    const event = makeEvent({ version: 3, time_zone: ZONE })
    const initial = valuesOf(event, null, event, ZONE)
    const target = targetOf('all', { event, series: null, occurrence: null })
    const allDay = edit(initial, { allDay: true })
    expect(changeOf(initial, allDay, target)).toEqual({
      version: 3,
      all_day: true,
      first_day: initial.startDate,
      last_day: initial.endDate,
    })
  })

  test('another zone keeps the wall times and sends the zone with the new instants', () => {
    const event = makeEvent({
      version: 3,
      starts_at: '2026-11-19T09:00:00Z',
      ends_at: '2026-11-19T10:00:00Z',
      time_zone: ZONE,
    })
    const initial = valuesOf(event, null, event, ZONE)
    const target = targetOf('all', { event, series: null, occurrence: null })
    expect(changeOf(initial, edit(initial, { zone: 'UTC' }), target)).toEqual({
      version: 3,
      starts_at: '2026-11-19T10:00:00.000Z',
      ends_at: '2026-11-19T11:00:00.000Z',
      time_zone: 'UTC',
    })
  })

  test('the anchor of the rule is the form’s start', () => {
    const initial = valuesOf(series, third, series, ZONE)
    expect(anchorOf(initial)).toEqual({ day: '2026-11-19', allDay: false, zone: ZONE })
    expect(parseRecurrence('FREQ=WEEKLY', [], anchorOf(initial)).weekdays).toEqual(['TH'])
  })

  test('moving one occurrence to another day is no new rule: „nur dieser“ stays open', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    expect(moved.recurrence.weekdays).toEqual(['TH'])
    expect(ruleIsNew(initial, moved)).toBe(false)
    const target = targetOf('this', {
      event: series,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(changeOf(initial, moved, target)).toEqual({
      version: 4,
      starts_at: '2026-11-20T09:00:00.000Z',
      ends_at: '2026-11-20T10:00:00.000Z',
    })
    // Monthly on the 19th, opened on the 19th and moved to the 20th: still no new rule.
    const monthly = makeEvent({ ...series, rrule: 'FREQ=MONTHLY;BYMONTHDAY=19' })
    const opened = valuesOf(monthly, third, monthly, ZONE)
    expect(
      ruleIsNew(opened, moveStart(opened, { startDate: '2026-11-20' }, { follow: false })),
    ).toBe(false)
  })

  test('leaving a custom series with RDATEs drops its RDATEs too', () => {
    const dates = makeEvent({ ...series, rrule: null, rdates: ['2026-12-01T10:00:00'] })
    const initial = valuesOf(dates, null, dates, ZONE)
    const target = targetOf('all', { event: dates, series: null, occurrence: null })
    const none = edit(initial, { recurrence: { ...initial.recurrence, kind: 'none' } })
    expect(changeOf(initial, none, target)).toEqual({ version: 4, rrule: null, rdates: [] })
  })

  test('with „alle“ a new monthly rule is anchored on the series’ first day', () => {
    const daily = makeEvent({
      ...series,
      rrule: 'FREQ=DAILY',
      starts_at: '2026-11-02T09:00:00Z',
      ends_at: '2026-11-02T10:00:00Z',
    })
    const initial = valuesOf(daily, third, daily, ZONE)
    const monthly = edit(initial, { recurrence: { ...initial.recurrence, kind: 'monthly' } })
    const all = targetOf('all', { event: daily, series: null, occurrence: null })
    expect(changeOf(initial, monthly, all)).toEqual({
      version: 4,
      rrule: 'FREQ=MONTHLY;BYMONTHDAY=2',
    })
    // „Dieser und folgende“ starts a new part at the occurrence: its day.
    const following = targetOf('following', {
      event: daily,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(changeOf(initial, monthly, following)).toMatchObject({
      rrule: 'FREQ=MONTHLY;BYMONTHDAY=19',
    })
  })

  test('moving the series to another day with „alle“ moves its rule along', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const all = targetOf('all', { event: series, series: null, occurrence: null })
    expect(changeOf(initial, moved, all)).toEqual({
      version: 4,
      starts_at: '2026-11-06T09:00:00.000Z',
      ends_at: '2026-11-06T10:00:00.000Z',
      rrule: 'FREQ=WEEKLY;BYDAY=FR',
    })
    // „Dieser und folgende“: the new part starts on the Friday and repeats on Fridays.
    const following = targetOf('following', {
      event: series,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(changeOf(initial, moved, following)).toEqual({
      version: 4,
      starts_at: '2026-11-20T09:00:00.000Z',
      ends_at: '2026-11-20T10:00:00.000Z',
      rrule: 'FREQ=WEEKLY;BYDAY=FR',
    })
  })

  test('a moved series keeps its last day as far behind its occurrences', () => {
    const until = makeEvent({ ...series, rrule: 'FREQ=WEEKLY;UNTIL=20261231T225959Z;BYDAY=TH' })
    const initial = valuesOf(until, third, until, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const all = targetOf('all', { event: until, series: null, occurrence: null })
    expect(changeOf(initial, moved, all)).toMatchObject({
      rrule: 'FREQ=WEEKLY;UNTIL=20270101T225959Z;BYDAY=FR',
    })
  })

  test('a monthly series moved with „alle“ repeats on the new day of the month', () => {
    const monthly = makeEvent({
      ...series,
      rrule: 'FREQ=MONTHLY;BYMONTHDAY=19',
      starts_at: '2026-10-19T08:00:00Z',
      ends_at: '2026-10-19T09:00:00Z',
    })
    const initial = valuesOf(monthly, third, monthly, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const all = targetOf('all', { event: monthly, series: null, occurrence: null })
    expect(changeOf(initial, moved, all)).toEqual({
      version: 4,
      starts_at: '2026-10-20T08:00:00.000Z',
      ends_at: '2026-10-20T09:00:00.000Z',
      rrule: 'FREQ=MONTHLY;BYMONTHDAY=20',
    })
  })

  test('days one chose stay as chosen when the start moves', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const chosen = edit(moved, { recurrence: { ...moved.recurrence, weekdays: ['MO', 'FR'] } })
    const all = targetOf('all', { event: series, series: null, occurrence: null })
    expect(changeOf(initial, chosen, all)).toMatchObject({ rrule: 'FREQ=WEEKLY;BYDAY=MO,FR' })
  })

  test('without a move „dieser und folgende“ sends no rule', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const following = targetOf('following', {
      event: series,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(changeOf(initial, edit(initial, { title: 'Neu' }), following)).toEqual({
      version: 4,
      title: 'Neu',
    })
  })

  test('an override’s own row never gets a rule, moved or not', () => {
    const override = makeEvent({
      id: 'override',
      series_id: 'series',
      recurrence_id: '2026-11-19T10:00:00',
      starts_at: '2026-11-19T09:00:00Z',
      ends_at: '2026-11-19T10:00:00Z',
      time_zone: ZONE,
      version: 1,
    })
    const initial = valuesOf(override, null, series, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const own = targetOf('this', { event: override, series, occurrence: null })
    expect(changeOf(initial, moved, own)).toEqual({
      version: 1,
      starts_at: '2026-11-20T09:00:00.000Z',
      ends_at: '2026-11-20T10:00:00.000Z',
    })
  })

  test('an override moved to another day shows its series’ rule as it is', () => {
    const monthly = makeEvent({ ...series, rrule: 'FREQ=MONTHLY;BYMONTHDAY=19' })
    const override = makeEvent({
      id: 'override',
      series_id: 'series',
      recurrence_id: '2026-11-19T10:00:00',
      starts_at: '2026-11-20T09:00:00Z',
      ends_at: '2026-11-20T10:00:00Z',
      time_zone: ZONE,
    })
    expect(valuesOf(override, null, monthly, ZONE).recurrence).toMatchObject({
      kind: 'monthly',
      monthly: 'day',
    })
  })

  test('another zone is no new rule: „nur dieser“ stays open', () => {
    const until = makeEvent({ ...series, rrule: 'FREQ=WEEKLY;UNTIL=20261231T225959Z;BYDAY=TH' })
    const initial = valuesOf(until, third, until, ZONE)
    expect(ruleIsNew(initial, edit(initial, { zone: 'UTC' }))).toBe(false)
  })

  test('„dieser und folgende“ cannot move a counted series to another day', () => {
    const counted = makeEvent({ ...series, rrule: 'FREQ=WEEKLY;COUNT=10;BYDAY=TH' })
    const initial = valuesOf(counted, third, counted, ZONE)
    const following = targetOf('following', {
      event: counted,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    // The rule would go with its whole count: the new part would have ten more.
    expect(countRestarts(initial, moved, following)).toBe(true)
    expect(countRestarts(initial, edit(initial, { startTime: '11:00' }), following)).toBe(false)
    // A rule one sets oneself is taken as set; „alle“ keeps the count of the whole.
    const chosen = edit(moved, { recurrence: { ...moved.recurrence, count: 4 } })
    expect(countRestarts(initial, chosen, following)).toBe(false)
    const all = targetOf('all', { event: counted, series: null, occurrence: null })
    expect(countRestarts(initial, moved, all)).toBe(false)
    // A daily rule names no day: the server keeps the rest of its count.
    const daily = makeEvent({ ...series, rrule: 'FREQ=DAILY;COUNT=30' })
    const dailyForm = valuesOf(daily, third, daily, ZONE)
    const dailyFollowing = targetOf('following', {
      event: daily,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(
      countRestarts(
        dailyForm,
        moveStart(dailyForm, { startDate: '2026-11-20' }, { follow: false }),
        dailyFollowing,
      ),
    ).toBe(false)
  })
})
