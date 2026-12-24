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
import { useOpenedRow, freshFromList } from '@/features/shared/opened'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { useCreateClient, useUpdateClient } from '../connectorQueries'
import type { OAuthClient } from '../display'
import { mcpKeys } from '../keys'
import { requiring } from '../required'
import {
  clientValues,
  createBody,
  endpointsMoved,
  fieldOf,
  missingSecret,
  newClientValues,
  updateBody,
  type ClientValues,
} from './clientForm'
import { ClientFields } from './ClientFields'

const createSchema = bodySchema('ClientCreate')
const updateSchema = bodySchema('ClientUpdate')

/** A secret typed here goes with the address the form shows, never to one set
 *  elsewhere meanwhile. */
const TOGETHER = [
  ['authorization_endpoint', 'token_endpoint', 'revocation_endpoint', 'client_secret'],
]

const FIELD_LABELS = {
  name: 'mcp.clients.fields.name',
  authorization_endpoint: 'mcp.clients.fields.authorizationEndpoint',
  token_endpoint: 'mcp.clients.fields.tokenEndpoint',
  revocation_endpoint: 'mcp.clients.fields.revocationEndpoint',
  client_id: 'mcp.clients.fields.clientId',
  token_auth: 'mcp.clients.fields.tokenAuth',
  scopes: 'mcp.clients.fields.scopes',
  resource: 'mcp.clients.fields.resource',
  issuer: 'mcp.clients.fields.issuer',
  issuer_in_response: 'mcp.clients.fields.issuerInResponse',
}

/** Register an OAuth app (no `client`; its fields can be read from a server's
 *  metadata) or change one. */
export function ClientDialog({
  open,
  client,
  onOpenChange,
}: {
  open: boolean
  client?: OAuthClient
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const done = () => onOpenChange(false)
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>
            {client ? t('mcp.clients.edit.title') : t('mcp.clients.create.title')}
          </DialogTitle>
          <DialogDescription>{t('mcp.clients.create.description')}</DialogDescription>
        </DialogHeader>
        {open &&
          (client ? <EditForm client={client} onDone={done} /> : <CreateForm onDone={done} />)}
      </DialogContent>
    </Dialog>
  )
}

function CreateForm({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const create = useCreateClient()
  const form = useForm<ClientValues>({
    resolver: requiring(bodyResolver(createSchema, createBody, fieldOf), missingSecret),
    defaultValues: newClientValues(),
  })
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        create.mutate(createBody(values), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <ClientFields form={form} creating />
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('mcp.clients.create.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

function EditForm({ client, onDone }: { client: OAuthClient; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateClient(client.id)
  const row = useOpenedRow(client, (r) => updateBody(clientValues(r), r.version), TOGETHER)
  const toBody = (values: ClientValues) => updateBody(values, row.version)
  const form = useForm<ClientValues>({
    resolver: requiring(bodyResolver(updateSchema, toBody, fieldOf), missingSecret),
    defaultValues: clientValues(client),
  })
  const reload = () =>
    row.reload(
      () => freshFromList<OAuthClient>(queryClient, mcpKeys.clients, client.id),
      update.reset,
    )
  const watched = useWatch({ control: form.control }) as ClientValues
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        update.mutate(row.changes(toBody(values)), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <ClientFields form={form} creating={false} secretStored={client.has_client_secret} />
      {endpointsMoved(row.opened, watched) && (
        <>
          <p role="note" className="text-sm text-amber-800 dark:text-amber-300">
            {t('mcp.clients.endpointsDisconnect')}
          </p>
          <label className="inline-flex items-center gap-2 text-sm">
            <input type="checkbox" {...form.register('keep_shared_connectors')} />
            {t('mcp.clients.keepSharedConnectors')}
          </label>
        </>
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
