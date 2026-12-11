import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Field, FormActions } from '@/features/shared/forms'
import { ErrorSmallPrint } from '@/features/shared/states'
import { useImport, type ImportResult } from './queries'
import { importError, skippedLines } from './wording'

/** Events from an `.ics` file into one calendar (`calendar.moderate`, a local
 *  calendar): matched by UID; the result counts what was made, written over and left
 *  as it was, and names every code that was skipped. */
export function ImportDialog({
  calendarId,
  name,
  open,
  onOpenChange,
}: {
  calendarId: string
  name: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('calendar.transfer.importTitle', { name })}</DialogTitle>
          <DialogDescription>{t('calendar.transfer.importDescription')}</DialogDescription>
        </DialogHeader>
        {open && <ImportForm calendarId={calendarId} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function ImportForm({ calendarId, onDone }: { calendarId: string; onDone: () => void }) {
  const { t } = useTranslation()
  const run = useImport(calendarId)
  const [file, setFile] = useState<File | null>(null)

  function submit(event: FormEvent) {
    event.preventDefault()
    if (file) run.mutate(file)
  }

  const again = () => {
    setFile(null)
    run.reset()
  }
  if (run.data) return <ImportSummary result={run.data} onAgain={again} onDone={onDone} />
  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label={t('calendar.transfer.file')}>
        {(props) => (
          <Input
            {...props}
            type="file"
            accept=".ics,text/calendar"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        )}
      </Field>
      {run.isError && (
        <Alert variant="destructive">
          <AlertDescription>
            <p className="font-medium text-destructive">{importError(t, run.error)}</p>
            <ErrorSmallPrint error={run.error} />
          </AlertDescription>
        </Alert>
      )}
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={!file || run.isPending}>
          {run.isPending ? t('calendar.transfer.importing') : t('calendar.transfer.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

function ImportSummary({
  result,
  onAgain,
  onDone,
}: {
  result: ImportResult
  onAgain: () => void
  onDone: () => void
}) {
  const { t } = useTranslation()
  const lines = skippedLines(t, result.skipped)
  return (
    <div className="flex flex-col gap-3 text-sm">
      <div role="status" className="flex flex-col gap-2">
        <ul className="flex flex-col gap-0.5">
          <li>{t('calendar.transfer.created', { count: result.created })}</li>
          <li>{t('calendar.transfer.updated', { count: result.updated })}</li>
          <li>{t('calendar.transfer.unchanged', { count: result.unchanged })}</li>
        </ul>
        {lines.length === 0 ? (
          <p>{t('calendar.transfer.nothingSkipped')}</p>
        ) : (
          <div>
            <p id="calendar-import-skipped" className="font-medium">
              {t('calendar.transfer.skipped')}
            </p>
            <ul
              aria-labelledby="calendar-import-skipped"
              className="mt-1 max-h-48 list-disc overflow-y-auto pl-5"
            >
              {lines.map((line) => (
                <li key={line.code}>
                  {line.text} ({line.count})
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
      <FormActions>
        <Button type="button" variant="outline" onClick={onAgain}>
          {t('calendar.transfer.again')}
        </Button>
        <Button type="button" onClick={onDone}>
          {t('actions.close')}
        </Button>
      </FormActions>
    </div>
  )
}
