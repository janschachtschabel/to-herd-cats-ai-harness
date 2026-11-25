import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { ApiError } from '@/lib/api'
import type { Occurrence } from '../queries'
import {
  changeOf,
  choicesFor,
  countRestarts,
  kindOf,
  reshapes,
  ruleIsNew,
  targetOf,
  type Choice,
  type Opened,
} from './change'
import { EventForm } from './EventForm'
import { valuesOf, type EventValues } from './form'
import { useChangeEvent } from './queries'
import { ScopeDialog } from './ScopeDialog'

/** Changing an event in the dialog (plan M10 task 11): the form at the opened
 *  occurrence; a series asks on saving which occurrences it reaches (`ScopeDialog`).
 *  Moving is changing the times; there is no dragging. A 409 (someone changed it
 *  meanwhile) reloads the event and says so (`onConflict`; the caller re-keys this
 *  form with the fresh version and passes `reloaded`). */
export function EventEdit({
  opened,
  occurrence,
  viewerZone,
  privateLocked,
  reloaded,
  onConflict,
  onDone,
  onCancel,
}: {
  opened: Opened
  occurrence: Occurrence
  viewerZone: string
  privateLocked: boolean
  reloaded: boolean
  onConflict: () => void
  onDone: () => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const change = useChangeEvent()
  const kind = kindOf(opened.event)
  const initial = useMemo(
    () =>
      valuesOf(
        opened.event,
        { start: occurrence.start, end: occurrence.end },
        opened.series ?? opened.event,
        viewerZone,
      ),
    [opened.event, opened.series, occurrence.start, occurrence.end, viewerZone],
  )
  const [asked, setAsked] = useState<EventValues | null>(null)
  const choices = kind === 'override' && !opened.series ? (['this'] as Choice[]) : choicesFor(kind)

  const save = (choice: Choice, values: EventValues) => {
    const target = targetOf(choice, opened)
    const body = changeOf(initial, values, target)
    if (!body) return onDone()
    change.mutate(
      { target, body },
      {
        onSuccess: onDone,
        onError: (error) => {
          if (error instanceof ApiError && error.isVersionConflict) {
            setAsked(null)
            onConflict()
          }
        },
      },
    )
  }
  const conflict = change.error instanceof ApiError && change.error.isVersionConflict

  return (
    <>
      <EventForm
        initial={initial}
        privateLocked={privateLocked}
        ruleLocked={kind === 'override' && !opened.series}
        follow={kind === 'single'}
        submitLabel={t('calendar.form.submitEdit')}
        pending={change.isPending}
        error={asked || conflict ? null : change.error}
        notice={
          reloaded ? (
            <Alert>
              <AlertDescription className="text-foreground">
                {t('calendar.form.reloaded')}
              </AlertDescription>
            </Alert>
          ) : null
        }
        onSubmit={(values) => {
          change.reset()
          if (choices.length === 1) save(choices[0]!, values)
          else setAsked(values)
        }}
        onCancel={onCancel}
      />
      <ScopeDialog
        open={asked !== null}
        onOpenChange={(open) => !open && setAsked(null)}
        action="save"
        choices={choices}
        blocked={{
          ...(asked && ruleIsNew(initial, asked) ? { this: t('calendar.scope.ruleNotThis') } : {}),
          ...(asked && countRestarts(initial, asked, targetOf('following', opened))
            ? { following: t('calendar.scope.countNotFollowing') }
            : {}),
        }}
        preview={(choice) => {
          if (!asked || choice !== 'all' || !reshapes(initial, asked)) return null
          const target = targetOf('all', opened)
          const body = changeOf(initial, asked, target)
          return body ? { target, body } : null
        }}
        pending={change.isPending}
        error={change.error}
        onConfirm={(choice) => asked && save(choice, asked)}
      />
    </>
  )
}
