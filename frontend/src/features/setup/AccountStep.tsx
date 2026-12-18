import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Field } from '@/features/shared/forms'
import { ZoneOptions } from '@/features/shared/zones/ZoneOptions'
import { accountProblems, FIELDS, PASSWORD_MIN, type Account, type AccountField } from './form'

/** Step two: the organisation's name, her name, address and password, her zone. Each
 *  field is checked as the API checks it before she goes on; the server's own rules
 *  (a guessable password) answer on the last step. */
export function AccountStep({
  account,
  onAccount,
  onBack,
  onNext,
}: {
  account: Account
  onAccount: (account: Account) => void
  onBack: () => void
  onNext: () => void
}) {
  const { t } = useTranslation()
  const [checked, setChecked] = useState(false)
  const problems = checked ? accountProblems(account) : {}
  const set = (field: AccountField) => (value: string) => onAccount({ ...account, [field]: value })

  function submit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    const found = accountProblems(account)
    // The first wrong field in the form's order, never the order of the schema's issues.
    const first = FIELDS.find((field) => found[field])
    if (!first) return onNext()
    document.querySelector<HTMLElement>(`[name="${first}"]`)?.focus()
  }

  const text = (
    field: 'org_name' | 'name' | 'email',
    label: string,
    hint: string,
    type = 'text',
  ) => (
    <Field label={label} hint={hint} error={problems[field]}>
      {(props) => (
        <Input
          {...props}
          name={field}
          type={type}
          autoComplete={AUTOCOMPLETE[field]}
          required
          value={account[field]}
          onChange={(event) => set(field)(event.target.value)}
        />
      )}
    </Field>
  )

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      {text('org_name', t('setup.account.orgName'), t('setup.account.orgNameHelp'))}
      {text('name', t('setup.account.name'), t('setup.account.nameHelp'))}
      {text('email', t('setup.account.email'), t('setup.account.emailHelp'), 'email')}
      <Field
        label={t('setup.account.password')}
        hint={t('setup.account.passwordHelp', { count: PASSWORD_MIN })}
        error={problems.password}
      >
        {(props) => (
          <Input
            {...props}
            name="password"
            type="password"
            autoComplete="new-password"
            required
            value={account.password}
            onChange={(event) => set('password')(event.target.value)}
          />
        )}
      </Field>
      <Field
        label={t('setup.account.timeZone')}
        hint={t('setup.account.timeZoneHelp')}
        error={problems.time_zone}
      >
        {(props) => (
          <NativeSelect
            {...props}
            name="time_zone"
            value={account.time_zone}
            onChange={(event) => set('time_zone')(event.target.value)}
          >
            <ZoneOptions value={account.time_zone} />
          </NativeSelect>
        )}
      </Field>
      <div className="flex justify-between gap-2">
        <Button type="button" variant="outline" onClick={onBack}>
          {t('setup.back')}
        </Button>
        <Button type="submit">{t('setup.next')}</Button>
      </div>
    </form>
  )
}

const AUTOCOMPLETE = { org_name: 'organization', name: 'name', email: 'username' } as const
