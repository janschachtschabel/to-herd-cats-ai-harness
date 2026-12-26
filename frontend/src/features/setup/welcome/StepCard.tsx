import { Link } from '@tanstack/react-router'
import { Circle, CircleCheck, CircleMinus } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { HelpLink } from '@/features/shared/help/HelpLink'
import type { Card, CardState } from './cards'

const ICONS: Record<CardState, typeof Circle> = {
  open: Circle,
  done: CircleCheck,
  unavailable: CircleMinus,
}

/** One step: its heading, its state in words (the icon only beside them), what it is
 *  for, the way to its page and to the document that explains it. `children` adds
 *  what a card does in place (the demo's dialog). */
export function StepCard({
  card,
  children,
  showState = true,
  showDoc = true,
  next = false,
}: {
  card: Card
  children?: ReactNode
  showState?: boolean
  /** False where the card lists its documents itself. */
  showDoc?: boolean
  /** The first step still open: the one button of the page that stands out. */
  next?: boolean
}) {
  const { t } = useTranslation()
  const Icon = ICONS[card.state]
  const id = `welcome-${card.name}`
  return (
    <article
      aria-labelledby={id}
      className="flex h-full flex-col gap-2 rounded-lg border bg-card p-4 text-sm"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 id={id} className="text-base font-semibold">
          {t(`setup.welcome.cards.${card.name}.title`)}
        </h2>
        {showState && (
          <span className="inline-flex items-center gap-1 text-xs font-medium">
            <Icon aria-hidden className="size-3.5" />
            {t(`setup.welcome.states.${card.state}`)}
          </span>
        )}
      </div>
      <p className="text-muted-foreground">{t(`setup.welcome.cards.${card.name}.text`)}</p>
      {card.state === 'unavailable' && <p>{t(`setup.welcome.cards.${card.name}.unavailable`)}</p>}
      <div className="mt-auto flex flex-wrap items-center gap-x-4 gap-y-2 pt-2">
        {card.to && (
          <Button asChild size="sm" variant={next ? 'default' : 'outline'}>
            <Link to={card.to}>{t(`setup.welcome.cards.${card.name}.action`)}</Link>
          </Button>
        )}
        {children}
        {showDoc && (
          <span className="text-muted-foreground">
            <HelpLink doc={card.doc} anchor={card.anchor}>
              {t(`setup.welcome.cards.${card.name}.doc`)}
            </HelpLink>
          </span>
        )}
      </div>
    </article>
  )
}
