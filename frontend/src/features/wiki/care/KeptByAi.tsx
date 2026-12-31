import { Sparkles } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useWiki } from '../WikiContext'
import { caresFor } from './access'
import { CareDialog } from './CareDialog'

/** The one line that tells everyone who reads the space that an AI keeps its wiki; who may
 *  change that gets to it from here. */
export function KeptByAi() {
  const { t } = useTranslation()
  const wiki = useWiki()
  const [open, setOpen] = useState(false)
  const cares = caresFor(wiki)
  return (
    <>
      {wiki.space.kept_by_ai && (
        <p className="mb-4 flex flex-wrap items-center gap-x-2 text-sm text-muted-foreground print:hidden">
          <Sparkles aria-hidden className="size-4 shrink-0" />
          {t('wiki.care.kept')}
          {cares && (
            <Button variant="link" size="sm" className="h-auto p-0" onClick={() => setOpen(true)}>
              {t('wiki.care.keptMore')}
            </Button>
          )}
        </p>
      )}
      {cares && <CareDialog open={open} onOpenChange={setOpen} />}
    </>
  )
}
