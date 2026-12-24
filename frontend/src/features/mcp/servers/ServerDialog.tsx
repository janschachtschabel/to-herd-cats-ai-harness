import { useQueryClient } from '@tanstack/react-query'
import { useForm, useWatch } from 'react-hook-form'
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
import type { CreatedServer, Server } from '../display'
import { requiring } from '../required'
import { serverQuery, useCreateServer, useUpdateServer } from '../serverQueries'
import { ServerFields } from './ServerFields'
import {
  createBody,
  newServerValues,
  originChanged,
  serverValues,
  updateBody,
  urlChanged,
  type ServerValues,
} from './serverForm'

const createSchema = bodySchema('ServerCreate')
const updateSchema = bodySchema('ServerUpdate')

const FIELD_LABELS = {
  name: 'mcp.servers.fields.name',
  url: 'mcp.servers.fields.url',
  data_location: 'mcp.servers.fields.dataLocation',
  connector_scope: 'mcp.servers.fields.access',
  connector_id: 'mcp.servers.fields.access',
  oauth_client_id: 'mcp.servers.fields.access',
  enabled: 'mcp.servers.fields.enabled',
}
/** How the server is reached is one choice: the access and what it names. */
const TOGETHER = [['connector_scope', 'connector_id', 'oauth_client_id']]

/** The body's schema, plus: a shared access needs its connector. */
function serverResolver(toBody: (values: ServerValues) => unknown, create: boolean) {
  return requiring(bodyResolver(create ? createSchema : updateSchema, toBody), (values) =>
    values.connector_scope === 'shared' && values.connector_id === '' ? ['connector_id'] : [],
  )
}

/** Add a server by its address (no `server`), or change one. */
export function ServerDialog({
  open,
  server,
  onOpenChange,
  onCreated,
}: {
  open: boolean
  server?: Server
  onOpenChange: (open: boolean) => void
  onCreated?: (server: CreatedServer) => void
}) {
  const { t } = useTranslation()
  const done = () => onOpenChange(false)
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>
            {server ? t('mcp.servers.edit.title') : t('mcp.servers.create.title')}
          </DialogTitle>
          <DialogDescription>{t('mcp.servers.create.description')}</DialogDescription>
        </DialogHeader>
        {open &&
          (server ? (
            <EditForm server={server} onDone={done} />
          ) : (
            <CreateForm
              onDone={(created) => {
                done()
                onCreated?.(created)
              }}
              onCancel={done}
            />
          ))}
      </DialogContent>
    </Dialog>
  )
}

function CreateForm({
  onDone,
  onCancel,
}: {
  onDone: (server: CreatedServer) => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const create = useCreateServer()
  const form = useForm<ServerValues>({
    resolver: serverResolver(createBody, true),
    defaultValues: newServerValues(),
  })
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        create.mutate(createBody(values), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <ServerFields form={form} creating />
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {create.isPending ? t('mcp.servers.create.reading') : t('mcp.servers.create.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

function EditForm({ server, onDone }: { server: Server; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateServer(server.id)
  const row = useOpenedRow(server, (r) => updateBody(serverValues(r), r.version), TOGETHER)
  const form = useForm<ServerValues>({
    resolver: serverResolver((v) => updateBody(v, row.version), false),
    defaultValues: serverValues(server),
  })
  const url = useWatch({ control: form.control, name: 'url' })
  const moved = urlChanged(row.opened, url)
  const elsewhere = originChanged(row.opened, url)
  const scope = useWatch({ control: form.control, name: 'connector_scope' })
  const connector = useWatch({ control: form.control, name: 'connector_id' })
  const sharedStays = scope === 'shared' && connector === (row.opened.connector_id ?? '')

  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...serverQuery(server.id), staleTime: 0 }),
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
      <ServerFields form={form} />
      {moved && (
        <p role="note" className="text-sm text-amber-800 dark:text-amber-300">
          {t('mcp.servers.urlWithdraws')}
        </p>
      )}
      {elsewhere && (
        <p role="note" className="text-sm text-amber-800 dark:text-amber-300">
          {t('mcp.servers.originDisconnects')}
        </p>
      )}
      {elsewhere && sharedStays && (
        <label className="inline-flex items-center gap-2 text-sm">
          <input type="checkbox" {...form.register('keep_shared_connector')} />
          {t('mcp.servers.keepSharedConnector')}
        </label>
      )}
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
