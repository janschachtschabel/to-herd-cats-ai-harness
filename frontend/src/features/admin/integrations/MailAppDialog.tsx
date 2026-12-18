import { useForm } from 'react-hook-form'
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
import type { Schemas } from '@/lib/api'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { useAdminMailMutations } from './mailQueries'

interface AppValues {
  name: string
  client_id: string
  secret: string
}

const toBody = (values: AppValues): Schemas['MailGoogleAppIn'] => ({
  name: values.name.trim(),
  client_id: values.client_id.trim(),
  client_secret: { value: values.secret },
})

/** „Google-App für Gmail anlegen“ from the template (scopes `gmail.readonly
 *  gmail.send`): the name people see, the client id and secret from Google's console. The secret lives in this form until it is sent and
 *  never comes back. */
export function MailAppDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t('mail.admin.apps.createTitle')}</DialogTitle>
          <DialogDescription>{t('mail.admin.apps.dialogDescription')}</DialogDescription>
        </DialogHeader>
        {open && <AppForm onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function AppForm({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const { createApp } = useAdminMailMutations()
  const form = useForm<AppValues>({
    resolver: bodyResolver<AppValues>(bodySchema('MailGoogleAppIn'), toBody, (path) =>
      path.startsWith('client_secret') ? 'secret' : path,
    ),
    defaultValues: { name: '', client_id: '', secret: '' },
  })
  const errors = form.formState.errors
  const send = (values: AppValues) => {
    const blank = (['name', 'client_id', 'secret'] as const).filter((key) => !values[key].trim())
    if (blank.length) {
      for (const key of blank) form.setError(key, { message: t('mail.admin.apps.required') })
      return
    }
    createApp.mutate(toBody(values), { onSuccess: onDone })
  }
  return (
    <form noValidate className="flex flex-col gap-4" onSubmit={form.handleSubmit(send)}>
      <Field
        label={t('mail.admin.apps.name')}
        hint={t('help.googleApp.nameHint')}
        error={errors.name?.message}
      >
        {(props) => <Input {...props} autoComplete="off" {...form.register('name')} />}
      </Field>
      <Field
        label={t('mail.admin.apps.clientId')}
        hint={t('help.googleApp.clientIdHint')}
        error={errors.client_id?.message}
      >
        {(props) => (
          <Input {...props} autoComplete="off" spellCheck={false} {...form.register('client_id')} />
        )}
      </Field>
      <Field
        label={t('mail.admin.apps.clientSecret')}
        hint={t('help.googleApp.secretHint')}
        error={errors.secret?.message}
      >
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            {...form.register('secret')}
          />
        )}
      </Field>
      <SaveError error={createApp.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={createApp.isPending}>
          {t('mail.admin.apps.submit')}
        </Button>
      </FormActions>
    </form>
  )
}
