import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { changeOf, choicesFor, kindOf, targetOf } from './change'
import { edit, series, third, ZONE } from './fixtures.test-helper'
import { valuesOf } from './form'

// Where a change goes and which times it sends (the rule: `change-rule.test.ts`).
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
})
