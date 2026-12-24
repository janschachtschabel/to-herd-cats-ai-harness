import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { NativeSelect } from '@/components/ui/native-select'
import { SaveError } from '@/features/shared/forms'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { modeChoices } from './modes'
import { PrivacyNote } from './PrivacyNote'
import { useLinkMutations, useRemoteCalendars, type LinkMode, type RemoteCalendar } from './queries'

/** „Kalender wählen“: the account's calendars at its provider, asked when the dialog
 *  opens (each ask counts), each linked in a mode its provider allows into a new
 *  calendar of my personal space. */
export function LinkPicker({
  accountId,
  open,
  onOpenChange,
}: {
  accountId: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>{t('calendar.accounts.picker.title')}</DialogTitle>
          <DialogDescription>{t('calendar.accounts.picker.description')}</DialogDescription>
        </DialogHeader>
        <PrivacyNote />
        {open && <RemoteList accountId={accountId} />}
      </DialogContent>
    </Dialog>
  )
}

function RemoteList({ accountId }: { accountId: string }) {
  const { t } = useTranslation()
  const remote = useRemoteCalendars(accountId)
  const modesHint = useId()
  if (remote.isPending) return <LoadingState rows={3} />
  if (remote.isError) return <ErrorState error={remote.error} onRetry={remote.refetch} />
  if (remote.items.length === 0) return <EmptyState text={t('calendar.accounts.picker.empty')} />
  return (
    <>
      <p id={modesHint} className="text-xs text-muted-foreground">
        {t('calendar.accounts.modesHint')}
      </p>
      <ul className="flex flex-col divide-y rounded-md border">
        {remote.items.map((calendar) => (
          <RemoteRow
            key={calendar.remote_id}
            accountId={accountId}
            calendar={calendar}
            modesHint={modesHint}
          />
        ))}
      </ul>
      <LoadMore
        hasMore={remote.hasMore}
        loading={remote.loadingMore}
        error={remote.moreError}
        onLoad={remote.loadMore}
      />
    </>
  )
}

function RemoteRow({
  accountId,
  calendar,
  modesHint,
}: {
  accountId: string
  calendar: RemoteCalendar
  modesHint: string
}) {
  const { t } = useTranslation()
  const choices = modeChoices(calendar.writable)
  const [mode, setMode] = useState<LinkMode>(choices[0] ?? 'read_only')
  const { link } = useLinkMutations()
  const linked = calendar.link_id !== null || link.isSuccess
  return (
    <li aria-label={calendar.name} className="flex flex-col gap-2 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <span className="font-medium break-words">{calendar.name}</span>
          {!calendar.writable && (
            <span className="ml-2 text-xs text-muted-foreground">
              {t('calendar.accounts.picker.readOnly')}
            </span>
          )}
        </div>
        {linked ? (
          <span className="text-sm text-muted-foreground">
            {t('calendar.accounts.picker.linked')}
          </span>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            <div className="w-64">
              <NativeSelect
                aria-label={t('calendar.accounts.modeFor', { name: calendar.name })}
                aria-describedby={modesHint}
                value={mode}
                onChange={(event) => setMode(event.target.value as LinkMode)}
              >
                {choices.map((choice) => (
                  <option key={choice} value={choice}>
                    {t(`calendar.accounts.modes.${choice}`)}
                  </option>
                ))}
              </NativeSelect>
            </div>
            <Button
              size="sm"
              disabled={link.isPending}
              onClick={() =>
                link.mutate({ accountId, body: { remote_id: calendar.remote_id, mode } })
              }
            >
              {t('calendar.accounts.picker.link')}
            </Button>
          </div>
        )}
      </div>
      <SaveError error={link.error} />
    </li>
  )
}
