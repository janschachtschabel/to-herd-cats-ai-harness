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
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow } from '@/features/shared/opened'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import type { Connection } from '../display'
import { connectionQuery, useCreateConnection, useUpdateConnection } from '../queries'
import { ConnectionFields } from './ConnectionFields'
import {
  connectionValues,
  createBody,
  fieldOf,
  newConnectionValues,
  updateBody,
  type ConnectionValues,
} from './form'

const createSchema = bodySchema('ConnectionCreate')
const updateSchema = bodySchema('ConnectionUpdate')

const FIELD_LABELS = {
  name: 'ai.connections.fields.name',
  base_url: 'ai.connections.fields.baseUrl',
  models: 'ai.connections.fields.models',
  prices: 'ai.connections.fields.prices',
  data_location: 'ai.connections.fields.dataLocation',
  purpose: 'ai.connections.fields.purpose',
  param_family: 'ai.connections.fields.paramFamily',
  extra_body: 'ai.connections.fields.reasoningEffort',
  max_concurrency: 'ai.connections.fields.maxConcurrency',
  requests_per_minute: 'ai.connections.fields.requestsPerMinute',
  enabled: 'ai.connections.fields.enabled',
}

/** A secret typed here goes with the address the form shows, never to one set
 *  elsewhere meanwhile. */
const TOGETHER = [['base_url', 'secret']]

/** Create a connection (no `connection`) or change one. */
export function ConnectionDialog({
  open,
  connection,
  onOpenChange,
}: {
  open: boolean
  connection?: Connection
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const done = () => onOpenChange(false)
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            {connection ? t('ai.connections.edit.title') : t('ai.connections.create.title')}
          </DialogTitle>
          <DialogDescription>{t('ai.connections.secretNote')}</DialogDescription>
        </DialogHeader>
        {open &&
          (connection ? (
            <EditForm connection={connection} onDone={done} />
          ) : (
            <CreateForm onDone={done} />
          ))}
      </DialogContent>
    </Dialog>
  )
}

function CreateForm({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const create = useCreateConnection()
  const form = useForm<ConnectionValues>({
    resolver: bodyResolver(createSchema, createBody, fieldOf),
    defaultValues: newConnectionValues(),
  })
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        create.mutate(createBody(values), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <ConnectionFields form={form} creating />
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('ai.connections.create.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

function EditForm({ connection, onDone }: { connection: Connection; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateConnection(connection.id)
  const row = useOpenedRow(connection, (r) => updateBody(connectionValues(r), r.version), TOGETHER)
  const form = useForm<ConnectionValues>({
    resolver: bodyResolver(
      updateSchema,
      (v: ConnectionValues) => updateBody(v, row.version),
      fieldOf,
    ),
    defaultValues: connectionValues(connection),
  })

  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...connectionQuery(connection.id), staleTime: 0 }),
      update.reset,
    )

  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        update.mutate(row.changes(updateBody(values, row.version)), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <ConnectionFields
        form={form}
        secretSet={connection.secret.set}
        storedUrl={row.opened.base_url}
      />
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
