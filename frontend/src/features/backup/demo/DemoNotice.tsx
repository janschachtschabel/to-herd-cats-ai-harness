import { RotateCcw } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { codeText } from '@/lib/errors'
import { formatDateTime } from '@/lib/format'
import type { DemoLoad } from './queries'
import { stepLabel } from './steps'

/** How the last load ended: done (with the agents made or skipped), failed (its code in
 *  words and the step) or interrupted; and the way back to the archive made before.
 *  One whose backup before it was restored (`restored`, review RM-9) left nothing: a
 *  neutral note, no alert and no way back. */
export function DemoNotice({
  load,
  onReplace,
}: {
  load: DemoLoad
  onReplace: (archive: string) => void
}) {
  const { t, i18n } = useTranslation()
  const step = stepLabel(load.step, t)
  const reason = load.error_code ? codeText(t, load.error_code) || load.error_code : ''
  const archive = load.archive
  if (load.state === 'restored') {
    return (
      <p className="rounded-md border px-4 py-3 text-sm text-muted-foreground">
        {t('backup.demo.restored')}
      </p>
    )
  }
  return (
    <Alert variant={load.state === 'done' ? 'default' : 'destructive'}>
      <AlertDescription className="flex flex-col gap-2 text-foreground">
        {load.state === 'done' ? (
          <>
            <p className="font-medium">
              {t('backup.demo.done', {
                at: formatDateTime(load.finished_at ?? load.started_at, i18n.language),
              })}
            </p>
            {load.agents && <p>{t(`backup.demo.agents.${load.agents}`)}</p>}
          </>
        ) : load.state === 'failed' ? (
          <p>{t('backup.demo.failed', { step, reason })}</p>
        ) : (
          <p>{t('backup.demo.interrupted', { step })}</p>
        )}
        {archive && (
          <>
            <p className="text-muted-foreground">{t('backup.demo.wayBack', { name: archive })}</p>
            <div>
              <Button variant="outline" size="sm" onClick={() => onReplace(archive)}>
                <RotateCcw aria-hidden />
                {t('backup.demo.replace')}
              </Button>
            </div>
          </>
        )}
      </AlertDescription>
    </Alert>
  )
}
