import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useConnectDrive } from '../mutations'
import { useDriveApps } from '../queries'

/** Connecting Google Drive through one of the organisation's Drive apps (asked which
 *  when there are several), then on to Google for the consent; it comes back to
 *  `/drive/connected`. Without an app the administration is named. `spaceId`: the
 *  space's connection (`drive.moderate`), else her own. */
export function ConnectDrive({ spaceId = null }: { spaceId?: string | null }) {
  const { t } = useTranslation()
  const apps = useDriveApps()
  const connect = useConnectDrive(spaceId)
  const [chosen, setChosen] = useState<string | null>(null)
  if (apps.isPending) return <LoadingState rows={1} />
  if (apps.isError) return <ErrorState error={apps.error} onRetry={() => void apps.refetch()} />
  const first = apps.data[0]
  if (!first) return <p className="text-sm text-muted-foreground">{t('drive.accounts.noApp')}</p>
  const appId = chosen ?? first.id
  return (
    <div className="flex flex-col gap-3">
      {apps.data.length > 1 && (
        <Field label={t('drive.accounts.app')}>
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
          variant="outline"
          size="sm"
          disabled={connect.isPending}
          onClick={() => connect.mutate(appId)}
        >
          {spaceId ? t('drive.accounts.connectSpace') : t('drive.accounts.connect')}
        </Button>
      </div>
    </div>
  )
}
