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
import { Callback } from './Callback'
import { ProviderFields } from './ProviderFields'
import {
  createBody,
  newProviderValues,
  providerResolver,
  providerValues,
  updateBody,
  type ProviderKind,
  type ProviderValues,
} from './providerForm'
import {
  oidcProviderQuery,
  useCreateOidcProvider,
  useUpdateOidcProvider,
  type OidcProvider,
} from './queries'

/** A secret typed here goes with the address the form shows, never to one set
 *  elsewhere meanwhile. */
const TOGETHER = [['issuer', 'client_secret']]

const FIELD_LABELS = {
  name: 'oidcAdmin.form.name',
  issuer: 'oidcAdmin.form.issuer',
  client_id: 'oidcAdmin.form.clientId',
  scopes: 'oidcAdmin.form.scopes',
  trust_email: 'oidcAdmin.form.trustEmail',
  allow_signup: 'oidcAdmin.form.allowSignup',
  allowed_domains: 'oidcAdmin.form.domains',
  enabled: 'oidcAdmin.form.enabled',
}

/** Set up a provider of `kind` (no `provider`) or change one. */
export function ProviderDialog({
  open,
  kind,
  provider,
  onOpenChange,
}: {
  open: boolean
  kind?: ProviderKind
  provider?: OidcProvider
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const done = () => onOpenChange(false)
  const shownKind = provider?.kind ?? kind ?? 'google'
  const title = provider
    ? t('oidcAdmin.form.edit')
    : shownKind === 'google'
      ? t('oidcAdmin.form.createGoogle')
      : t('oidcAdmin.form.createGeneric')
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>
            {provider
              ? t('oidcAdmin.form.editHint')
              : shownKind === 'google'
                ? t('oidcAdmin.form.googleHint')
                : t('oidcAdmin.form.genericHint')}
          </DialogDescription>
        </DialogHeader>
        {open &&
          (provider ? (
            <EditForm provider={provider} onDone={done} />
          ) : (
            <CreateForm kind={shownKind} onDone={done} />
          ))}
      </DialogContent>
    </Dialog>
  )
}

function CreateForm({ kind, onDone }: { kind: ProviderKind; onDone: () => void }) {
  const { t } = useTranslation()
  const create = useCreateOidcProvider()
  const form = useForm<ProviderValues>({
    resolver: providerResolver(undefined),
    defaultValues: newProviderValues(kind),
  })
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        create.mutate(createBody(values), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <ProviderFields form={form} creating />
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('oidcAdmin.form.submitCreate')}
        </Button>
      </FormActions>
    </form>
  )
}

function EditForm({ provider, onDone }: { provider: OidcProvider; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateOidcProvider(provider.id)
  const row = useOpenedRow(provider, (r) => updateBody(providerValues(r), r.version), TOGETHER)
  const form = useForm<ProviderValues>({
    resolver: providerResolver(row.current),
    defaultValues: providerValues(provider),
  })

  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...oidcProviderQuery(provider.id), staleTime: 0 }),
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
      <div className="flex flex-col gap-1.5">
        <span className="text-sm font-medium">{t('oidcAdmin.callback')}</span>
        <Callback url={row.current.callback_url} />
      </div>
      <ProviderFields form={form} secretSet={row.current.client_secret.set} />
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
