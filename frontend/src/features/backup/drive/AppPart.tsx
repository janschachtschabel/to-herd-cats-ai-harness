import { useState } from 'react'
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
import { Callback } from '@/features/admin/oidc/Callback'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { useCreateApp, useReloadDrive, useRemoveApp, type BackupDrive } from './queries'

/** The Google app (OAuth client) the copies go through, with the redirect address to
 *  register at Google. It cannot be taken away while an account is connected. */
export function AppPart({ app, connected }: { app: BackupDrive['app']; connected: boolean }) {
  const { t } = useTranslation()
  const [creating, setCreating] = useState(false)
  const [asking, setAsking] = useState(false)
  const remove = useRemoveApp()
  const reload = useReloadDrive()
  return (
    <div className="flex flex-col gap-2 border-t pt-4 first:border-t-0 first:pt-0">
      <h3 className="font-medium">{t('backup.drive.app.title')}</h3>
      {app ? (
        <>
          <p className="text-xs break-all text-muted-foreground">
            {t('backup.drive.app.clientId', { id: app.client_id })}
          </p>
          <Callback url={app.callback_url} copyLabel={t('backup.drive.app.copy')} />
          {!connected && (
            <div>
              <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
                {t('backup.drive.app.removeOpen')}
              </Button>
            </div>
          )}
          <ConfirmDialog
            open={asking}
            onOpenChange={(open) => {
              setAsking(open)
              if (!open) remove.reset()
            }}
            title={t('backup.drive.app.removeTitle')}
            text={t('backup.drive.app.removeText')}
            confirmLabel={t('backup.drive.app.remove')}
            destructive
            pending={remove.isPending}
            error={remove.error}
            errorView={
              <SaveError
                error={remove.error}
                onReload={() => {
                  remove.reset()
                  reload()
                }}
              />
            }
            onConfirm={() => remove.mutate(app.version, { onSuccess: () => setAsking(false) })}
          />
        </>
      ) : (
        <>
          <p className="max-w-4xl text-sm text-muted-foreground">{t('backup.drive.app.none')}</p>
          <div>
            <Button variant="outline" onClick={() => setCreating(true)}>
              {t('backup.drive.app.open')}
            </Button>
          </div>
        </>
      )}
      <Dialog open={creating} onOpenChange={setCreating}>
        <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t('backup.drive.app.dialogTitle')}</DialogTitle>
            <DialogDescription>{t('backup.drive.app.dialogText')}</DialogDescription>
          </DialogHeader>
          {creating && <AppForm onDone={() => setCreating(false)} />}
        </DialogContent>
      </Dialog>
    </div>
  )
}

interface AppValues {
  client_id: string
  client_secret: string
}

const toBody = (values: AppValues): Schemas['AppIn'] => ({
  client_id: values.client_id.trim(),
  client_secret: values.client_secret.trim(),
})

function AppForm({ onDone }: { onDone: () => void }) {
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
