import { isoToZoned } from '@/features/automations/zoned'

/** How far a clock change may move the wall clock: half an hour (Lord Howe), an hour,
 *  two (double summer time). */
const SHIFTS_MS = [30, 60, 120].map((minutes) => minutes * 60_000)

/** Whether the wall clock shows `iso`'s time twice that day in `zone` (the hour the
 *  clocks go back, M10a-C-5): then the time alone does not say which it is. */
export function repeatsOnClock(iso: string, zone: string): boolean {
  const at = Date.parse(iso)
  const wall = isoToZoned(iso, zone)
  return SHIFTS_MS.some((shift) =>
    [at - shift, at + shift].some((other) => {
      const there = isoToZoned(new Date(other).toISOString(), zone)
      return there.date === wall.date && there.time === wall.time
    }),
  )
}

/** A time (or, with `options`, a date and time) on the clock of `zone`, with the
 *  zone's short name („02:30 MESZ“) where the clock shows it twice. */
export function clockTime(
  iso: string,
  zone: string,
  locale: string,
  options: Intl.DateTimeFormatOptions = { timeStyle: 'short' },
): string {
  const at = new Date(iso)
  if (!repeatsOnClock(iso, zone))
    return new Intl.DateTimeFormat(locale, { ...options, timeZone: zone }).format(at)
  // `timeStyle` does not mix with `timeZoneName`: spell the parts out.
  const { dateStyle, timeStyle: _time, ...rest } = options
  const date: Intl.DateTimeFormatOptions =
    dateStyle === undefined ? {} : { year: '2-digit', month: 'numeric', day: 'numeric' }
  return new Intl.DateTimeFormat(locale, {
    ...rest,
    ...date,
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
    timeZone: zone,
  }).format(at)
}
