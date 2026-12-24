import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Callback } from '@/features/admin/oidc/Callback'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { ApiError } from '@/lib/api'
import { MailAppDialog } from './MailAppDialog'
import { useAdminMail, useAdminMailMutations, type MailAppAdmin } from './mailQueries'

/** The Gmail apps: the OAuth clients people and spaces connect Gmail through (scopes
 *  `gmail.readonly gmail.send`), each with the callback to register at Google, made
 *  from the template and removed at their version. */
export function MailApps() {
  const { t } = useTranslation()
  const id = useId()
  const { apps } = useAdminMail()
  const [creating, setCreating] = useState(false)
  return (
    <section
      aria-labelledby={`${id}-title`}
      className="flex max-w-2xl flex-col gap-3 rounded-lg border p-4"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 id={`${id}-title`} className="text-base font-semibold">
            {t('mail.admin.apps.title')}
          </h2>
          <p className="text-sm text-muted-foreground">{t('mail.admin.apps.hint')}</p>
        </div>
        <Button size="sm" onClick={() => setCreating(true)}>
          {t('mail.admin.apps.create')}
        </Button>
      </div>
      {apps.isPending ? (
        <LoadingState rows={1} />
      ) : apps.isError ? (
        <ErrorState error={apps.error} onRetry={() => void apps.refetch()} />
      ) : apps.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('mail.admin.apps.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {apps.items.map((app) => (
            <AppRow key={app.id} app={app} />
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={apps.hasMore}
        loading={apps.loadingMore}
        error={apps.moreError}
        onLoad={apps.loadMore}
      />
      <MailAppDialog open={creating} onOpenChange={setCreating} />
    </section>
  )
}

function AppRow({ app }: { app: MailAppAdmin }) {
  const { t } = useTranslation()
  const { removeApp, reloadApps } = useAdminMailMutations()
  const [asking, setAsking] = useState(false)
  const inUse =
    removeApp.error instanceof ApiError && removeApp.error.code === 'oauth_client.in_use'
  return (
    <li aria-label={app.name} className="flex flex-col gap-2 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium break-words">{app.name}</p>
          <p className="text-xs break-all text-muted-foreground">
            {t('mail.admin.apps.clientIdOf', { id: app.client_id })}
          </p>
        </div>
        <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
          {t('mail.admin.apps.remove')}
        </Button>
      </div>
      <Callback url={app.callback_url} copyLabel={t('mail.admin.apps.copy')} />
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) removeApp.reset()
        }}
        title={t('mail.admin.apps.removeTitle', { name: app.name })}
        text={t('mail.admin.apps.removeText')}
        confirmLabel={t('mail.admin.apps.remove')}
        destructive
        pending={removeApp.isPending}
        error={removeApp.error}
        errorView={
          inUse ? (
            <p role="alert" className="text-sm font-medium text-destructive">
              {t('mail.admin.apps.inUse')}
            </p>
          ) : (
            <SaveError
              error={removeApp.error}
              onReload={() => {
                removeApp.reset()
                reloadApps()
              }}
            />
          )
        }
        onConfirm={() => removeApp.mutate(app, { onSuccess: () => setAsking(false) })}
      />
    </li>
  )
}
