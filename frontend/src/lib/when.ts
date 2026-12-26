import type { TFunction } from 'i18next'
import { formatDateTime } from './format'

const MINUTE = 60_000
const HOUR = 60 * MINUTE

const sameDay = (a: Date, b: Date) =>
  a.getFullYear() === b.getFullYear() &&
  a.getMonth() === b.getMonth() &&
  a.getDate() === b.getDate()

/** When something happened, as one would say it: "gerade eben", "vor 5 Minuten",
 *  "heute, 14:05", "gestern, 14:05", "3. Dez., 14:05", "03.12.2025"; in the browser's
 *  zone. A time still to come is never "in 3 Minuten". Not for deadlines, backups or the
 *  audit log, which name the moment (`formatDateTime`). */
export function whenText(iso: string, now: number, locale: string, t: TFunction): string {
  const at = new Date(iso)
  const age = now - at.getTime()
  if (Number.isNaN(age)) return iso
  // The clocks of server and browser differ a little.
  if (Math.abs(age) < MINUTE) return t('when.now')
  if (age > 0 && age < HOUR) {
    const minutes = Math.floor(age / MINUTE)
    return new Intl.RelativeTimeFormat(locale, { numeric: 'always' }).format(-minutes, 'minute')
  }
  const today = new Date(now)
  const time = new Intl.DateTimeFormat(locale, { timeStyle: 'short' }).format(at)
  if (sameDay(at, today)) return t('when.today', { time })
  const yesterday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 1)
  if (sameDay(at, yesterday)) return t('when.yesterday', { time })
  if (at.getFullYear() === today.getFullYear()) {
    return new Intl.DateTimeFormat(locale, {
      day: 'numeric',
      month: 'short',
      hour: 'numeric',
      minute: '2-digit',
    }).format(at)
  }
  return age < 0
    ? formatDateTime(iso, locale)
    : new Intl.DateTimeFormat(locale, { dateStyle: 'medium' }).format(at)
}
