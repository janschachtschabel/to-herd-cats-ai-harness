import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { barsOn, overlapsAny, type Bar, type Interval } from './timeline'

export interface Person {
  id: string
  name: string
  kind: 'user' | 'agent'
}

/** What is known of a person's time: her busy spans, or why there are none. */
export type Known =
  { state: 'busy'; spans: Interval[] } | { state: 'not_computable' } | { state: 'unknown' }

/** One person on the event's first day: name, a sentence on the chosen time, and her busy spans as
 *  bars (times only: busy is no content). The bars are drawn for the eye; the same
 *  spans stand as a list for screen readers, so colour is never the only sign. */
export function PersonRow({
  person,
  known,
  day,
  event,
  judged,
  zone,
}: {
  person: Person
  known: Known
  day: Interval
  event: Interval | null
  /** Whether the busy spans cover the whole event: only then is free or busy said. */
  judged: boolean
  zone: string
}) {
  const { t, i18n } = useTranslation()
  const spans = known.state === 'busy' ? known.spans : []
  const clash = judged && event !== null && overlapsAny(spans, event)
  const status =
    person.kind === 'agent'
      ? t('calendar.availability.agent')
      : known.state === 'not_computable'
        ? t('calendar.availability.notComputable')
        : known.state === 'unknown'
          ? t('calendar.availability.unknown')
          : event === null || !judged
            ? null
            : clash
              ? t('calendar.availability.clash')
              : t('calendar.availability.free')
  const format = new Intl.DateTimeFormat(i18n.language, { timeStyle: 'short', timeZone: zone })
  const shown = event ? barsOn([event], day.start, day.end)[0] : undefined
  return (
    <div
      role="group"
      aria-label={person.name}
      className="grid grid-cols-[minmax(0,9rem)_1fr] items-center gap-x-3 gap-y-0.5"
    >
      <div className="min-w-0">
        <p className="truncate text-sm font-medium">{person.name}</p>
        {status && (
          <p
            className={cn(
              'text-xs',
              clash ? 'font-medium text-destructive' : 'text-muted-foreground',
            )}
          >
            {status}
          </p>
        )}
      </div>
      <div
        aria-hidden
        className={cn(
          'relative h-6 overflow-hidden rounded-sm border bg-muted',
          known.state !== 'busy' &&
            'bg-[repeating-linear-gradient(135deg,transparent_0,transparent_4px,var(--border)_4px,var(--border)_6px)]',
        )}
      >
        {barsOn(spans, day.start, day.end).map((bar, index) => (
          <span
            key={index}
            className="absolute inset-y-0 bg-slate-500 dark:bg-slate-400"
            style={place(bar)}
          />
        ))}
        {shown && (
          <span
            className="absolute inset-y-0 rounded-sm border-2 border-primary"
            style={place(shown)}
          />
        )}
      </div>
      {spans.length > 0 && (
        <ul aria-label={t('calendar.availability.busy')} className="sr-only">
          {spans.map((span) => (
            <li key={span.start}>{format.formatRange(new Date(span.start), new Date(span.end))}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

const place = (bar: Bar) => ({ left: `${bar.left}%`, width: `${Math.max(bar.width, 0.5)}%` })
