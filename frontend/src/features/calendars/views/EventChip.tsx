import type { CSSProperties } from 'react'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import type { Day } from '../dates'
import {
  calendarLabel,
  chipTime,
  eventTitle,
  formatDay,
  timeRange,
  TONE_EDGE,
  type CalendarInfo,
} from '../display'
import type { Occurrence } from '../queries'

/** Below this a block has no room for two lines. */
const SHORT_MS = 50 * 60_000

/** One occurrence as a button with its full name (title or „Belegt“, time, calendar;
 *  WCAG 2.2: the visible text starts the name). `line`: one line with its time on `day`
 *  (month, all-day row: the start where it starts, „bis …“/„Fortsetzung“ after; an
 *  all-day one names `day`); `block`: a box in the time grid with title and times, in
 *  one line when it is short. */
export function EventChip({
  occurrence,
  calendar,
  zone,
  variant,
  day,
  onOpen,
  tabIndex,
  style,
}: {
  occurrence: Occurrence
  day?: Day | undefined
  calendar: CalendarInfo | undefined
  zone: string
  variant: 'line' | 'block'
  onOpen: (occurrence: Occurrence) => void
  tabIndex?: number
  style?: CSSProperties
}) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language
  const title = eventTitle(t, occurrence, calendar)
  const range = timeRange(t, occurrence, zone, locale)
  const cancelled = occurrence.status === 'cancelled'
  const label = calendarLabel(t, calendar)
  // The block shows its times; the line only one, so its name adds the range (and an
  // all-day one the day it stands on).
  const time = occurrence.all_day && day ? `${range}, ${formatDay(day, locale)}` : range
  const details =
    variant === 'line' ? t('calendar.event.details', { time, calendar: label }) : label
  const short =
    variant === 'block' && Date.parse(occurrence.end) - Date.parse(occurrence.start) < SHORT_MS
  const shownTime = chipTime(t, occurrence, day, zone, locale)
  return (
    <button
      type="button"
      tabIndex={tabIndex}
      style={style}
      data-short={short || undefined}
      data-redacted={occurrence.redacted || undefined}
      onClick={(event) => {
        event.stopPropagation()
        onOpen(occurrence)
      }}
      className={cn(
        'w-full min-w-0 overflow-hidden rounded-sm border-l-4 bg-muted text-left text-xs text-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
        calendar ? TONE_EDGE[calendar.color] : 'border-l-border',
        variant === 'line'
          ? 'flex items-center gap-1 truncate px-1.5 py-0.5'
          : short
            ? 'flex h-full items-start gap-1 px-1.5 leading-tight'
            : 'h-full px-1.5 py-1',
        occurrence.redacted && 'italic',
        cancelled && 'line-through',
      )}
    >
      {variant === 'line' ? (
        <>
          {shownTime && <span className="shrink-0 tabular-nums">{shownTime}</span>}{' '}
          <span className="truncate font-medium">{title}</span>
        </>
      ) : (
        <>
          <span className={cn('truncate font-medium', !short && 'block')}>{title}</span>{' '}
          <span className={cn('truncate tabular-nums', !short && 'block')}>{range}</span>
        </>
      )}
      <span className="sr-only">
        {', '}
        {details}
        {cancelled && `, ${t('calendar.event.cancelled')}`}
      </span>
    </button>
  )
}
