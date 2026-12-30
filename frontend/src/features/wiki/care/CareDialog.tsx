import { Link } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { SaveError } from '@/features/shared/forms'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { HelpRadio } from '@/features/shared/help/HelpRadio'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useWiki } from '../WikiContext'
import { useCare, useSetUpCare, type Care, type CareMode } from './queries'

/** „Von KI pflegen lassen“: what happens, how much the AI member may do by itself, and
 *  then who keeps the wiki. */
export function CareDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>{t('wiki.care.title')}</DialogTitle>
          <DialogDescription>{t('wiki.care.description')}</DialogDescription>
        </DialogHeader>
        {open && <CareBody onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function CareBody({ onDone }: { onDone: () => void }) {
  const { space } = useWiki()
  const care = useCare(space.id)
  if (care.isPending) return <LoadingState />
  if (care.isError) return <ErrorState error={care.error} onRetry={() => void care.refetch()} />
  const { carer, obstacle } = care.data
  return (
    <div className="flex min-w-0 flex-col gap-4 text-sm">
      {carer && <Carer care={care.data} onDone={onDone} />}
      {!carer?.active && (obstacle ? <Obstacle obstacle={obstacle} /> : <SetUp care={care.data} />)}
    </div>
  )
}

function Carer({ care, onDone }: { care: Care; onDone: () => void }) {
  const { t } = useTranslation()
  const { carer, personal } = care
  if (!carer) return null
  const { active } = carer
  return (
    <div role="status" className="flex flex-col gap-2">
      <p className="font-medium">
        {t(active ? 'wiki.care.keptBy' : 'wiki.care.resting', { name: carer.name })}
      </p>
      {active && <p>{t(`wiki.care.now.${carer.mode}`)}</p>}
      {active && (
        <p className="text-muted-foreground">
          {t('wiki.care.next')}{' '}
          {t(carer.yours ? 'wiki.care.reports' : 'wiki.care.reportsElsewhere')}
        </p>
      )}
      {carer.manageable && (
        <Button asChild variant="outline" className="self-start" onClick={onDone}>
          <Link
            to={personal ? '/my-agents/$agentId' : '/admin/agents/$agentId'}
            params={{ agentId: carer.agent_id }}
          >
            {t('wiki.care.open')}
          </Link>
        </Button>
      )}
    </div>
  )
}

function Obstacle({ obstacle }: { obstacle: NonNullable<Care['obstacle']> }) {
  const { t } = useTranslation()
  return <p role="status">{t(`errors.wiki_care.${obstacle}`)}</p>
}

const MODES: CareMode[] = ['write', 'propose']

function SetUp({ care }: { care: Care }) {
  const { t } = useTranslation()
  const { space } = useWiki()
  const setUp = useSetUpCare(space.id)
  const [mode, setMode] = useState<CareMode>('write')
  const opens = mode === 'write' && space.agent_write_policy !== 'direct'
  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault()
        setUp.mutate(mode)
      }}
    >
      <ul className="list-disc space-y-1 pl-5">
        <li>{t('wiki.care.what.sources')}</li>
        <li>{t('wiki.care.what.wiki')}</li>
        <li>{t('wiki.care.what.check')}</li>
      </ul>
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-2 font-medium">{t('wiki.care.mode.label')}</legend>
        {MODES.map((value) => (
          <HelpRadio
            key={value}
            name="care-mode"
            value={value}
            checked={mode === value}
            onChange={() => setMode(value)}
            label={t(`wiki.care.mode.${value}`)}
            help={t(`wiki.care.mode.${value}Help`)}
          />
        ))}
      </fieldset>
      {opens && <p>{t(care.personal ? 'wiki.care.opensOwn' : 'wiki.care.opensSpace')}</p>}
      <p className="text-muted-foreground">
        {t('wiki.care.existing')} {t('wiki.care.cost')}{' '}
        <HelpLink doc="wikiCare">{t('wiki.care.help')}</HelpLink>
      </p>
      <SaveError error={setUp.error} />
      <DialogFooter>
        <Button type="submit" disabled={setUp.isPending}>
          {t(setUp.isPending ? 'wiki.care.settingUp' : 'wiki.care.setUp')}
        </Button>
      </DialogFooter>
    </form>
  )
}
