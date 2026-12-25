import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useForm, type UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import type { ZodType } from 'zod'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Textarea } from '@/components/ui/textarea'
import { chatConnections, type Connection } from '@/features/ai/display'
import { useMe } from '@/features/auth/queries'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow } from '@/features/shared/opened'
import type { Schemas } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { AGENT_STATUSES } from './display'
import { agentQuery, useCreateAgent, useUpdateAgent, type Agent } from './queries'

type Create = Schemas['AgentCreate']
type Values = Pick<Agent, 'name' | 'intro' | 'status'>
// The body's own rules, judged on what this window asks for.
const schema = bodySchema('AgentCreate') as unknown as ZodType<Values, Values>

const FIELD_LABELS = {
  name: 'agents.fields.name',
  intro: 'agents.fields.intro',
  status: 'agents.fields.status',
}

const fieldsOf = ({ name, intro, status }: Values): Values => ({ name, intro, status })

/** What an agent is called, what it is for and whether it works (Jan, 25 Dec 2026: only
 *  that in the small window). Made, one goes on to its page, where everything else is
 *  set: instructions, spaces, tools, skills, tasks. `personal`: one's own agent, which
 *  takes one's model; an agent of the organisation begins with the first of
 *  `connections`' models and oneself as the person responsible. */
export function AgentDialog({
  open,
  agent,
  personal = false,
  connections = [],
  onOpenChange,
}: {
  open: boolean
  agent?: Agent
  personal?: boolean
  connections?: readonly Connection[]
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const done = () => onOpenChange(false)
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>
            {agent
              ? t('agents.edit.title', { name: agent.name })
              : t(personal ? 'agents.personal.createTitle' : 'agents.create.title')}
          </DialogTitle>
          <DialogDescription>
            {t(
              agent
                ? 'agents.edit.hint'
                : personal
                  ? 'agents.personal.createHint'
                  : 'agents.create.hint',
            )}
          </DialogDescription>
        </DialogHeader>
        {open &&
          (agent ? (
            <EditForm agent={agent} onDone={done} />
          ) : (
            <CreateForm personal={personal} connections={connections} onDone={done} />
          ))}
      </DialogContent>
    </Dialog>
  )
}

function Fields({ form }: { form: UseFormReturn<Values> }) {
  const { t } = useTranslation()
  const errors = form.formState.errors
  return (
    <>
      <Field label={t('agents.fields.name')} error={errors.name?.message}>
        {(props) => <Input {...props} {...form.register('name')} />}
      </Field>
      <Field
        label={t('agents.fields.intro')}
        hint={t('agents.fields.introHint')}
        error={errors.intro?.message}
      >
        {(props) => <Textarea {...props} rows={2} {...form.register('intro')} />}
      </Field>
      <Field label={t('agents.fields.status')} hint={t('agents.fields.statusHint')}>
        {(props) => (
          <NativeSelect {...props} {...form.register('status')}>
            {AGENT_STATUSES.map((status) => (
              <option key={status} value={status}>
                {t(`agents.status.${status}`)}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
    </>
  )
}

function Actions({
  disabled,
  submit,
  onDone,
}: {
  disabled: boolean
  submit: string
  onDone: () => void
}) {
  const { t } = useTranslation()
  return (
    <FormActions>
      <Button type="button" variant="outline" onClick={onDone}>
        {t('actions.cancel')}
      </Button>
      <Button type="submit" disabled={disabled}>
        {submit}
      </Button>
    </FormActions>
  )
}

function CreateForm({
  personal,
  connections,
  onDone,
}: {
  personal: boolean
  connections: readonly Connection[]
  onDone: () => void
}) {
  const { t } = useTranslation()
  const me = useMe()
  const navigate = useNavigate()
  const create = useCreateAgent()
  // Read when sending: the connections may arrive after the dialog opened.
  const first = chatConnections(connections)[0]
  const model = first?.models[0]
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { name: '', intro: '', status: personal ? 'active' : 'draft' },
  })
  const bodyOf = (values: Values): Create =>
    personal
      ? { ...fieldsOf(values), personal: true }
      : {
          ...fieldsOf(values),
          connection_id: first?.id ?? null,
          model: model ?? null,
          responsible_user_id: me?.user.id ?? null,
        }
  const submit = form.handleSubmit((values) =>
    create.mutate(bodyOf(values), {
      onSuccess: (made) => {
        onDone()
        void navigate({
          to: personal ? '/my-agents/$agentId' : '/admin/agents/$agentId',
          params: { agentId: made.id },
        })
      },
    }),
  )
  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <Fields form={form} />
      {!personal && (
        <p className="text-xs text-muted-foreground">
          {model
            ? t('agents.create.preset', { model, connection: first?.name })
            : t('agents.create.noModel')}
        </p>
      )}
      <SaveError error={create.error} />
      <Actions
        disabled={create.isPending || (!personal && !model)}
        submit={t('agents.create.submit')}
        onDone={onDone}
      />
    </form>
  )
}

function EditForm({ agent, onDone }: { agent: Agent; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateAgent(agent.id)
  const row = useOpenedRow(agent, fieldsOf)
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: fieldsOf(agent),
  })
  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...agentQuery(agent.id), staleTime: 0 }),
      update.reset,
    )
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        update.mutate(row.changes(fieldsOf(values)), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <Fields form={form} />
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <Actions disabled={update.isPending} submit={t('actions.save')} onDone={onDone} />
    </form>
  )
}
