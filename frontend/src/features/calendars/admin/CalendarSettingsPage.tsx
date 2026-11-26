import { useTranslation } from 'react-i18next'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { CalendarSettingsForm } from './CalendarSettingsForm'
import { useCalendarSettings } from './queries'

/** The administration's calendar page (`calendar.manage`, `/admin/calendar`). */
export function CalendarSettingsPage() {
  const { t } = useTranslation()
  const settings = useCalendarSettings()
  return (
    <div>
      <PageHeader title={t('calendar.admin.pageTitle')} />
      {settings.isPending ? (
        <LoadingState rows={3} />
      ) : settings.isError ? (
        <ErrorState error={settings.error} onRetry={() => void settings.refetch()} />
      ) : (
        <CalendarSettingsForm settings={settings.data} />
      )}
    </div>
  )
}
