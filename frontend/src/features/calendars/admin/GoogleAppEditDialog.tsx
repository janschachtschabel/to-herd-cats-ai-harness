import { useQueryClient } from '@tanstack/react-query'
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
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow, freshFromList } from '@/features/shared/opened'
import type { Schemas } from '@/lib/api'
import { appsKey, useCalendarAppMutations, type CalendarApp } from './appsQueries'

interface EditValues {
  name: string
  client_id: string
  secret: string
}

const FIELD_LABELS = {
  name: 'calendar.admin.apps.name',
  client_id: 'calendar.admin.apps.clientIdLabel',
}

/** A new secret only when one was typed (an empty field keeps the stored one).
 *  Endpoints are the template's and never sent: a secret or a client id alone
 *  disconnects nobody (`connectors/moving.py`). */
const bodyOf = (values: EditValues): Omit<Schemas['ClientUpdate'], 'version'> => ({
  name: values.name.trim(),
  client_id: values.client_id.trim(),
  ...(values.secret && { client_secret: { value: values.secret } }),
})

const valuesOf = ({ name, client_id }: CalendarApp): EditValues => ({ name, client_id, secret: '' })

/** „Ändern …“ on a Google app (module review M10b, C-4): its name, client id and a new
 *  client secret (a wrong one pasted, or Google's rotated), changed in place; the
 *  accounts connected through it stay. The secret lives in this form until it is sent
 *  and never comes back. */
export function GoogleAppEditDialog({
  app,
  open,
  onOpenChange,
}: {
  app: CalendarApp
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t('calendar.admin.apps.editTitle', { name: app.name })}</DialogTitle>
          <DialogDescription>{t('calendar.admin.apps.editDescription')}</DialogDescription>
        </DialogHeader>
        {open && <EditForm app={app} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function EditForm({ app, onDone }: { app: CalendarApp; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const { update } = useCalendarAppMutations()
  const row = useOpenedRow(app, (r) => bodyOf(valuesOf(r)))
  const reload = () =>
    row.reload(() => freshFromList<CalendarApp>(queryClient, appsKey, app.id), update.reset)
  const form = useForm<EditValues>({
    defaultValues: valuesOf(app),
  })
  const errors = form.formState.errors
  const send = (values: EditValues) => {
    const blank = (['name', 'client_id'] as const).filter((key) => !values[key].trim())
    if (blank.length) {
      for (const key of blank) form.setError(key, { message: t('calendar.admin.apps.required') })
      return
    }
    const body = row.changes(bodyOf(values))
    if (Object.keys(body).length === 1) return onDone()
    update.mutate({ id: app.id, body }, { onSuccess: onDone })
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
      <Field label={t('calendar.admin.apps.clientIdLabel')} error={errors.client_id?.message}>
        {(props) => (
          <Input {...props} autoComplete="off" spellCheck={false} {...form.register('client_id')} />
        )}
      </Field>
      <Field
        label={t('calendar.admin.apps.newSecret')}
        hint={t('calendar.admin.apps.newSecretHint')}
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
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={update.isPending}>
          {t('calendar.admin.apps.save')}
        </Button>
      </FormActions>
    </form>
  )
}
