import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { DriveAccountsOverview } from './DriveAccountsOverview'
import { DriveApps } from './DriveApps'
import { IntegrationSettingsForm } from './IntegrationSettingsForm'
import { MailApps } from './MailApps'
import { MailboxesOverview } from './MailboxesOverview'
import { useIntegrationSettings } from './queries'

/** The administration's integrations (`/admin/integrations`, `drive.manage` or
 *  `mail.manage`): the switches, and with `drive.manage` the Drive apps and the
 *  overview of Drive connections, with `mail.manage` the Gmail apps and the overview
 *  of mailboxes (M11 task 16). */
export function IntegrationsPage() {
  const { t } = useTranslation()
  const me = useMe()
  const mayDrive = me?.permissions.includes('drive.manage') ?? false
  const mayMail = me?.permissions.includes('mail.manage') ?? false
  const mayObsidian = me?.permissions.includes('obsidian.manage') ?? false
  const settings = useIntegrationSettings()
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('drive.admin.pageTitle')}
        description={t('drive.admin.pageDescription')}
      />
      <div className="section-grid">
        {settings.isPending ? (
          <LoadingState rows={3} />
        ) : settings.isError ? (
          <ErrorState error={settings.error} onRetry={() => void settings.refetch()} />
        ) : (
          <IntegrationSettingsForm
            settings={settings.data}
            mayDrive={mayDrive}
            mayMail={mayMail}
            mayObsidian={mayObsidian}
          />
        )}
        {mayDrive && (
          <div className="flex flex-col gap-6">
            <DriveApps />
            <DriveAccountsOverview />
          </div>
        )}
        {mayMail && (
          <div className="flex flex-col gap-6">
            <MailApps />
            <MailboxesOverview />
          </div>
        )}
      </div>
    </div>
  )
}
