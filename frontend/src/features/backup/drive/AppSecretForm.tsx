import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useTypedVersion } from '@/features/shared/opened'
import { useChangeAppSecret } from './queries'

/** The client secret anew, for the same app: its redirect address stays. */
export function AppSecretForm({ version, onDone }: { version: number; onDone: () => void }) {
  const { t } = useTranslation()
  const change = useChangeAppSecret()
  // Nothing stored is shown, so any change of the app meanwhile is a conflict first.
  const live = { value: version, version }
  const [opened, setOpened] = useState(live)
  const [secret, setSecret] = useState('')
  const [missing, setMissing] = useState(false)
  const at = useTypedVersion(opened, live, change.error)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const typed = secret.trim()
    setMissing(!typed)
    if (typed) change.mutate({ client_secret: typed, version: at }, { onSuccess: onDone })
  }
  return (
    <form noValidate className="flex flex-col gap-4" onSubmit={submit}>
      <Field
        label={t('backup.drive.app.secretLabel')}
        hint={t('help.googleApp.secretHint')}
        {...(missing ? { error: t('backup.drive.app.required') } : {})}
      >
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            maxLength={500}
            value={secret}
            onChange={(event) => {
              setSecret(event.target.value)
              setMissing(false)
            }}
          />
        )}
      </Field>
      <SaveError
        error={change.error}
        onReload={() => {
          setOpened(live)
          change.reset()
        }}
      />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={change.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}
