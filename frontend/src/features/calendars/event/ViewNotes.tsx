import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import type { Occurrence } from '../queries'

/** The opened occurrence no longer exists as it was (deleted, or its series moved so
 *  that no occurrence holds its recurrence id): said in words, with a way out. */
export function Gone({ title, onClose }: { title: string; onClose: () => void }) {
  const { t } = useTranslation()
  return (
    <>
      <DialogHeader>
        <DialogTitle>{title}</DialogTitle>
        <DialogDescription className="sr-only">{t('calendar.view.gone')}</DialogDescription>
      </DialogHeader>
      <div role="alert" className="flex flex-col items-start gap-2 text-sm">
        <p>{t('calendar.view.gone')}</p>
        <Button type="button" variant="outline" size="sm" onClick={onClose}>
          {t('actions.close')}
        </Button>
      </div>
    </>
  )
}

export function Notes({
  occurrence,
  kind,
  cancelled,
}: {
  occurrence: Occurrence
  kind: string
  cancelled: boolean
}) {
  const { t } = useTranslation()
  return (
    <>
      {kind === 'override' ? (
        <p className="text-sm text-muted-foreground">{t('calendar.view.override')}</p>
      ) : (
        occurrence.recurring && (
          <p className="text-sm text-muted-foreground">{t('calendar.event.series')}</p>
        )
      )}
      {cancelled && <p className="text-sm font-medium">{t('calendar.event.cancelledNote')}</p>}
    </>
  )
}

/** Editing a series occurrence waits for the window to be read at its row's version
 *  (RC-M10a-5): said while it waits, and when the window failed (nothing opens). */
export function StepNote({ waiting, failed }: { waiting: boolean; failed: boolean }) {
  const { t } = useTranslation()
  if (failed)
    return (
      <p role="alert" className="text-sm text-destructive">
        {t('calendar.view.stepFailed')}
      </p>
    )
  return (
    <p role="status" className="text-sm text-muted-foreground">
      {waiting ? t('calendar.view.stepWaiting') : null}
    </p>
  )
}
