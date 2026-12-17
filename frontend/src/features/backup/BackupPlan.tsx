import { CalendarClock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useSystemInfo } from '@/features/admin/system/queries'
import { dailyAt, settingOf } from './plan'

/** When the worker backs up on its own, how many archives stay and whether a copy goes
 *  offsite (Task 7's BK1): the operator sets these, so the page reads them from
 *  `/api/admin/system` (owners hold `audit.read`) and says nothing while it loads. */
export function BackupPlan() {
  const { t } = useTranslation()
  const info = useSystemInfo().data
  if (!info) return null
  const cron = String(settingOf(info, 'HERD_BACKUP_SCHEDULE')?.value ?? '')
  const at = dailyAt(cron)
  const keep = (name: string) => String(settingOf(info, name)?.value ?? 0)
  const offsite = settingOf(info, 'HERD_BACKUP_OFFSITE_REPOSITORY')?.shown === 'set'
  return (
    <aside
      aria-label={t('backup.plan.title')}
      className="mb-6 flex gap-3 rounded-lg border bg-muted/40 p-4 text-sm"
    >
      <CalendarClock className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden />
      <div className="flex flex-col gap-1 text-muted-foreground">
        <p>{at ? t('backup.plan.daily', { at }) : t('backup.plan.cron', { cron })}</p>
        <p>
          {t('backup.plan.keep', {
            daily: keep('HERD_BACKUP_KEEP_DAILY'),
            weekly: keep('HERD_BACKUP_KEEP_WEEKLY'),
            monthly: keep('HERD_BACKUP_KEEP_MONTHLY'),
          })}
        </p>
        <p>{offsite ? t('backup.plan.offsiteOn') : t('backup.plan.offsiteOff')}</p>
      </div>
    </aside>
  )
}
