import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { chatConnections, type Connection } from '@/features/ai/display'
import { useMe } from '@/features/auth/queries'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow } from '@/features/shared/opened'
import type { DirectoryEntry, Schemas } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { AgentFields } from './AgentFields'
import { agentQuery, useCreateAgent, useUpdateAgent, type Agent } from './queries'

type Values = Schemas['AgentCreate']
const schema = bodySchema('AgentCreate')

const FIELD_LABELS = {
  name: 'agents.fields.name',
  intro: 'agents.fields.intro',
  instructions: 'agents.fields.instructions',
  connection_id: 'agents.fields.model',
  model: 'agents.fields.model',
  responsible_user_id: 'agents.fields.responsible',
  status: 'agents.fields.status',
  max_steps: 'agents.fields.maxSteps',
  max_runtime_seconds: 'agents.fields.maxRuntime',
}
/** A model is one of its connection's. */
const TOGETHER = [['connection_id', 'model']]

const fieldsOf = (values: Values | Agent) => ({
  name: values.name,
  intro: values.intro,
  instructions: values.instructions,
  connection_id: values.connection_id,
  model: values.model,
  responsible_user_id: values.responsible_user_id,
  status: values.status,
  max_steps: values.max_steps,
  max_runtime_seconds: values.max_runtime_seconds,
})

/** Create an agent (no `agent`) or change one (with its version; 409 on a stale one). */
export function AgentDialog({
  open,
  agent,
  connections,
  onOpenChange,
}: {
  open: boolean
  agent?: Agent
  connections: readonly Connection[]
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const done = () => onOpenChange(false)
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            {agent ? t('agents.edit.title', { name: agent.name }) : t('agents.create.title')}
          </DialogTitle>
        </DialogHeader>
        {open &&
          (agent ? (
            <EditForm agent={agent} connections={connections} onDone={done} />
          ) : (
            <CreateForm connections={connections} onDone={done} />
          ))}
      </DialogContent>
    </Dialog>
  )
}

function Actions({
  pending,
  submit,
  onDone,
}: {
  pending: boolean
  submit: string
  onDone: () => void
}) {
  const { t } = useTranslation()
  return (
    <FormActions>
      <Button type="button" variant="outline" onClick={onDone}>
        {t('actions.cancel')}
      </Button>
      <Button type="submit" disabled={pending}>
        {submit}
      </Button>
    </FormActions>
  )
}

function CreateForm({
  connections,
  onDone,
}: {
  connections: readonly Connection[]
  onDone: () => void
}) {
  const { t } = useTranslation()
  const me = useMe()
  const create = useCreateAgent()
  const first = chatConnections(connections)[0]
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: '',
      intro: '',
      instructions: '',
      connection_id: first?.id ?? '',
      model: first?.models[0] ?? '',
      responsible_user_id: me?.user.id ?? '',
      status: 'draft',
      max_steps: 25,
      max_runtime_seconds: 600,
    },
  })
  // The connections may be read after the dialog opened: the first model is offered
  // then too, unless something was chosen.
  useEffect(() => {
    if (!first || form.getValues('connection_id')) return
    form.setValue('connection_id', first.id, { shouldValidate: form.formState.isSubmitted })
    form.setValue('model', first.models[0] ?? '', { shouldValidate: form.formState.isSubmitted })
  }, [first, form])
  const responsible: DirectoryEntry | null = me
    ? { type: 'user', id: me.user.id, name: me.user.name }
    : null
  return (
    <form
      onSubmit={form.handleSubmit((values) => create.mutate(values, { onSuccess: onDone }))}
      noValidate
      className="flex flex-col gap-4"
    >
      <AgentFields form={form} connections={connections} responsible={responsible} />
      <SaveError error={create.error} />
      <Actions pending={create.isPending} submit={t('agents.create.submit')} onDone={onDone} />
    </form>
  )
}

function EditForm({
  agent,
  connections,
  onDone,
}: {
  agent: Agent
  connections: readonly Connection[]
  onDone: () => void
}) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateAgent(agent.id)
  const row = useOpenedRow(agent, fieldsOf, TOGETHER)
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: fieldsOf(agent),
  })
  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...agentQuery(agent.id), staleTime: 0 }),
      update.reset,
    )
  const responsible: DirectoryEntry = {
    type: 'user',
    id: agent.responsible_user_id,
    name: agent.responsible_name ?? t('agents.fields.currentResponsible'),
  }
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        update.mutate(row.changes(fieldsOf(values)), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <AgentFields form={form} connections={connections} responsible={responsible} />
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <Actions pending={update.isPending} submit={t('actions.save')} onDone={onDone} />
    </form>
  )
}
