import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { parseRecurrence } from '../recurrence/rrule'
import { changeOf, ruleIsNew, targetOf } from './change'
import { edit, series, third, ZONE } from './fixtures.test-helper'
import { anchorOf, moveStart, valuesOf } from './form'

describe('the rule a change sends', () => {
  test('the anchor of the rule is the form’s start', () => {
    const initial = valuesOf(series, third, series, ZONE)
    expect(anchorOf(initial)).toEqual({
      day: '2026-11-19',
      allDay: false,
      zone: ZONE,
      time: '10:00',
    })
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

  test('moving the series to another day sends no rule: the server moves it along', () => {
    const initial = valuesOf(series, third, series, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const all = targetOf('all', { event: series, series: null, occurrence: null })
    expect(changeOf(initial, moved, all)).toEqual({
      version: 4,
      starts_at: '2026-11-06T09:00:00.000Z',
      ends_at: '2026-11-06T10:00:00.000Z',
    })
    // „Dieser und folgende“ likewise: a counted part keeps the rest of its count.
    const counted = makeEvent({ ...series, rrule: 'FREQ=WEEKLY;COUNT=10;BYDAY=TH' })
    const form = valuesOf(counted, third, counted, ZONE)
    const following = targetOf('following', {
      event: counted,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(
      changeOf(form, moveStart(form, { startDate: '2026-11-20' }, { follow: false }), following),
    ).toEqual({
      version: 4,
      starts_at: '2026-11-20T09:00:00.000Z',
      ends_at: '2026-11-20T10:00:00.000Z',
    })
  })

  test('a rule one set moves with the start: weekdays and the last day', () => {
    const until = makeEvent({ ...series, rrule: 'FREQ=WEEKLY;UNTIL=20261231T225959Z;BYDAY=TH' })
    const initial = valuesOf(until, third, until, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const every2 = edit(moved, { recurrence: { ...moved.recurrence, interval: 2 } })
    const all = targetOf('all', { event: until, series: null, occurrence: null })
    expect(changeOf(initial, every2, all)).toMatchObject({
      rrule: 'FREQ=WEEKLY;UNTIL=20270101T225959Z;INTERVAL=2;BYDAY=FR',
    })
    const following = targetOf('following', {
      event: until,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    expect(changeOf(initial, every2, following)).toMatchObject({
      rrule: 'FREQ=WEEKLY;UNTIL=20270101T225959Z;INTERVAL=2;BYDAY=FR',
    })
  })

  test('a monthly rule one set reads its day from the moved start', () => {
    const monthly = makeEvent({
      ...series,
      rrule: 'FREQ=MONTHLY;BYMONTHDAY=19',
      starts_at: '2026-10-19T08:00:00Z',
      ends_at: '2026-10-19T09:00:00Z',
    })
    const initial = valuesOf(monthly, third, monthly, ZONE)
    const moved = moveStart(initial, { startDate: '2026-11-20' }, { follow: false })
    const every2 = edit(moved, { recurrence: { ...moved.recurrence, interval: 2 } })
    const all = targetOf('all', { event: monthly, series: null, occurrence: null })
    expect(changeOf(initial, every2, all)).toEqual({
      version: 4,
      starts_at: '2026-10-20T08:00:00.000Z',
      ends_at: '2026-10-20T09:00:00.000Z',
      rrule: 'FREQ=MONTHLY;INTERVAL=2;BYMONTHDAY=20',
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
})
