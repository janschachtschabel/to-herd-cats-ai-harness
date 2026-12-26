import { Link } from '@tanstack/react-router'
import { PackagePlus } from 'lucide-react'
import { useRef, useState, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useReloadAfterLoad } from '@/features/backup/demo/afterLoad'
import { DemoLoadDialog } from '@/features/backup/demo/DemoLoadDialog'
import { DemoProgress } from '@/features/backup/demo/DemoProgress'
import { HelpLink } from '@/features/shared/help/HelpLink'
import type { DocName } from '@/features/shared/help/docs'
import { PageHeader } from '@/features/shared/states'
import type { Me, Schemas } from '@/lib/api'
import { cardsFor, type Card } from './cards'
import { useWelcomeData } from './queries'
import { StepCard } from './StepCard'

/** The documents the last card names, in the order a new owner reads them. */
const DOCUMENTS: readonly DocName[] = ['usage', 'signIn', 'backup', 'configuration']

/** `/welcome` (plan Einrichtungsassistent, decision 12): the first owner's next steps,
 *  each a card with its state and the way to the page that does it. Every step may be
 *  skipped; nothing here writes but the demo's own dialog. */
export function WelcomePage({ me }: { me: Me }) {
  const { t } = useTranslation()
  const data = useWelcomeData(me)
  const heading = useRef<HTMLHeadingElement>(null)
  useReloadAfterLoad(data.demo?.load?.state)
  const cards = cardsFor(me, data)
  const next = cards.find((card) => card.state === 'open' && card.to)?.name
  return (
    <div>
      <PageHeader
        title={t('setup.welcome.title')}
        description={t('setup.welcome.description')}
        headingRef={heading}
        actions={
          <Button asChild variant="outline">
            <Link to="/spaces">{t('setup.welcome.skip')}</Link>
          </Button>
        }
      />
      <ul className="card-grid gap-3">
        {cards.map((card) => (
          <li key={card.name}>
            <WelcomeCard card={card} next={card.name === next} demo={data.demo} heading={heading} />
          </li>
        ))}
      </ul>
    </div>
  )
}

function WelcomeCard({
  card,
  next,
  demo,
  heading,
}: {
  card: Card
  next: boolean
  demo: Schemas['DemoOut'] | null | undefined
  heading: RefObject<HTMLHeadingElement | null>
}) {
  const { t } = useTranslation()
  if (card.name === 'documents') {
    return (
      <StepCard card={card} showState={false} showDoc={false}>
        <ul className="flex flex-col gap-1">
          {DOCUMENTS.map((doc) => (
            <li key={doc}>
              <HelpLink doc={doc}>{t(`setup.welcome.documents.${doc}`)}</HelpLink>
            </li>
          ))}
        </ul>
      </StepCard>
    )
  }
  if (card.name === 'demo' && demo?.load?.state === 'running')
    return (
      <StepCard card={{ ...card, to: null }} showState={false}>
        <DemoProgress load={demo.load} />
      </StepCard>
    )
  if (card.name === 'demo' && demo && card.state === 'open')
    return <DemoCard card={card} next={next} demo={demo} heading={heading} />
  return <StepCard card={card} next={next} />
}

/** The demo's card loads them in place, through the backup page's own dialog. */
function DemoCard({
  card,
  next,
  demo,
  heading,
}: {
  card: Card
  next: boolean
  demo: Schemas['DemoOut']
  heading: RefObject<HTMLHeadingElement | null>
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const left = useRef(false)
  return (
    <StepCard card={{ ...card, to: null }}>
      <Button variant={next ? 'default' : 'outline'} size="sm" onClick={() => setOpen(true)}>
        <PackagePlus aria-hidden />
        {t('backup.demo.open')}
      </Button>
      <DemoLoadDialog
        open={open}
        demo={demo}
        onOpenChange={setOpen}
        onLeft={() => {
          left.current = true
        }}
        onCloseAutoFocus={(event) => {
          // The load began: this card turns to its progress elsewhere, so the focus
          // goes to the page's heading rather than a button about to change.
          if (!left.current) return
          left.current = false
          event.preventDefault()
          heading.current?.focus()
        }}
      />
    </StepCard>
  )
}
