import { Link } from '@tanstack/react-router'
import { Maximize2, X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { TicketScreen } from '../TicketScreen'
import { TICKET_PREFIX } from '../refs'

/** The ticket beside the board: the same view as its page, in one column. In a window too
 *  narrow for both it takes the board's place. */
export function TicketPanel({
  number,
  takesFocus,
  onClose,
}: {
  number: number
  /** Opened from a card (not with the page): the focus goes into it. */
  takesFocus: boolean
  onClose: () => void
}) {
  const { t } = useTranslation()
  const panel = useRef<HTMLElement>(null)
  const key = `${TICKET_PREFIX}-${number}`
  useEffect(() => {
    if (!takesFocus) return
    panel.current?.scrollTo?.({ top: 0 })
    panel.current?.focus()
  }, [number, takesFocus])
  return (
    <aside
      ref={panel}
      tabIndex={-1}
      aria-label={t('tickets.board.panel.label', { key })}
      className="w-full min-w-0 rounded-lg border bg-background focus:outline-none focus-visible:ring-2 focus-visible:ring-ring xl:sticky xl:top-4 xl:max-h-[calc(100dvh-5rem)] xl:w-[27rem] xl:shrink-0 xl:overflow-y-auto 2xl:w-[36rem]"
    >
      <div className="sticky top-0 z-10 flex items-center justify-between gap-2 rounded-t-lg border-b bg-background px-4 py-2">
        <Button asChild size="sm" variant="ghost" className="-ml-2">
          <Link to="/tickets/$number" params={{ number: String(number) }}>
            <Maximize2 aria-hidden />
            {t('tickets.board.panel.page')}
          </Link>
        </Button>
        <Button
          size="icon-sm"
          variant="ghost"
          aria-label={t('tickets.board.panel.close', { key })}
          onClick={onClose}
        >
          <X aria-hidden />
        </Button>
      </div>
      <div className="p-4">
        <TicketScreen number={number} beside />
      </div>
    </aside>
  )
}
