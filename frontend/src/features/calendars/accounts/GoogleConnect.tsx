import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useGoogleConnect } from './mutations'
import { useCalendarApps } from './queries'

/** Google: the account is made through one of the organisation's calendar apps (asked
 *  which when there are several), then the browser goes to Google for the consent and
 *  comes back to this page. Without an app the administration is named. */
export function GoogleConnect() {
  const { t } = useTranslation()
  const apps = useCalendarApps()
  const connect = useGoogleConnect()
  const [chosen, setChosen] = useState<string | null>(null)
  if (apps.isPending) return <LoadingState rows={1} />
  if (apps.isError) return <ErrorState error={apps.error} onRetry={() => void apps.refetch()} />
  const first = apps.data[0]
  if (!first) {
    return <p className="text-sm text-muted-foreground">{t('calendar.accounts.google.noApp')}</p>
  }
  const appId = chosen ?? first.id
  return (
    <div className="flex flex-col gap-3">
      {apps.data.length > 1 && (
        <Field label={t('calendar.accounts.google.app')}>
          {(props) => (
            <NativeSelect {...props} value={appId} onChange={(e) => setChosen(e.target.value)}>
              {apps.data.map((app) => (
                <option key={app.id} value={app.id}>
                  {app.name}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      <p className="text-sm text-muted-foreground">{t('calendar.accounts.google.hint')}</p>
      <SaveError error={connect.error} />
      <div className="flex justify-end">
        <Button disabled={connect.isPending} onClick={() => connect.mutate(appId)}>
          {t('calendar.accounts.google.go')}
        </Button>
      </div>
    </div>
  )
}
