import { useTranslation } from 'react-i18next'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import type { Calendar } from '../queries'
import { useCalendarMutations, useReloadCalendars } from './queries'

/** Archiving takes the calendar out of every list for everyone and deletes its events
 *  for everyone, invitations included (review M10c-C-2/C-3; a subscription ends). It names the version the list holds; after a 409 the list is
 *  loaded again and one confirms once more. A default calendar is never offered. */
export function ArchiveCalendarDialog({
  calendar,
  label,
  open,
  onOpenChange,
}: {
  calendar: Calendar
  label: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const { archive } = useCalendarMutations()
  const reload = useReloadCalendars()
  return (
    <ConfirmDialog
      open={open}
      onOpenChange={(next) => {
        onOpenChange(next)
        archive.reset()
      }}
      title={t('calendar.manage.archiveTitle', { name: label })}
      text={
        calendar.kind === 'subscription'
          ? t('calendar.manage.archiveSubscriptionText')
          : t('calendar.manage.archiveText')
      }
      confirmLabel={t('calendar.manage.archive')}
      destructive
      pending={archive.isPending}
      error={archive.error}
      errorView={
        <SaveError
          error={archive.error}
          onReload={() => {
            // When the calendars cannot be read, the conflict stays and says so.
            void reload().then(archive.reset, () => undefined)
          }}
        />
      }
      onConfirm={() =>
        archive.mutate(
          { id: calendar.id, version: calendar.version },
          { onSuccess: () => onOpenChange(false) },
        )
      }
    />
  )
}
