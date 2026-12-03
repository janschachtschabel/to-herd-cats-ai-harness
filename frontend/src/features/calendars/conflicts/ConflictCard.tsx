import { Link } from '@tanstack/react-router'
import { useId, type Ref } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { formatDateTime } from '@/lib/format'
import { useViewerZone } from '../zone'
import { keptView, type KeptRow } from './kept'
import { useDismissConflict, type Conflict } from './queries'

/** One kept version, read-only: what it held, when it was kept, the event that took
 *  the provider's version (or that the provider deleted it), and „Erledigt“. There is
 *  no way to restore it: she copies what she wants into the event herself. Each
 *  changed occurrence is its own block of what differs from the series. `onDone` runs
 *  once it is dismissed (the page moves the focus on, R17-6). */
export function ConflictCard({
  conflict,
  headingRef,
  onDone,
}: {
  conflict: Conflict
  headingRef?: Ref<HTMLHeadingElement>
  onDone?: () => void
}) {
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
          <h2
            id={`${id}-title`}
            ref={headingRef}
            tabIndex={-1}
            className="text-base font-semibold break-words outline-none"
          >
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
            onClick={() => dismiss.mutate(conflict.id, { onSuccess: onDone })}
          >
            {t('calendar.conflicts.done')}
          </Button>
        </div>
      </div>
      {conflict.remote_deleted && (
        <p className="text-sm text-muted-foreground">{t('calendar.conflicts.remoteDeleted')}</p>
      )}
      <Rows rows={view.rows} />
      {view.overrides.length > 0 && (
        <div className="flex flex-col gap-2">
          <h3 className="text-sm font-semibold">{t('calendar.conflicts.overrides')}</h3>
          {view.overrides.map((occurrence) => (
            <section
              key={occurrence.label}
              aria-label={occurrence.label}
              className="flex flex-col gap-1 rounded-md border p-3"
            >
              <h4 className="text-sm font-medium">{occurrence.label}</h4>
              {occurrence.rows.length > 0 ? (
                <Rows rows={occurrence.rows} />
              ) : (
                <p className="text-sm text-muted-foreground">
                  {t('calendar.conflicts.sameAsSeries')}
                </p>
              )}
            </section>
          ))}
        </div>
      )}
      <SaveError error={dismiss.error} />
    </article>
  )
}

function Rows({ rows }: { rows: KeptRow[] }) {
  return (
    <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-sm">
      {rows.map((row) => (
        <div key={row.label} className="contents">
          <dt className="text-muted-foreground">{row.label}</dt>
          <dd className="break-words whitespace-pre-wrap">
            {row.value}
            {row.code && (
              <>
                {' '}
                <code className="rounded bg-muted px-1 text-xs break-all">{row.code}</code>
              </>
            )}
          </dd>
        </div>
      ))}
    </dl>
  )
}
