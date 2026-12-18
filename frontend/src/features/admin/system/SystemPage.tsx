import { useTranslation } from 'react-i18next'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { useSystemInfo } from './queries'
import { SettingRow } from './SettingRow'

/** `/admin/system` (plan Schlusspaket decision 15): the operator's settings, read only,
 *  for owners and admins (`audit.read`), each explained, with the variable to change
 *  it in the server's environment. */
export function SystemPage() {
  const { t } = useTranslation()
  const info = useSystemInfo()
  return (
    <div>
      <PageHeader title={t('system.title')} description={t('system.description')}>
        <p className="mt-2 text-sm text-muted-foreground">
          <HelpLink doc="configuration">{t('system.docs')}</HelpLink>
          {info.data && (
            <span className="ml-3">{t('system.version', { version: info.data.version })}</span>
          )}
        </p>
      </PageHeader>
      {info.isPending ? (
        <LoadingState rows={6} />
      ) : info.isError ? (
        <ErrorState error={info.error} onRetry={() => void info.refetch()} />
      ) : (
        info.data.groups.map((group) => (
          <section key={group.key} aria-labelledby={`system-${group.key}`} className="mb-8">
            <h2 id={`system-${group.key}`} className="mb-2 text-lg font-semibold">
              {t(`system.groups.${group.key}`)}
            </h2>
            <table className="w-full text-sm">
              <thead className="sr-only">
                <tr>
                  <th scope="col">{t('system.title')}</th>
                  <th scope="col">{t('system.variable')}</th>
                  <th scope="col">{t('system.value')}</th>
                </tr>
              </thead>
              <tbody>
                {group.settings.map((setting) => (
                  <SettingRow key={setting.name} setting={setting} />
                ))}
              </tbody>
            </table>
          </section>
        ))
      )}
    </div>
  )
}
