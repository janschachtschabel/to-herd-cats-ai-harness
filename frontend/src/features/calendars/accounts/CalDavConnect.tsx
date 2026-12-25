import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { addressOf, MAX_ORIGINS, noSyncCollection, otherHosts, withHosts } from './caldav'
import { useCalDavConnect } from './mutations'
import { PasswordFields, type Credentials } from './PasswordFields'

type Step =
  | { step: 'address' }
  | { step: 'confirm'; origin: string; redirects: number }
  | { step: 'credentials'; origins: string[] }

/** CalDAV in three steps, so nothing secret goes anywhere she has not confirmed:
 *  the server's address is looked up without credentials, she confirms the origin it
 *  leads to, and only then types her user name and app password. Calendars on a second
 *  host are named and confirmed before the password goes there too. */
export function CalDavConnect({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const { discover } = useCalDavConnect()
  const [url, setUrl] = useState('')
  const [step, setStep] = useState<Step>({ step: 'address' })
  const find = (event: FormEvent) => {
    event.preventDefault()
    discover.mutate(addressOf(url), {
      onSuccess: (found) => setStep({ step: 'confirm', ...found }),
    })
  }
  if (step.step === 'confirm') {
    return (
      <ConfirmOrigin
        origin={step.origin}
        redirects={step.redirects}
        onOther={() => setStep({ step: 'address' })}
        onConfirm={() => setStep({ step: 'credentials', origins: [step.origin] })}
      />
    )
  }
  if (step.step === 'credentials') {
    return (
      <CredentialsForm
        origins={step.origins}
        onOrigins={(origins) => setStep({ step: 'credentials', origins })}
        onDone={onDone}
      />
    )
  }
  return (
    <form noValidate className="flex flex-col gap-3" onSubmit={find}>
      <Field
        label={t('calendar.accounts.caldav.address')}
        hint={t('calendar.accounts.caldav.addressHint')}
      >
        {(props) => (
          <Input
            {...props}
            inputMode="url"
            autoComplete="url"
            spellCheck={false}
            value={url}
            onChange={(event) => setUrl(event.target.value)}
          />
        )}
      </Field>
      <SaveError error={discover.error} />
      <FormActions>
        <Button type="submit" disabled={discover.isPending || url.trim() === ''}>
          {t('calendar.accounts.caldav.find')}
        </Button>
      </FormActions>
    </form>
  )
}

/** The origin found, to confirm before any password: it takes the focus, so the step
 *  is announced (the button that led here is gone; R17-10). */
function ConfirmOrigin({
  origin,
  redirects,
  onOther,
  onConfirm,
}: {
  origin: string
  redirects: number
  onOther: () => void
  onConfirm: () => void
}) {
  const { t } = useTranslation()
  const found = useRef<HTMLDivElement>(null)
  useEffect(() => found.current?.focus(), [])
  return (
    <div className="flex flex-col gap-3">
      <div ref={found} tabIndex={-1} className="flex flex-col gap-3 outline-none">
        <p className="text-sm">{t('calendar.accounts.caldav.found')}</p>
        <code className="rounded bg-muted px-2 py-1 text-sm break-all">{origin}</code>
      </div>
      {redirects > 0 && (
        <p className="text-xs text-muted-foreground">
          {t('calendar.accounts.caldav.redirects', { count: redirects })}
        </p>
      )}
      <p className="text-sm text-muted-foreground">{t('calendar.accounts.caldav.confirmHint')}</p>
      <FormActions>
        <Button variant="outline" onClick={onOther}>
          {t('calendar.accounts.caldav.other')}
        </Button>
        <Button onClick={onConfirm}>{t('calendar.accounts.caldav.confirm')}</Button>
      </FormActions>
    </div>
  )
}

function CredentialsForm({
  origins,
  onOrigins,
  onDone,
}: {
  origins: string[]
  onOrigins: (origins: string[]) => void
  onDone: () => void
}) {
  const { t } = useTranslation()
  const { connect } = useCalDavConnect()
  const body = (values: Credentials, to = origins): Schemas['AccountCreate'] => ({
    provider: 'caldav',
    origins: to,
    username: values.username,
    password: values.password,
  })
  const form = useForm<Credentials>({
    resolver: bodyResolver<Credentials>(bodySchema('AccountCreate'), (v) => body(v)),
    defaultValues: { username: '', password: '' },
  })
  // The first field takes the focus as the step opens (R17-10), at once: the form
  // library's `setFocus` waits a turn of the timers, and a password typed or filled by
  // then would go on in the user name, where it shows.
  const element = useRef<HTMLFormElement>(null)
  useLayoutEffect(() => element.current?.querySelector('input')?.focus(), [])
  const send = (values: Credentials, to = origins) =>
    connect.mutate(body(values, to), { onSuccess: onDone })
  const hosts = otherHosts(connect.error)
  const next = hosts && withHosts(origins, hosts)
  const confirmHosts = () => {
    if (!next) return
    onOrigins(next)
    void form.handleSubmit((values) => send(values, next))()
  }
  return (
    <form
      ref={element}
      noValidate
      className="flex flex-col gap-3"
      onSubmit={form.handleSubmit((v) => send(v))}
    >
      <p className="text-sm text-muted-foreground">
        {t('calendar.accounts.caldav.to', { origins: origins.join(', ') })}
      </p>
      <PasswordFields form={form} />
      {hosts ? (
        <div role="alert" className="flex flex-col gap-2 rounded-lg border p-3 text-sm">
          <p className="font-medium">{t('calendar.accounts.caldav.otherHost')}</p>
          <ul className="list-inside list-disc">
            {hosts.map((host) => (
              <li key={host}>
                <code className="break-all">{host}</code>
              </li>
            ))}
          </ul>
          {next ? (
            <>
              <p className="text-muted-foreground">{t('calendar.accounts.caldav.otherHostHint')}</p>
              <div>
                <Button type="button" size="sm" disabled={connect.isPending} onClick={confirmHosts}>
                  {t('calendar.accounts.caldav.confirmHosts')}
                </Button>
              </div>
            </>
          ) : (
            <p>{t('calendar.accounts.caldav.tooManyHosts', { count: MAX_ORIGINS })}</p>
          )}
        </div>
      ) : noSyncCollection(connect.error) ? (
        <div
          role="alert"
          className="flex flex-col gap-1 rounded-lg border border-destructive/50 p-3 text-sm"
        >
          <p className="font-medium text-destructive">
            {t('calendar.accounts.caldav.noSyncTitle')}
          </p>
          <p>{t('errors.calendar_sync.caldav_no_sync_collection')}</p>
          <p className="text-muted-foreground">{t('calendar.accounts.caldav.noSyncHint')}</p>
        </div>
      ) : (
        <SaveError error={connect.error} />
      )}
      <FormActions>
        <Button type="submit" disabled={connect.isPending}>
          {t('calendar.accounts.caldav.connect')}
        </Button>
      </FormActions>
    </form>
  )
}
