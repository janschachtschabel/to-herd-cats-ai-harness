import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { Field, SaveError } from '@/features/shared/forms'
import { useTypedVersion } from '@/features/shared/opened'
import { ApiError } from '@/lib/api'
import { useAccountMutations } from '../mutations'
import { useDriveApps, type DriveAccount } from '../queries'
import { stateText, whyText } from './words'

/** One connection: its name, state and why; for whoever manages it, connecting it again
 *  (the same Google account), renaming and disconnecting (its links keep their
 *  titles). `reconnects`: connecting again is allowed now (`drive.connect`, and the
 *  space's moderation for a space's). */
export function AccountRow({
  account,
  manages,
  reconnects,
}: {
  account: DriveAccount
  manages: boolean
  reconnects: boolean
}) {
  const { t } = useTranslation()
  const { reconnect, rename, disconnect } = useAccountMutations()
  const [renaming, setRenaming] = useState(false)
  const [asking, setAsking] = useState(false)
  const why = whyText(t, account)
  // A connection whose access is gone needs an app named to connect again.
  const needsApp =
    reconnect.error instanceof ApiError && reconnect.error.code === 'drive.app_required'
  return (
    <li aria-label={account.label} className="flex flex-col gap-2 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium break-words">{account.label}</p>
          <p className="text-xs text-muted-foreground">{stateText(t, account)}</p>
          {why && <p className="text-xs text-muted-foreground">{why}</p>}
        </div>
        {manages && (
          <div className="flex flex-wrap gap-2">
            {reconnects && account.state !== 'active' && !needsApp && (
              <Button
                size="sm"
                variant="outline"
                disabled={reconnect.isPending}
                onClick={() => reconnect.mutate({ account, appId: null })}
              >
                {t('drive.accounts.reconnect')}
              </Button>
            )}
            <Button size="sm" variant="outline" onClick={() => setRenaming((on) => !on)}>
              {t('drive.accounts.rename')}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
              {t('drive.accounts.disconnect')}
            </Button>
          </div>
        )}
      </div>
      {needsApp ? <ReconnectWithApp account={account} /> : <SaveError error={reconnect.error} />}
      {renaming && (
        <RenameForm
          account={account}
          pending={rename.isPending}
          error={rename.error}
          onSave={(label, version) =>
            rename.mutate(
              { account: { ...account, version }, label },
              { onSuccess: () => setRenaming(false) },
            )
          }
          onCancel={() => {
            rename.reset()
            setRenaming(false)
          }}
        />
      )}
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) disconnect.reset()
        }}
        title={t('drive.accounts.disconnectTitle', { label: account.label })}
        text={t('drive.accounts.disconnectText')}
        confirmLabel={t('drive.accounts.disconnect')}
        destructive
        pending={disconnect.isPending}
        error={disconnect.error}
        onConfirm={() => disconnect.mutate(account, { onSuccess: () => setAsking(false) })}
      />
    </li>
  )
}

function ReconnectWithApp({ account }: { account: DriveAccount }) {
  const { t } = useTranslation()
  const apps = useDriveApps()
  const { reconnect } = useAccountMutations()
  const [chosen, setChosen] = useState<string | null>(null)
  const appId = chosen ?? apps.data?.[0]?.id ?? null
  if (!apps.data) return null
  if (!appId) return <p className="text-sm text-muted-foreground">{t('drive.accounts.noApp')}</p>
  return (
    <div className="flex flex-wrap items-end gap-2">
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
      <Button
        size="sm"
        disabled={reconnect.isPending}
        onClick={() => reconnect.mutate({ account, appId })}
      >
        {t('drive.accounts.reconnect')}
      </Button>
      <SaveError error={reconnect.error} />
    </div>
  )
}

function RenameForm({
  account,
  pending,
  error,
  onSave,
  onCancel,
}: {
  account: DriveAccount
  pending: boolean
  error: unknown
  onSave: (label: string, version: number) => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const [label, setLabel] = useState(account.label)
  const live = { value: account.label, version: account.version }
  const [opened] = useState(live)
  const version = useTypedVersion(opened, live, error)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (label.trim()) onSave(label.trim(), version)
  }
  return (
    <form className="flex flex-col gap-2" onSubmit={submit}>
      <Field label={t('drive.accounts.label')} hint={t('drive.accounts.labelHint')}>
        {(props) => (
          <Input
            {...props}
            maxLength={120}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
        )}
      </Field>
      <SaveError error={error} />
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={pending || !label.trim()}>
          {t('actions.save')}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
      </div>
    </form>
  )
}
