import { Link } from '@tanstack/react-router'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { formatDateTime } from '@/lib/format'
import { useViewerZone } from '../zone'
import { keptView } from './kept'
import { useDismissConflict, type Conflict } from './queries'

/** One kept version, read-only: what it held, when it was kept, the event that took
 *  the provider's version (or that the provider deleted it), and „Erledigt“. There is
 *  no way to restore it: she copies what she wants into the event herself. */
export function ConflictCard({ conflict }: { conflict: Conflict }) {
  const { t, i18n } = useTranslation()
  const id = useId()
  const zone = useViewerZone()
  const dismiss = useDismissConflict()
  const view = keptView(conflict.kept, i18n.language, zone, t)
  const title = view.title ?? t('calendar.conflicts.untitled')
  return (
    <article aria-labelledby={`${id}-title`} className="flex flex-col gap-3 rounded-lg border p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h2 id={`${id}-title`} className="text-base font-semibold break-words">
            {title}
          </h2>
          <p className="text-xs text-muted-foreground">
            {t('calendar.conflicts.keptAt', {
              when: formatDateTime(conflict.created_at, i18n.language, zone),
            })}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {conflict.event_id && (
            <Link
              to="/calendar"
              search={{ event: conflict.event_id }}
              className="text-sm font-medium underline underline-offset-4"
            >
              {t('calendar.conflicts.open')}
            </Link>
          )}
          <Button
            size="sm"
            variant="outline"
            disabled={dismiss.isPending}
            onClick={() => dismiss.mutate(conflict.id)}
          >
            {t('calendar.conflicts.done')}
          </Button>
        </div>
      </div>
      {conflict.remote_deleted && (
        <p className="text-sm text-muted-foreground">{t('calendar.conflicts.remoteDeleted')}</p>
      )}
      <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
        {view.rows.map((row) => (
          <div key={row.label} className="contents">
            <dt className="text-muted-foreground">{row.label}</dt>
            <dd className="break-words whitespace-pre-wrap">{row.value}</dd>
          </div>
        ))}
      </dl>
      {view.overrides.length > 0 && (
        <div className="flex flex-col gap-1">
          <h3 className="text-sm font-semibold">{t('calendar.conflicts.overrides')}</h3>
          <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
            {view.overrides.map((row) => (
              <div key={row.label} className="contents">
                <dt className="text-muted-foreground">{row.label}</dt>
                <dd>{row.value}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
      <SaveError error={dismiss.error} />
    </article>
  )
}
