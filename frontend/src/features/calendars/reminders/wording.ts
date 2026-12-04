import type { TFunction } from 'i18next'

/** What the reminder picker offers (minutes before; the API takes 0 to 40,320). */
export const PRESETS = [0, 5, 10, 15, 30, 60, 120, 1440, 2880, 10080] as const

/** At most three reminders per person and event (the API's limit). */
export const MAX_REMINDERS = 3

const WEEK = 10080
const DAY = 1440
const HOUR = 60

/** „10 Minuten vorher“, „1 Tag vorher“, „Zu Beginn“: in the largest whole unit. */
export function reminderText(t: TFunction, minutes: number): string {
  if (minutes === 0) return t('calendar.reminders.atStart')
  if (minutes % WEEK === 0) return t('calendar.reminders.weeks', { count: minutes / WEEK })
  if (minutes % DAY === 0) return t('calendar.reminders.days', { count: minutes / DAY })
  if (minutes % HOUR === 0) return t('calendar.reminders.hours', { count: minutes / HOUR })
  return t('calendar.reminders.minutes', { count: minutes })
}

/** A preset not yet chosen, for a new row (null when all are). */
export function nextFree(chosen: readonly number[]): number | null {
  return PRESETS.find((minutes) => !chosen.includes(minutes)) ?? null
}
