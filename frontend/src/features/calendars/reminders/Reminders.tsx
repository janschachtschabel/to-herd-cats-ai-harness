import { Plus, X } from 'lucide-react'
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { useReminders, useSetReminders } from './queries'
import { MAX_REMINDERS, nextFree, PRESETS, reminderText } from './wording'

/** One's own reminders of an event (plan M10 decision 8, task 12a): at most three,
 *  each a time before every occurrence, delivered to the activity. They belong to the
 *  person, not the event: anyone with the event in her lists sets her own, and saving
 *  leaves the event's version as it is (but names it: a 409 reloads the event). An
 *  event outside one's lists (404) has no section. */
export function Reminders({ event }: { event: { id: string; version: number } }) {
  const { t } = useTranslation()
  const headingId = useId()
  const stored = useReminders(event.id)
  const save = useSetReminders(event.id)
  const [draft, setDraft] = useState<number[] | null>(null)
  if (stored.isError && stored.error instanceof ApiError && stored.error.status === 404) return null
  const minutes = draft ?? stored.data ?? []
  const edit = (next: number[]) => {
    save.reset()
    setDraft(next)
  }
  const free = nextFree(minutes)
  const conflict = save.error instanceof ApiError && save.error.isVersionConflict

  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-2">
      <h3 id={headingId} className="text-sm font-medium">
        {t('calendar.reminders.title')}
      </h3>
      <p className="text-xs text-muted-foreground">{t('calendar.reminders.hint')}</p>
      {stored.isPending ? (
        <p className="text-sm text-muted-foreground">{t('states.loading')}</p>
      ) : stored.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {errorMessage(t, stored.error)}
        </p>
      ) : (
        <>
          {minutes.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t('calendar.reminders.none')}</p>
          ) : (
            <ul className="flex flex-col gap-1.5">
              {minutes.map((value, index) => {
                const others = minutes.filter((_, i) => i !== index)
                const options = [...new Set([...PRESETS, value])]
                  .filter((m) => !others.includes(m))
                  .sort((a, b) => a - b)
                const n = index + 1
                return (
                  <li key={index} className="flex items-center gap-2">
                    <NativeSelect
                      aria-label={t('calendar.reminders.row', { n })}
                      value={String(value)}
                      onChange={(e) =>
                        edit(minutes.map((m, i) => (i === index ? Number(e.target.value) : m)))
                      }
                    >
                      {options.map((m) => (
                        <option key={m} value={m}>
                          {reminderText(t, m)}
                        </option>
                      ))}
                    </NativeSelect>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      aria-label={t('calendar.reminders.remove', { n })}
                      onClick={() => edit(minutes.filter((_, i) => i !== index))}
                    >
                      <X aria-hidden />
                    </Button>
                  </li>
                )
              })}
            </ul>
          )}
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={minutes.length >= MAX_REMINDERS || free === null}
              onClick={() => free !== null && edit([...minutes, free])}
            >
              <Plus aria-hidden />
              {t('calendar.reminders.add')}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={draft === null || save.isPending}
              onClick={() =>
                save.mutate(
                  { minutes: [...minutes].sort((a, b) => a - b), version: event.version },
                  { onSuccess: () => setDraft(null) },
                )
              }
            >
              {t('calendar.reminders.save')}
            </Button>
          </div>
        </>
      )}
      <p role="status" className="text-sm text-muted-foreground">
        {conflict
          ? t('calendar.reminders.conflict')
          : save.isError
            ? errorMessage(t, save.error)
            : save.isSuccess
              ? t('calendar.reminders.saved')
              : null}
      </p>
    </section>
  )
}
