import { useState, type FormEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions } from '@/features/shared/forms'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import { missing, securityForPort, type ImapValues, type Security } from './imap'

/** The fields. The security follows a well-known port as it is typed and can be
 *  changed after. `children`: what the save answered. */
export function ImapForm({
  creating = false,
  start,
  needsPassword: asksPassword = () => false,
  pending,
  onSave,
  onCancel,
  children,
}: {
  creating?: boolean
  start: ImapValues
  needsPassword?: (values: ImapValues) => boolean
  pending: boolean
  onSave: (values: ImapValues) => void
  onCancel: () => void
  children: ReactNode
}) {
  const { t } = useTranslation()
  const [values, setValues] = useState(start)
  const [checked, setChecked] = useState(false)

  const set = <K extends keyof ImapValues>(key: K, value: ImapValues[K]) =>
    setValues((was) => ({ ...was, [key]: value }))
  const setPort = (which: 'imap' | 'smtp', port: string) =>
    setValues((was) =>
      which === 'imap'
        ? { ...was, imapPort: port, imapSecurity: securityForPort(port, was.imapSecurity) }
        : { ...was, smtpPort: port, smtpSecurity: securityForPort(port, was.smtpSecurity) },
    )

  const empty = checked ? missing(values, { creating }) : []
  const needsPassword = !values.password && asksPassword(values)
  const required = (key: keyof ImapValues) =>
    empty.includes(key) ? t('mail.imap.required') : undefined

  const submit = (event: FormEvent) => {
    event.preventDefault()
    setChecked(true)
    if (missing(values, { creating }).length > 0 || needsPassword) return
    onSave(values)
  }

  const securityField = (which: 'imap' | 'smtp') => {
    const key = which === 'imap' ? 'imapSecurity' : 'smtpSecurity'
    return (
      <Field label={t('mail.imap.security')} hint={t('mail.imap.securityHint')}>
        {(props) => (
          <NativeSelect
            {...props}
            value={values[key]}
            onChange={(e) => set(key, e.target.value as Security)}
          >
            <option value="tls">{t('mail.imap.tls')}</option>
            <option value="starttls">{t('mail.imap.starttls')}</option>
          </NativeSelect>
        )}
      </Field>
    )
  }

  return (
    <form className="flex flex-col gap-3" onSubmit={submit} noValidate>
      <p className="text-sm text-muted-foreground">{t('mail.imap.text')}</p>
      {creating && (
        <Field
          label={t('mail.imap.address')}
          hint={t('mail.imap.addressHint')}
          error={required('address')}
        >
          {(props) => (
            <Input
              {...props}
              type="email"
              autoComplete="email"
              maxLength={254}
              value={values.address}
              onChange={(e) => set('address', e.target.value)}
            />
          )}
        </Field>
      )}
      <Field label={t('mail.imap.label')} hint={t('mail.imap.labelHint')}>
        {(props) => (
          <Input
            {...props}
            maxLength={120}
            value={values.label}
            onChange={(e) => set('label', e.target.value)}
          />
        )}
      </Field>
      <Field label={t('mail.imap.username')} hint={t('mail.imap.usernameHint')}>
        {(props) => (
          <Input
            {...props}
            autoComplete="username"
            maxLength={254}
            value={values.username}
            onChange={(e) => set('username', e.target.value)}
          />
        )}
      </Field>
      <Field
        label={t('mail.imap.password')}
        hint={creating ? t('mail.imap.passwordHint') : t('mail.imap.passwordKeep')}
        error={
          required('password') ??
          (checked && needsPassword ? t('mail.imap.passwordNeeded') : undefined)
        }
      >
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            maxLength={1024}
            value={values.password}
            onChange={(e) => set('password', e.target.value)}
          />
        )}
      </Field>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label={t('mail.imap.imapHost')} error={required('imapHost')}>
          {(props) => (
            <Input
              {...props}
              maxLength={253}
              value={values.imapHost}
              onChange={(e) => set('imapHost', e.target.value)}
            />
          )}
        </Field>
        <Field
          label={t('mail.imap.imapPort')}
          hint={t('mail.imap.imapPortHint')}
          error={required('imapPort')}
        >
          {(props) => (
            <Input
              {...props}
              inputMode="numeric"
              value={values.imapPort}
              onChange={(e) => setPort('imap', e.target.value)}
            />
          )}
        </Field>
        {securityField('imap')}
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label={t('mail.imap.smtpHost')} error={required('smtpHost')}>
          {(props) => (
            <Input
              {...props}
              maxLength={253}
              value={values.smtpHost}
              onChange={(e) => set('smtpHost', e.target.value)}
            />
          )}
        </Field>
        <Field
          label={t('mail.imap.smtpPort')}
          hint={t('mail.imap.smtpPortHint')}
          error={required('smtpPort')}
        >
          {(props) => (
            <Input
              {...props}
              inputMode="numeric"
              value={values.smtpPort}
              onChange={(e) => setPort('smtp', e.target.value)}
            />
          )}
        </Field>
        {securityField('smtp')}
      </div>
      <HelpSwitch
        checked={values.fileSent}
        onChange={(on) => set('fileSent', on)}
        label={t('mail.imap.fileSent')}
        help={t('mail.imap.fileSentHint')}
      />
      {children}
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={pending}>
          {creating ? t('mail.imap.submit') : t('mail.imap.save')}
        </Button>
      </FormActions>
    </form>
  )
}
