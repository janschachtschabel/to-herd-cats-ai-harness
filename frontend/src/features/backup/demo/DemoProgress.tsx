import { useTranslation } from 'react-i18next'
import { formatDateTime } from '@/lib/format'
import type { DemoLoad } from './queries'
import { STEPS, stepLabel } from './steps'

/** A load under way: its step, read out as it changes (`role="status"`). */
export function DemoProgress({ load }: { load: DemoLoad }) {
  const { t, i18n } = useTranslation()
  const at = STEPS.indexOf(load.step as (typeof STEPS)[number])
  return (
    <div role="status" className="rounded-lg border bg-muted/40 p-4 text-sm">
      <p className="font-medium">{t('backup.demo.progress.title')}</p>
      <p>
        {t('backup.demo.progress.step', {
          step: stepLabel(load.step, t),
          n: at < 0 ? '?' : at + 1,
          of: STEPS.length,
        })}
      </p>
      <p className="text-muted-foreground">
        {t('backup.demo.progress.started', {
          at: formatDateTime(load.started_at, i18n.language),
          name: load.requested_by.name,
        })}
      </p>
    </div>
  )
}
