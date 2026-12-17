import { CalendarClock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useSystemInfo } from '@/features/admin/system/queries'
import { dailyAt, settingOf } from './plan'

/** When the backup service backs up on its own and how many archives stay (Task 7's
 *  BK1): the operator sets these and the shipped stacks give them to the API too, so
 *  the page reads them from `/api/admin/system` (owners hold `audit.read`) and says
 *  nothing while it loads. Whether a copy goes offsite only the backup service knows
 *  (its own environment), so the page says where that is set (review RM-1). */
export function BackupPlan() {
  const { t } = useTranslation()
  const info = useSystemInfo().data
  if (!info) return null
  const cron = String(settingOf(info, 'HERD_BACKUP_SCHEDULE')?.value ?? '')
  const at = dailyAt(cron)
  const keep = (name: string) => String(settingOf(info, name)?.value ?? 0)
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
        <p>{t('backup.plan.offsite')}</p>
      </div>
    </aside>
  )
}
