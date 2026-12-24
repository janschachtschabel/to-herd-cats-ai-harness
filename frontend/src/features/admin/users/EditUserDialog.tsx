import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { useForm, useWatch } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { UserIdentities } from '@/features/admin/oidc/UserIdentities'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow, freshFromList } from '@/features/shared/opened'
import type { Schemas, User } from '@/lib/api'
import { blankToNull, bodySchema } from '@/lib/schemas'
import { usersQuery, useUpdateUser } from './queries'
import { SYSTEM_ROLES, USER_LOCALES } from './roles'

type Values = Schemas['UserUpdateIn']
const schema = bodySchema('UserUpdateIn')

const FIELD_LABELS = {
  name: 'users.fields.name',
  system_role: 'users.fields.role',
  locale: 'users.fields.locale',
}

const bodyOf = ({ name, system_role, locale, version }: User): Values => ({
  name,
  system_role,
  locale,
  password: null, // never comes back; sent only when one was typed
  version,
})

export function EditUserDialog({ user, onClose }: { user: User | null; onClose: () => void }) {
  const { t } = useTranslation()
  return (
    <Dialog open={user !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('users.edit.title', { name: user?.name ?? '' })}</DialogTitle>
        </DialogHeader>
        {user && <EditUserForm user={user} onDone={onClose} />}
        {user && <UserIdentities userId={user.id} />}
      </DialogContent>
    </Dialog>
  )
}

function EditUserForm({ user, onDone }: { user: User; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateUser(user.id)
  const row = useOpenedRow(user, bodyOf)
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: bodyOf(user),
  })
  const errors = form.formState.errors
  const role = useWatch({ control: form.control, name: 'system_role' })

  // There is no single-person endpoint: reload the list and take this person's row.
  const reload = () =>
    row.reload(() => freshFromList<User>(queryClient, usersQuery.queryKey, user.id), update.reset)

  const onSubmit = form.handleSubmit((values) =>
    update.mutate(row.changes(values), { onSuccess: onDone }),
  )

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      <Field label={t('users.fields.name')} error={errors.name?.message}>
        {(props) => <Input {...props} {...form.register('name')} />}
      </Field>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label={t('users.fields.role')} hint={t('users.fields.roleHint')}>
          {(props) => (
            <NativeSelect {...props} {...form.register('system_role')}>
              {SYSTEM_ROLES.map((role) => (
                <option key={role} value={role}>
                  {t(`systemRoles.${role}`)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
        <Field label={t('users.fields.locale')}>
          {(props) => (
            <NativeSelect {...props} {...form.register('locale')}>
              {USER_LOCALES.map((locale) => (
                <option key={locale} value={locale}>
                  {t(`userMenu.locales.${locale}`)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      </div>
      {role === 'guest' && row.opened.system_role !== 'guest' && (
        <p role="note" className="rounded-md border p-2 text-xs text-muted-foreground">
          {t('users.edit.toGuest')}
        </p>
      )}
      <Field
        label={t('users.fields.newPassword')}
        hint={t('users.edit.passwordHint')}
        error={errors.password?.message}
      >
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            {...form.register('password', { setValueAs: blankToNull })}
          />
        )}
      </Field>
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={update.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}
