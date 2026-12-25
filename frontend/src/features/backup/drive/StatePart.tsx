import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Field, SaveError } from '@/features/shared/forms'
import { useTypedVersion } from '@/features/shared/opened'
import { codeText } from '@/lib/errors'
import { formatBytes, formatDateTime } from '@/lib/format'
import { useCopyNow, useSetKeep, type Copying } from './queries'

const KEEP_MAX = 90

/** No failure: after a restore copying waits for the owner to connect again. */
const RESTORED = 'backup_drive.restored'

/** What was copied last, what the worker is at, what went wrong, and how many copies
 *  stay. `fetched`: a copy that came back while the page was open. */
export function StatePart({ copying, fetched }: { copying: Copying; fetched: string | null }) {
  const { t, i18n } = useTranslation()
  const copy = useCopyNow()
  const active = copying.state === 'active'
  const reason = (code: string) => codeText(t, code) || t('backup.drive.state.unknown', { code })
  const bytes = (count: number) => formatBytes(count, i18n.language)
  return (
    <div className="flex flex-col gap-3 text-sm">
      <p>
        {copying.copied_at && copying.archive
          ? t('backup.drive.state.last', {
              name: copying.archive,
              at: formatDateTime(copying.copied_at, i18n.language),
              size: bytes(copying.copied_bytes ?? 0),
            })
          : t('backup.drive.state.never')}
      </p>
      <div role="status">
        {copying.doing ? (
          <p>
            {t(`backup.drive.state.${copying.doing}`, {
              done: bytes(copying.done_bytes),
              total: bytes(copying.total_bytes),
            })}
          </p>
        ) : copying.fetch_name ? (
          <p>{t('backup.drive.state.fetchWaits', { name: copying.fetch_name })}</p>
        ) : fetched ? (
          <p>{t('backup.drive.state.fetched', { name: fetched })}</p>
        ) : null}
      </div>
      {copying.last_code && (
        <Alert variant={copying.last_code === RESTORED ? 'default' : 'destructive'}>
          <AlertDescription>
            <p>
              {copying.last_code === RESTORED
                ? reason(RESTORED)
                : t('backup.drive.state.failed', { reason: reason(copying.last_code) })}
            </p>
            {active && (
              <p>
                {t('backup.drive.state.again', {
                  at: formatDateTime(copying.next_at, i18n.language),
                })}
              </p>
            )}
          </AlertDescription>
        </Alert>
      )}
      {copying.fetch_code && (
        <Alert variant="destructive">
          <AlertDescription>
            {t('backup.drive.state.fetchFailed', { reason: reason(copying.fetch_code) })}
          </AlertDescription>
        </Alert>
      )}
      {active && (
        <div className="flex flex-col items-start gap-1">
          <Button
            variant="outline"
            aria-describedby="backup-drive-copy-hint"
            disabled={copy.isPending || copying.doing !== null}
            onClick={() => copy.mutate()}
          >
            {t('backup.drive.state.copyNow')}
          </Button>
          <p id="backup-drive-copy-hint" className="text-xs text-muted-foreground">
            {t('backup.drive.state.copyHint')}
          </p>
          <SaveError error={copy.error} />
        </div>
      )}
      <KeepForm copying={copying} />
    </div>
  )
}

function KeepForm({ copying }: { copying: Copying }) {
  const { t } = useTranslation()
  const save = useSetKeep()
  const live = { value: copying.keep, version: copying.version }
  const [draft, setDraft] = useState<{ text: string; opened: typeof live } | null>(null)
  const version = useTypedVersion(draft?.opened ?? live, live, save.error)
  const text = draft?.text ?? String(copying.keep)
  const keep = /^\d+$/.test(text.trim()) ? Number(text) : 0
  const valid = keep >= 1 && keep <= KEEP_MAX
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (valid) save.mutate({ keep, version }, { onSuccess: () => setDraft(null) })
  }
  return (
    <form noValidate onSubmit={submit} className="flex flex-col gap-2">
      <Field
        label={t('backup.drive.keep.label')}
        hint={t('backup.drive.keep.hint')}
        {...(valid ? {} : { error: t('backup.drive.keep.invalid', { max: KEEP_MAX }) })}
      >
        {(props) => (
          <Input
            {...props}
            inputMode="numeric"
            className="w-24"
            value={text}
            onChange={(e) => setDraft({ text: e.target.value, opened: draft?.opened ?? live })}
          />
        )}
      </Field>
      {draft && text.trim() !== String(copying.keep) && (
        <div>
          <Button type="submit" size="sm" disabled={!valid || save.isPending}>
            {t('actions.save')}
          </Button>
        </div>
      )}
      <SaveError
        error={save.error}
        onReload={() => {
          setDraft(draft && { ...draft, opened: live })
          save.reset()
        }}
      />
    </form>
  )
}
