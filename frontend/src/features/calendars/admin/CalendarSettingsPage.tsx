import { useTranslation } from 'react-i18next'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { AccountOverview } from './AccountOverview'
import { CalendarApps } from './CalendarApps'
import { CalendarSettingsForm } from './CalendarSettingsForm'
import { useCalendarSettings } from './queries'

/** The administration's calendar page (`calendar.manage`, `/admin/calendar`): the
 *  switches, the Google apps people connect through and the accounts' overview. */
export function CalendarSettingsPage() {
  const { t } = useTranslation()
  const settings = useCalendarSettings()
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('calendar.admin.pageTitle')}
        description={t('calendar.admin.pageDescription')}
      />
      <div className="section-grid">
        {settings.isPending ? (
          <LoadingState rows={3} />
        ) : settings.isError ? (
          <ErrorState error={settings.error} onRetry={() => void settings.refetch()} />
        ) : (
          <CalendarSettingsForm settings={settings.data} />
        )}
        <CalendarApps />
      </div>
      <AccountOverview />
    </div>
  )
}
