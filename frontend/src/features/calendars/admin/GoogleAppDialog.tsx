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
import { useCalendarAppMutations } from './appsQueries'

interface GoogleAppValues {
  name: string
  client_id: string
  secret: string
}

const toBody = (values: GoogleAppValues): Schemas['GooglePresetIn'] => ({
  name: values.name.trim(),
  client_id: values.client_id.trim(),
  client_secret: { value: values.secret },
})

/** „Google-App anlegen“ from the template: the name people see, the client id and
 *  secret from Google's console. The secret lives in this form until it is sent and
 *  never comes back. */
export function GoogleAppDialog({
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
          <DialogTitle>{t('calendar.admin.apps.dialogTitle')}</DialogTitle>
          <DialogDescription>{t('calendar.admin.apps.dialogDescription')}</DialogDescription>
        </DialogHeader>
        {open && <GoogleAppForm onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function GoogleAppForm({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const { createGoogle } = useCalendarAppMutations()
  const form = useForm<GoogleAppValues>({
    resolver: bodyResolver<GoogleAppValues>(bodySchema('GooglePresetIn'), toBody, (path) =>
      path.startsWith('client_secret') ? 'secret' : path,
    ),
    defaultValues: { name: '', client_id: '', secret: '' },
  })
  const errors = form.formState.errors
  const send = (values: GoogleAppValues) => {
    const blank = (['name', 'client_id', 'secret'] as const).filter((key) => !values[key].trim())
    if (blank.length) {
      for (const key of blank) form.setError(key, { message: t('calendar.admin.apps.required') })
      return
    }
    createGoogle.mutate(toBody(values), { onSuccess: onDone })
  }
  return (
    <form noValidate className="flex flex-col gap-4" onSubmit={form.handleSubmit(send)}>
      <Field
        label={t('calendar.admin.apps.name')}
        hint={t('calendar.admin.apps.nameHint')}
        error={errors.name?.message}
      >
        {(props) => <Input {...props} autoComplete="off" {...form.register('name')} />}
      </Field>
      <Field
        label={t('calendar.admin.apps.clientIdLabel')}
        hint={t('help.googleApp.clientIdHint')}
        error={errors.client_id?.message}
      >
        {(props) => (
          <Input {...props} autoComplete="off" spellCheck={false} {...form.register('client_id')} />
        )}
      </Field>
      <Field
        label={t('calendar.admin.apps.secret')}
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
      <SaveError error={createGoogle.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={createGoogle.isPending}>
          {t('calendar.admin.apps.submit')}
        </Button>
      </FormActions>
    </form>
  )
}
