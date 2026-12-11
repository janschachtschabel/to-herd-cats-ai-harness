import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useConnectGmail } from '../mutations'
import { useMailApps } from '../queries'

/** Connecting Gmail through one of the organisation's mail apps (asked which when
 *  there are several), then on to Google for the consent; it comes back to
 *  `/mail/connected`. Without an app the administration is named. `spaceId`: a team
 *  mailbox (`mail.moderate`), else her own. */
export function ConnectGmail({ spaceId = null }: { spaceId?: string | null }) {
  const { t } = useTranslation()
  const apps = useMailApps()
  const connect = useConnectGmail(spaceId)
  const [chosen, setChosen] = useState<string | null>(null)
  if (apps.isPending) return <LoadingState rows={1} />
  if (apps.isError) return <ErrorState error={apps.error} onRetry={() => void apps.refetch()} />
  const first = apps.data[0]
  if (!first) return <p className="text-sm text-muted-foreground">{t('mail.mailboxes.noApp')}</p>
  const appId = chosen ?? first.id
  return (
    <div className="flex flex-col gap-2">
      {apps.data.length > 1 && (
        <Field label={t('mail.mailboxes.app')}>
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
      <SaveError error={connect.error} />
      <div>
        <Button
          size="sm"
          variant="outline"
          disabled={connect.isPending}
          onClick={() => connect.mutate({ appId, label: null })}
        >
          {t('mail.mailboxes.connectGmail')}
        </Button>
      </div>
    </div>
  )
}
