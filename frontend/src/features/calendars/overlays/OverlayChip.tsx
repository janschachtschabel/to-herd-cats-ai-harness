import { Link } from '@tanstack/react-router'
import { CalendarClock, IterationCcw, Ticket } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { keyNumber } from '@/features/tickets/refs'
import { cn } from '@/lib/utils'
import { formatDays } from '../display'
import type { Overlay } from './place'

const ICON = { tickets: Ticket, sprints: IterationCcw, automations: CalendarClock }

/** One overlay (plan M10 decision 16) as a link to what it shows: the ticket, the
 *  space's sprints, the automation. Drawn apart from events (dashed outline, an icon,
 *  no calendar tone); its name starts with its visible text and says what it is.
 *  `line`: a day of the month or the all-day row; `row`: a line of the agenda, where a
 *  sprint stands once and names its days. */
export function OverlayChip({
  overlay,
  zone,
  variant,
  tabIndex,
}: {
  overlay: Overlay
  zone: string
  variant: 'line' | 'row'
  tabIndex?: number
}) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language
  const Icon = ICON[overlay.kind]
  const time = overlay.at
    ? new Intl.DateTimeFormat(locale, { timeStyle: 'short', timeZone: zone }).format(
        new Date(overlay.at),
      )
    : null
  const days =
    overlay.kind === 'sprints' && variant === 'row'
      ? ` · ${formatDays(overlay.starts_on, overlay.ends_on, locale)}`
      : ''
  const shown =
    overlay.kind === 'tickets'
      ? `${overlay.ref} ${overlay.title}`
      : (time ? `${time} ` : '') + overlay.title + days
  const what =
    overlay.kind === 'sprints' && !days
      ? t('calendar.overlays.sprintOn', {
          days: formatDays(overlay.starts_on, overlay.ends_on, locale),
        })
      : t(`calendar.overlays.what.${overlay.kind}`)
  const className = cn(
    'flex w-full min-w-0 items-center gap-1 rounded-sm border border-dashed border-muted-foreground bg-background text-left text-xs text-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none',
    variant === 'line' ? 'px-1.5 py-0.5' : 'px-2 py-1.5 text-sm',
  )
  const body: ReactNode = (
    <>
      <Icon aria-hidden className="size-3.5 shrink-0 text-muted-foreground" />
      <span className="truncate">{shown}</span>
      <span className="sr-only">{`, ${what}`}</span>
    </>
  )
  const number = overlay.kind === 'tickets' ? keyNumber(overlay.ref) : null
  if (number !== null)
    return (
      <Link
        to="/tickets/$number"
        params={{ number: String(number) }}
        tabIndex={tabIndex}
        className={className}
      >
        {body}
      </Link>
    )
  if (overlay.kind === 'sprints' && overlay.space_id)
    return (
      <Link
        to="/spaces/$spaceId/sprints"
        params={{ spaceId: overlay.space_id }}
        tabIndex={tabIndex}
        className={className}
      >
        {body}
      </Link>
    )
  if (overlay.kind === 'automations')
    return (
      <Link
        to="/automations/$automationId"
        params={{ automationId: overlay.id }}
        tabIndex={tabIndex}
        className={className}
      >
        {body}
      </Link>
    )
  return <span className={className}>{body}</span>
}
