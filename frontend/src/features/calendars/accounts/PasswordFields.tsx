import type { FieldValues, Path, UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Input } from '@/components/ui/input'
import { Field } from '@/features/shared/forms'

export interface Credentials {
  username: string
  password: string
}

/** A CalDAV login: the user name and an app password (a password of its own for this
 *  access, made in the calendar service's settings). The browser is asked not to
 *  fill or keep it (`new-password`); it is never shown back. */
export function PasswordFields<V extends FieldValues & Credentials>({
  form,
}: {
  form: UseFormReturn<V>
}) {
  const { t } = useTranslation()
  const errors = form.formState.errors
  return (
    <>
      <Field
        label={t('calendar.accounts.access.username')}
        error={errors.username?.message as string | undefined}
      >
        {(props) => (
          <Input
            {...props}
            autoComplete="off"
            spellCheck={false}
            {...form.register('username' as Path<V>)}
          />
        )}
      </Field>
      <Field
        label={t('calendar.accounts.access.password')}
        hint={t('calendar.accounts.access.passwordHint')}
        error={errors.password?.message as string | undefined}
      >
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            {...form.register('password' as Path<V>)}
          />
        )}
      </Field>
    </>
  )
}
