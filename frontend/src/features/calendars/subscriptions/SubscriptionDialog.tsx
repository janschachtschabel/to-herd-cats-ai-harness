import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { Field, FormActions, isConflict } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useSubscriptionMutations, useSubscriptions, type Subscription } from './queries'
import { SubscriptionError } from './SubscriptionError'
import { SubscriptionFacts } from './SubscriptionFacts'

/** One subscription calendar's subscription (`calendar.moderate`): its state, fetch
 *  now, pause or resume, a new address, end it. Every change names the version the
 *  list holds; after a 409 the list is loaded again. */
export function SubscriptionDialog({
  calendarId,
  spaceId,
  label,
  open,
  onOpenChange,
}: {
  calendarId: string
  spaceId: string
  label: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('calendar.subscriptions.title', { name: label })}</DialogTitle>
          <DialogDescription>{t('calendar.subscriptions.description')}</DialogDescription>
        </DialogHeader>
        {open && (
          <Panel
            calendarId={calendarId}
            spaceId={spaceId}
            label={label}
            onClose={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function Panel({
  calendarId,
  spaceId,
  label,
  onClose,
}: {
  calendarId: string
  spaceId: string
  label: string
  onClose: () => void
}) {
  const { t } = useTranslation()
  const list = useSubscriptions(spaceId)
  const subscription = list.items.find((each) => each.calendar_id === calendarId)
  if (list.isPending) return <LoadingState rows={3} />
  if (list.isError && !(list.moreError && subscription)) {
    return <ErrorState error={list.error} onRetry={list.moreError ? list.loadMore : list.refetch} />
  }
  if (!subscription) {
    return <p className="text-sm text-muted-foreground">{t('calendar.subscriptions.gone')}</p>
  }
  return (
    <Actions
      subscription={subscription}
      spaceId={spaceId}
      label={label}
      onReload={list.refetch}
      onClose={onClose}
    />
  )
}

function Actions({
  subscription,
  spaceId,
  label,
  onReload,
  onClose,
}: {
  subscription: Subscription
  spaceId: string
  label: string
  onReload: () => void
  onClose: () => void
}) {
  const { t } = useTranslation()
  const { update, fetchNow, remove } = useSubscriptionMutations(spaceId)
  // The new address and the version it is typed against; one's own pause or fetch
  // meanwhile takes it along (`moved`), null (after a conflict) is the live one.
  const [address, setAddress] = useState<{ url: string; version: number | null } | null>(null)
  const moved = (saved: Subscription) =>
    setAddress((was) => was && { ...was, version: saved.version })
  const [ending, setEnding] = useState(false)
  const { id, version } = subscription
  const paused = subscription.paused_at !== null
  const reload = () => {
    setAddress((was) => was && { ...was, version: null })
    update.reset()
    fetchNow.reset()
    onReload()
  }
  const saveAddress = (event: FormEvent) => {
    event.preventDefault()
    if (!address?.url.trim()) return
    const at = isConflict(update.error) ? version : (address.version ?? version)
    update.mutate(
      { id, body: { url: address.url.trim(), version: at } },
      { onSuccess: () => setAddress(null) },
    )
  }
  return (
    <div className="flex flex-col gap-4">
      <SubscriptionFacts subscription={subscription} />
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="outline"
          disabled={fetchNow.isPending}
          onClick={() => fetchNow.mutate(id, { onSuccess: moved })}
        >
          {t('calendar.subscriptions.fetchNow')}
        </Button>
        <Button
          type="button"
          variant="outline"
          disabled={update.isPending}
          onClick={() =>
            update.mutate({ id, body: { paused: !paused, version } }, { onSuccess: moved })
          }
        >
          {paused ? t('calendar.subscriptions.resume') : t('calendar.subscriptions.pause')}
        </Button>
        {address === null && (
          <Button type="button" variant="outline" onClick={() => setAddress({ url: '', version })}>
            {t('calendar.subscriptions.changeAddress')}
          </Button>
        )}
        <Button type="button" variant="outline" onClick={() => setEnding(true)}>
          {t('calendar.subscriptions.endItem')}
        </Button>
      </div>
      <p role="status" className="min-h-5 text-sm text-muted-foreground">
        {fetchNow.isSuccess ? t('calendar.subscriptions.fetchQueued') : null}
      </p>
      {address !== null && (
        <form onSubmit={saveAddress} className="flex flex-col gap-3">
          <Field
            label={t('calendar.subscriptions.newUrl')}
            hint={t('calendar.subscriptions.urlHint')}
          >
            {(props) => (
              <Input
                {...props}
                inputMode="url"
                autoComplete="off"
                spellCheck={false}
                value={address.url}
                onChange={(event) => setAddress({ ...address, url: event.target.value })}
              />
            )}
          </Field>
          <FormActions>
            <Button type="button" variant="outline" onClick={() => setAddress(null)}>
              {t('actions.cancel')}
            </Button>
            <Button type="submit" disabled={update.isPending || !address.url.trim()}>
              {t('calendar.subscriptions.saveAddress')}
            </Button>
          </FormActions>
        </form>
      )}
      <SubscriptionError error={update.error ?? fetchNow.error} onReload={reload} />
      <ConfirmDialog
        open={ending}
        onOpenChange={(next) => {
          setEnding(next)
          remove.reset()
        }}
        title={t('calendar.subscriptions.endTitle', { name: label })}
        text={t('calendar.subscriptions.endText')}
        confirmLabel={t('calendar.subscriptions.end')}
        destructive
        pending={remove.isPending}
        error={remove.error}
        errorView={<SubscriptionError error={remove.error} onReload={reload} />}
        onConfirm={() => remove.mutate({ id, version }, { onSuccess: onClose })}
      />
    </div>
  )
}
