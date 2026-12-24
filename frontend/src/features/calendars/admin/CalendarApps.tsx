import type { TFunction } from 'i18next'
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Callback } from '@/features/admin/oidc/Callback'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { ApiError } from '@/lib/api'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { useAdminCalendar, useCalendarAppMutations, type CalendarApp } from './appsQueries'
import { GoogleAppDialog } from './GoogleAppDialog'
import { GoogleAppEditDialog } from './GoogleAppEditDialog'

/** „Google-Apps“: the OAuth clients people connect their Google calendars through,
 *  each with the callback to register at Google (copied with one press), made from
 *  the template, changed in place (a new client secret, M10b-C-4) and removed at their
 *  version. */
export function CalendarApps() {
  const { t } = useTranslation()
  const id = useId()
  const { apps } = useAdminCalendar()
  const [creating, setCreating] = useState(false)
  return (
    <section
      aria-labelledby={`${id}-title`}
      className="flex max-w-2xl flex-col gap-3 rounded-lg border p-4"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 id={`${id}-title`} className="text-base font-semibold">
            {t('calendar.admin.apps.title')}
          </h2>
          <p className="text-sm text-muted-foreground">{t('calendar.admin.apps.hint')}</p>
        </div>
        <Button size="sm" onClick={() => setCreating(true)}>
          {t('calendar.admin.apps.create')}
        </Button>
      </div>
      {apps.isPending ? (
        <LoadingState rows={1} />
      ) : apps.isError ? (
        <ErrorState error={apps.error} onRetry={() => void apps.refetch()} />
      ) : apps.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('calendar.admin.apps.empty')}</p>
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
      <GoogleAppDialog open={creating} onOpenChange={setCreating} />
    </section>
  )
}

function AppRow({ app }: { app: CalendarApp }) {
  const { t } = useTranslation()
  const { remove, reload } = useCalendarAppMutations()
  // An app in use is refused in the calendar's words: a person's account uses it, no
  // connector or server (R17-9), counted where the refusal says how many (M10b-C-4);
  // a stale version offers the fresh one (R17-2).
  const inUse = remove.error instanceof ApiError && remove.error.code === 'oauth_client.in_use'
  const [asking, setAsking] = useState(false)
  const [editing, setEditing] = useState(false)
  return (
    <li aria-label={app.name} className="flex flex-col gap-2 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium break-words">{app.name}</p>
          <p className="text-xs break-all text-muted-foreground">
            {t('calendar.admin.apps.clientId', { id: app.client_id })}
          </p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => setEditing(true)}>
            {t('calendar.admin.apps.editItem')}
          </Button>
          <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
            {t('calendar.admin.apps.removeItem')}
          </Button>
        </div>
      </div>
      <Callback url={app.callback_url} copyLabel={t('calendar.admin.apps.copy')} />
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) remove.reset()
        }}
        title={t('calendar.admin.apps.removeTitle', { name: app.name })}
        text={t('calendar.admin.apps.removeText')}
        confirmLabel={t('calendar.admin.apps.remove')}
        destructive
        pending={remove.isPending}
        error={remove.error}
        errorView={
          inUse ? (
            <p role="alert" className="text-sm font-medium text-destructive">
              {inUseText(t, remove.error)}
            </p>
          ) : (
            <SaveError
              error={remove.error}
              onReload={() => {
                remove.reset()
                reload()
              }}
            />
          )
        }
        onConfirm={() => remove.mutate(app, { onSuccess: () => setAsking(false) })}
      />
      <GoogleAppEditDialog app={app} open={editing} onOpenChange={setEditing} />
    </li>
  )
}

/** How many accounts hold the app, from the refusal's `details.accounts` (a count
 *  only), and that their people disconnect them; without a count, in general words. */
function inUseText(t: TFunction, error: unknown): string {
  const count = error instanceof ApiError ? error.details?.accounts : undefined
  return typeof count === 'number' && Number.isInteger(count) && count > 0
    ? t('calendar.admin.apps.inUseCount', { count })
    : t('calendar.admin.apps.inUse')
}
