import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { formatBytes, formatDateTime } from '@/lib/format'
import { useDriveCopies, useFetchCopy, type Copying, type DriveCopy } from './queries'

/** The copies in the account's folder, asked at Google on a press, and fetching one
 *  back among the archives; one made under another key asks for that key. */
export function CopiesPart({ copying }: { copying: Copying }) {
  const { t, i18n } = useTranslation()
  const [open, setOpen] = useState(false)
  const [typing, setTyping] = useState<DriveCopy | null>(null)
  const copies = useDriveCopies(open)
  const fetch = useFetchCopy()
  const busy = fetch.isPending || copying.fetch_name !== null
  return (
    <div className="flex flex-col gap-2 border-t pt-4">
      <h3 className="font-medium">{t('backup.drive.copies.title')}</h3>
      <p className="max-w-4xl text-sm text-muted-foreground">{t('backup.drive.copies.text')}</p>
      <div>
        <Button
          size="sm"
          variant="outline"
          disabled={copies.isFetching}
          onClick={() => (open ? void copies.refetch() : setOpen(true))}
        >
          {open ? t('backup.drive.copies.reload') : t('backup.drive.copies.show')}
        </Button>
      </div>
      {!open ? null : copies.isPending ? (
        <LoadingState rows={2} />
      ) : copies.isError ? (
        <ErrorState error={copies.error} onRetry={() => void copies.refetch()} />
      ) : copies.data.length === 0 ? (
        <p className="text-sm">{t('backup.drive.copies.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {copies.data.map((copy) => (
            <li key={copy.id} className="flex flex-wrap items-center justify-between gap-2 p-3">
              <div className="min-w-0 text-sm">
                <p className="font-mono text-xs break-all">{copy.archive}</p>
                <p className="text-xs text-muted-foreground">
                  {formatDateTime(copy.created_at, i18n.language)} ·{' '}
                  {formatBytes(copy.bytes, i18n.language)}
                  {!copy.own_key && <> · {t('backup.drive.copies.otherKey')}</>}
                </p>
              </div>
              <Button
                size="sm"
                variant="outline"
                disabled={busy}
                aria-label={t('backup.drive.copies.fetchLabel', { name: copy.archive })}
                onClick={() => (copy.own_key ? fetch.mutate({ id: copy.id }) : setTyping(copy))}
              >
                {copy.own_key
                  ? t('backup.drive.copies.fetch')
                  : t('backup.drive.copies.fetchWithKey')}
              </Button>
            </li>
          ))}
        </ul>
      )}
      <SaveError error={fetch.error} />
      <Dialog open={typing !== null} onOpenChange={(next) => !next && setTyping(null)}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t('backup.drive.copies.keyTitle')}</DialogTitle>
            <DialogDescription className="break-words">
              {t('backup.drive.copies.keyText', { name: typing?.archive ?? '' })}
            </DialogDescription>
          </DialogHeader>
          {typing && <KeyForm copy={typing} onDone={() => setTyping(null)} />}
        </DialogContent>
      </Dialog>
    </div>
  )
}

function KeyForm({ copy, onDone }: { copy: DriveCopy; onDone: () => void }) {
  const { t } = useTranslation()
  const fetch = useFetchCopy()
  const [key, setKey] = useState('')
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (key.trim()) fetch.mutate({ id: copy.id, key: key.trim() }, { onSuccess: onDone })
  }
  return (
    <form noValidate className="flex flex-col gap-4" onSubmit={submit}>
      <Field label={t('backup.drive.key.label')} hint={t('backup.drive.copies.keyHint')}>
        {(props) => (
          <Input
            {...props}
            autoComplete="off"
            spellCheck={false}
            maxLength={200}
            className="font-mono"
            value={key}
            onChange={(e) => setKey(e.target.value)}
          />
        )}
      </Field>
      <SaveError error={fetch.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={!key.trim() || fetch.isPending}>
          {t('backup.drive.copies.fetch')}
        </Button>
      </FormActions>
    </form>
  )
}
