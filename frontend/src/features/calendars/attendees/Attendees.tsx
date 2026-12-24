import { Download } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { hasPermission, useMe } from '@/features/auth/queries'
import { FormActions, SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useSetAttendees } from '../event/queries'
import type { StoredEvent } from '../event/form'
import { AttendeeEditor } from './AttendeeEditor'
import { AttendeeList } from './AttendeeList'
import { attendeeIn, draftOf, type Draft } from './draft'
import { eventIcsUrl, type Attendee } from './queries'

/** The attendees of an event one sees in full; with `canEdit` the list can be changed
 *  and saved as a whole at the event's version (on a series it reaches every
 *  occurrence, `seriesHint`). */
export function Attendees({
  event,
  attendees,
  canEdit,
  series,
}: {
  event: StoredEvent
  attendees: {
    data: Attendee[] | undefined
    isPending: boolean
    isFetching: boolean
    isSuccess: boolean
    error: unknown
    refetch: () => Promise<{ data: Attendee[] | undefined; isSuccess: boolean }>
  }
  canEdit: boolean
  series: boolean
}) {
  const { t } = useTranslation()
  const me = useMe()
  const set = useSetAttendees()
  // The list being edited and the version it was opened at: it is saved as a whole, so a
  // colleague's change meanwhile must be a conflict (AU5-4).
  const [opened, setOpened] = useState<{ drafts: Draft[]; version: number } | null>(null)
  const [typing, setTyping] = useState(false)
  const [unsent, setUnsent] = useState(false)
  if (attendees.isPending) return <LoadingState rows={2} />
  if (attendees.error)
    return <ErrorState error={attendees.error} onRetry={() => void attendees.refetch()} />
  const stored = (attendees.data ?? []).map(draftOf)
  // A list still being read may be older than the event: it is read again, so it is
  // never older than the version it is saved at.
  const open = async () => {
    const { version } = event
    const list = attendees.isFetching ? await attendees.refetch() : attendees
    if (list.isSuccess && list.data) setOpened({ drafts: list.data.map(draftOf), version })
  }
  const close = () => {
    set.reset()
    setOpened(null)
    setTyping(false)
    setUnsent(false)
  }
  if (opened === null)
    return (
      <div className="flex flex-col gap-2">
        <AttendeeList attendees={stored} />
        {stored.some((attendee) => attendee.delivery === 'not_sent') && (
          <div>
            <Button type="button" size="sm" variant="ghost" asChild>
              <a href={eventIcsUrl(event.id)} download>
                <Download aria-hidden />
                {t('calendar.attendees.downloadIcs')}
              </a>
            </Button>
          </div>
        )}
        {canEdit && (
          <div>
            <Button type="button" size="sm" variant="outline" onClick={() => void open()}>
              {t('calendar.attendees.edit')}
            </Button>
          </div>
        )}
      </div>
    )
  const save = () => {
    if (typing) return setUnsent(true)
    set.mutate(
      {
        eventId: event.id,
        version: opened.version,
        attendees: opened.drafts.map(attendeeIn),
      },
      { onSuccess: close },
    )
  }
  return (
    <section className="flex flex-col gap-3" aria-label={t('calendar.attendees.edit')}>
      <h3 className="text-sm font-medium">{t('calendar.attendees.title')}</h3>
      {series && (
        <p className="text-xs text-muted-foreground">{t('calendar.attendees.seriesHint')}</p>
      )}
      <AttendeeEditor
        value={opened.drafts}
        onChange={(drafts) => setOpened({ ...opened, drafts })}
        canSearch={hasPermission(me, 'directory.read')}
        onTyping={(now) => {
          setTyping(now)
          if (!now) setUnsent(false)
        }}
      />
      {unsent && typing && (
        <p role="alert" className="text-sm text-destructive">
          {t('calendar.attendees.unsent')}
        </p>
      )}
      <SaveError
        error={set.error}
        onReload={() => {
          set.reset()
          void open()
        }}
      />
      <FormActions>
        <Button type="button" variant="outline" onClick={close}>
          {t('actions.cancel')}
        </Button>
        <Button type="button" disabled={set.isPending} onClick={save}>
          {t('calendar.attendees.save')}
        </Button>
      </FormActions>
    </section>
  )
}
