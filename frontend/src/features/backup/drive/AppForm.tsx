import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { useCreateApp } from './queries'

interface AppValues {
  client_id: string
  client_secret: string
}

const toBody = (values: AppValues): Schemas['AppIn'] => ({
  client_id: values.client_id.trim(),
  client_secret: values.client_secret.trim(),
})

/** The client of the Google Cloud project, entered once. */
export function AppForm({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const create = useCreateApp()
  const form = useForm<AppValues>({
    resolver: bodyResolver<AppValues>(bodySchema('AppIn'), toBody),
    defaultValues: { client_id: '', client_secret: '' },
  })
  const errors = form.formState.errors
  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={form.handleSubmit((values) => create.mutate(toBody(values), { onSuccess: onDone }))}
    >
      <Field
        label={t('backup.drive.app.clientIdLabel')}
        hint={t('help.googleApp.clientIdHint')}
        error={errors.client_id && t('backup.drive.app.required')}
      >
        {(props) => (
          <Input {...props} autoComplete="off" spellCheck={false} {...form.register('client_id')} />
        )}
      </Field>
      <Field
        label={t('backup.drive.app.secretLabel')}
        hint={t('help.googleApp.secretHint')}
        error={errors.client_secret && t('backup.drive.app.required')}
      >
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            {...form.register('client_secret')}
          />
        )}
      </Field>
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('backup.drive.app.submit')}
        </Button>
      </FormActions>
    </form>
  )
}
