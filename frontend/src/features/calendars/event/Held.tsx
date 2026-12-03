import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import type { Schemas } from '@/lib/api'
import { codeText } from '@/lib/errors'
import { SaveError } from '@/features/shared/forms'
import type { StoredEvent } from './form'
import { useChangeEvent } from './queries'

/** Why an event of a linked calendar takes only „busy“, her answer and her reminders
 *  here (I12, R14-3): organised by someone else at the provider, or read there only in
 *  part. */
export type Held = 'event.organised_elsewhere' | 'calendar_sync.lossy_read'

const HELD: readonly Held[] = ['event.organised_elsewhere', 'calendar_sync.lossy_read']

/** `EventOut.held` (module review M10b, C-1; the server fills it only for full sight,
 *  else null). Read through here, so an unknown value counts as none. */
export function heldOf(
  event: Pick<Schemas['EventOut'], 'id'> & { held?: string | null | undefined },
): Held | null {
  const held = event.held
  return HELD.find((code) => code === held) ?? null
}

/** What she may still change of a held event: whether it makes her busy. Saved at
 *  once on the opened row (a series: all its occurrences, as the form's „Als belegt
 *  zeigen“ would), at its version; a 409 is said and the row is read again. */
export function HeldBusy({
  event,
  held,
  series,
}: {
  event: StoredEvent
  held: Held
  series: boolean
}) {
  const { t } = useTranslation()
  const id = useId()
  const change = useChangeEvent()
  const toggle = () =>
    change.mutate({
      target: { eventId: event.id, version: event.version, scope: 'all', base: event },
      body: { version: event.version, busy: !event.busy },
    })
  return (
    <section aria-labelledby={`${id}-held`} className="flex flex-col gap-2">
      <p id={`${id}-held`} className="text-sm text-muted-foreground">
        {codeText(t, held)}
      </p>
      <label className="flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          className="mt-0.5 size-4 accent-primary"
          checked={event.busy}
          disabled={change.isPending}
          aria-describedby={`${id}-hint`}
          onChange={toggle}
        />
        <span>{t('calendar.form.busy')}</span>
      </label>
      <p id={`${id}-hint`} className="text-xs text-muted-foreground">
        {series ? t('calendar.view.heldBusySeries') : t('calendar.form.busyHint')}
      </p>
      <SaveError error={change.error} onReload={() => change.reset()} />
    </section>
  )
}
