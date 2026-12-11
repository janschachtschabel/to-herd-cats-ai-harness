import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions } from '@/features/shared/forms'
import { ApiError } from '@/lib/api'
import { useMailboxMutations } from '../mutations'
import { useMailApps, type Mailbox } from '../queries'
import { MailError } from './MailError'

/** Connecting an IMAP mailbox again: the password typed anew (never filled in), the
 *  servers asked with it. */
export function ReconnectImap({ mailbox, onDone }: { mailbox: Mailbox; onDone: () => void }) {
  const { t } = useTranslation()
  const { reconnect } = useMailboxMutations()
  const [password, setPassword] = useState('')
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (password) reconnect.mutate({ mailbox, password }, { onSuccess: onDone })
  }
  return (
    <form className="flex flex-col gap-3" onSubmit={submit}>
      <p className="text-sm text-muted-foreground">{t('mail.reconnect.text')}</p>
      <Field label={t('mail.imap.password')}>
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            maxLength={1024}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        )}
      </Field>
      <MailError error={reconnect.error} />
      <FormActions>
        <Button type="submit" size="sm" disabled={reconnect.isPending || !password}>
          {t('mail.reconnect.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

/** Connecting Gmail again: off to Google's consent for the same account; once its
 *  access is gone (`mailbox.app_required`) an app is chosen first. */
export function ReconnectGmail({ mailbox }: { mailbox: Mailbox }) {
  const { t } = useTranslation()
  const { reconnect } = useMailboxMutations()
  const apps = useMailApps({ enabled: needsApp(reconnect.error) })
  const [chosen, setChosen] = useState<string | null>(null)
  const appId = chosen ?? apps.data?.[0]?.id ?? null
  if (needsApp(reconnect.error) && apps.data) {
    if (!appId) return <p className="text-sm text-muted-foreground">{t('mail.mailboxes.noApp')}</p>
    return (
      <div className="flex flex-wrap items-end gap-2">
        <Field label={t('mail.mailboxes.app')}>
          {(props) => (
            <NativeSelect {...props} value={appId} onChange={(e) => setChosen(e.target.value)}>
              {apps.data.map((app) => (
                <option key={app.id} value={app.id}>
                  {app.name}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
        <Button
          size="sm"
          disabled={reconnect.isPending}
          onClick={() => reconnect.mutate({ mailbox, appId })}
        >
          {t('mail.mailboxes.reconnect')}
        </Button>
      </div>
    )
  }
  return (
    <div className="flex flex-col gap-2">
      {!needsApp(reconnect.error) && <MailError error={reconnect.error} />}
      <div>
        <Button
          size="sm"
          variant="outline"
          disabled={reconnect.isPending}
          onClick={() => reconnect.mutate({ mailbox })}
        >
          {t('mail.mailboxes.reconnect')}
        </Button>
      </div>
    </div>
  )
}

function needsApp(error: unknown): boolean {
  return error instanceof ApiError && error.code === 'mailbox.app_required'
}
