import { ChevronDown } from 'lucide-react'
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import { cn } from '@/lib/utils'
import { CalendarSources } from './CalendarSources'
import { OverlaySwitches } from './overlays/OverlaySwitches'
import type { useCalendarOverlays } from './overlays/useCalendarOverlays'
import type { useCalendarSources } from './sources'

/** Beside the view: which calendars and which tickets, sprints and automatic tasks it
 *  shows. On a narrow screen it stands above the view, so it is folded there and the
 *  events come first. */
export function CalendarSide({
  sources,
  hidden,
  onToggle,
  overlays,
}: {
  sources: ReturnType<typeof useCalendarSources>
  hidden: ReadonlySet<string>
  onToggle: (calendarId: string) => void
  overlays: ReturnType<typeof useCalendarOverlays>
}) {
  const { t } = useTranslation()
  const id = useId()
  const [open, setOpen] = useState(false)
  return (
    <aside className="lg:w-56 lg:shrink-0">
      <Button
        type="button"
        variant="outline"
        size="sm"
        className="lg:hidden"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
      >
        <ChevronDown aria-hidden className={cn('transition-transform', open && 'rotate-180')} />
        {t('calendar.side')}
      </Button>
      <div id={id} className={cn('mt-3 lg:mt-0 lg:block', !open && 'hidden')}>
        <CalendarSources sources={sources} hidden={hidden} onToggle={onToggle} />
        <div className="mt-4 flex flex-col gap-2">
          <OverlaySwitches
            kinds={overlays.kinds}
            hidden={overlays.hidden}
            onToggle={overlays.toggle}
          />
          {overlays.error && (
            <p role="alert" className="text-sm text-destructive">
              {t('calendar.overlays.failed')} {errorMessage(t, overlays.error)}{' '}
              <button type="button" className="underline" onClick={overlays.refetch}>
                {t('actions.retry')}
              </button>
            </p>
          )}
        </div>
      </div>
    </aside>
  )
}
