import type { TFunction } from 'i18next'
import { formatDay } from '@/lib/format'
import {
  type Anchor,
  nthOf,
  parseRecurrence,
  type Recurrence,
  weekdayName,
  weekdayOf,
} from './rrule'

/** How a monthly rule falls, in words: on the start's day, its n-th weekday or its
 *  last one. */
export function monthlyLabel(
  t: TFunction,
  mode: Recurrence['monthly'],
  anchor: Anchor,
  locale: string,
): string {
  const weekday = weekdayName(weekdayOf(anchor.day), locale, 'long')
  if (mode === 'day')
    return t('calendar.recurrence.monthlyDay', { day: Number(anchor.day.slice(8)) })
  if (mode === 'weekday')
    return t('calendar.recurrence.monthlyWeekday', { nth: nthOf(anchor.day), weekday })
  return t('calendar.recurrence.monthlyLast', { weekday })
}

/** A stored rule in words, for reading only: the kinds the series editor knows
 *  („Wöchentlich am Montag, bis 31.12.2026“); any other rule, and a series with extra
 *  dates, is `custom` with its text as stored (shown as code). */
export function ruleWords(
  rule: string | null,
  rdates: readonly string[],
  anchor: Anchor,
  locale: string,
  t: TFunction,
): { text: string; custom: string | null } | null {
  const form = parseRecurrence(rule, rdates, anchor)
  if (form.kind === 'none') return null
  if (form.kind === 'custom')
    return { text: t('calendar.recurrence.kinds.custom'), custom: form.text }
  const parts = [
    form.interval > 1
      ? t('calendar.recurrence.every', {
          count: form.interval,
          unit: t(`calendar.recurrence.units.${form.kind}`, { count: form.interval }),
        })
      : t(`calendar.recurrence.kinds.${form.kind}`),
  ]
  if (form.kind === 'weekly' && form.weekdays.length > 0)
    parts.push(
      t('calendar.recurrence.onDays', {
        days: form.weekdays.map((day) => weekdayName(day, locale, 'long')).join(', '),
      }),
    )
  if (form.kind === 'monthly') parts.push(monthlyLabel(t, form.monthly, anchor, locale))
  const sentence = parts.join(' ')
  if (form.end === 'until')
    return {
      text: t('calendar.recurrence.untilWords', {
        rule: sentence,
        day: formatDay(form.until, locale),
      }),
      custom: null,
    }
  if (form.end === 'count')
    return {
      text: t('calendar.recurrence.countWords', { rule: sentence, count: form.count }),
      custom: null,
    }
  return { text: sentence, custom: null }
}
