import { Loader2 } from 'lucide-react'
import { useEffect, useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FormActions, SaveError } from '@/features/shared/forms'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import type { Choice, Target } from './change'
import { useChangePreview, type EventUpdate } from './queries'

type Preview = { target: Target; body: EventUpdate } | null
/** What a change takes back for the series: private (made public) or cancelled
 *  (taking place again); its exceptions that are so stay so (review A-3). */
export type Reopens = { private: boolean; cancelled: boolean }
const NONE: Reopens = { private: false, cancelled: false }

/** Which occurrences a change or a delete reaches: „nur dieser“, „dieser und alle
 *  folgenden“ or „alle“ (plan M10 task 11). A choice the change cannot take is shown
 *  disabled with its reason (`blocked`). Where `preview` gives a request (`following`
 *  or `all` with a new rule or new times), the dry run says what would be dropped
 *  before saving; its 409 goes to `onPreviewConflict` (the event is read again). A
 *  single event (`choices` just `all`) is a plain confirmation. A series made public
 *  again or taking place again says, for „folgende“ and „alle“, that its private and
 *  cancelled exceptions stay so (`reopens`, review A-3). */
export function ScopeDialog({
  open,
  onOpenChange,
  action,
  choices,
  blocked = {},
  preview,
  onPreviewConflict,
  reopens = NONE,
  pending,
  error,
  onConfirm,
  title,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  action: 'save' | 'delete'
  choices: Choice[]
  blocked?: Partial<Record<Choice, string>>
  preview?: (choice: Choice) => Preview
  onPreviewConflict?: () => void
  reopens?: Reopens
  pending: boolean
  error: unknown
  onConfirm: (choice: Choice) => void
  /** The event's title, for a single event's confirmation. */
  title?: string
}) {
  const { t } = useTranslation()
  const series = choices.length > 1
  const heading =
    action === 'save'
      ? t('calendar.scope.titleSave')
      : t(series ? 'calendar.scope.titleDeleteSeries' : 'calendar.scope.titleDelete')
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{heading}</DialogTitle>
          <DialogDescription>
            {series
              ? t('calendar.scope.description')
              : t('calendar.scope.deleteSingle', { title: title ?? '' })}
          </DialogDescription>
        </DialogHeader>
        {open && (
          <ScopeForm
            action={action}
            choices={choices}
            blocked={blocked}
            preview={preview}
            onPreviewConflict={onPreviewConflict}
            reopens={reopens}
            pending={pending}
            error={error}
            onConfirm={onConfirm}
            onCancel={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function ScopeForm({
  action,
  choices,
  blocked,
  preview,
  onPreviewConflict,
  reopens,
  pending,
  error,
  onConfirm,
  onCancel,
}: {
  action: 'save' | 'delete'
  choices: Choice[]
  blocked: Partial<Record<Choice, string>>
  preview: ((choice: Choice) => Preview) | undefined
  onPreviewConflict: (() => void) | undefined
  reopens: Reopens
  pending: boolean
  error: unknown
  onConfirm: (choice: Choice) => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const name = useId()
  const open = choices.filter((choice) => !blocked[choice])
  const [choice, setChoice] = useState<Choice>(open[0] ?? 'all')
  const request = preview?.(choice) ?? null
  const dryRun = useChangePreview(request)
  const checking = request !== null && dryRun.isPending
  const stale = dryRun.error instanceof ApiError && dryRun.error.isVersionConflict
  useEffect(() => {
    if (stale) onPreviewConflict?.()
  }, [stale, onPreviewConflict])
  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault()
        onConfirm(choice)
      }}
    >
      {choices.length > 1 && (
        <fieldset className="flex flex-col gap-2">
          <legend className="sr-only">{t('calendar.scope.legend')}</legend>
          {choices.map((option) => (
            <div key={option} className="flex flex-col">
              <label className="flex items-center gap-2 has-disabled:opacity-60">
                <input
                  type="radio"
                  name={name}
                  value={option}
                  checked={choice === option}
                  disabled={Boolean(blocked[option])}
                  aria-describedby={blocked[option] ? `${name}-${option}` : undefined}
                  onChange={() => setChoice(option)}
                  className="size-4 accent-primary"
                />
                {t(`calendar.scope.${option}`)}
              </label>
              {blocked[option] && (
                <p id={`${name}-${option}`} className="ml-6 text-xs text-muted-foreground">
                  {blocked[option]}
                </p>
              )}
            </div>
          ))}
        </fieldset>
      )}
      {choice !== 'this' && (reopens.private || reopens.cancelled) && (
        <p className="text-sm text-muted-foreground">
          {[
            reopens.private ? t('calendar.scope.privateStays') : null,
            reopens.cancelled ? t('calendar.scope.cancelledStays') : null,
          ]
            .filter(Boolean)
            .join(' ')}
        </p>
      )}
      {request && (
        <p role="status" className="text-sm">
          {checking ? (
            <span className="flex items-center gap-2 text-muted-foreground">
              <Loader2 className="size-4 animate-spin" aria-hidden />
              {t('calendar.scope.checking')}
            </span>
          ) : dryRun.isError ? (
            <span className="text-destructive">{errorMessage(t, dryRun.error)}</span>
          ) : dryRun.data ? (
            dropsText(t, dryRun.data.dropped_overrides, dryRun.data.dropped_exdates)
          ) : null}
        </p>
      )}
      <SaveError error={error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button
          type="submit"
          variant={action === 'delete' ? 'destructive' : 'default'}
          disabled={pending || checking || dryRun.isError}
        >
          {t(action === 'delete' ? 'calendar.scope.confirmDelete' : 'calendar.scope.confirmSave')}
        </Button>
      </FormActions>
    </form>
  )
}

function dropsText(
  t: ReturnType<typeof useTranslation>['t'],
  overrides: number,
  exdates: number,
): string {
  if (overrides === 0 && exdates === 0) return t('calendar.scope.dropsNothing')
  return t('calendar.scope.drops', {
    overrides: t('calendar.scope.overrides', { count: overrides }),
    exdates: t('calendar.scope.exdates', { count: exdates }),
    count: overrides + exdates,
  })
}
