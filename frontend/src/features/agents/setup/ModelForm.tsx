import { useId, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { TargetPicker } from '@/features/ai/assignments/TargetPicker'
import { useConnections } from '@/features/ai/queries'
import { hasPermission, useMe } from '@/features/auth/queries'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, SaveError } from '@/features/shared/forms'
import type { DirectoryEntry } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { useUpdateAgent, type Agent } from '../queries'
import { SetupSection } from './SetupSection'
import { useSectionDraft } from './useSectionDraft'

const NONE = new Set<string>()
/** A model is one of its connection's. */
const TOGETHER = [['connection_id', 'model']]
const LABELS = {
  connection_id: 'agents.fields.model',
  model: 'agents.fields.model',
  responsible_user_id: 'agents.fields.responsible',
  max_steps: 'agents.fields.maxSteps',
  max_runtime_seconds: 'agents.fields.maxRuntime',
}

const valueOf = (agent: Agent) => ({
  connection_id: agent.connection_id ?? '',
  model: agent.model ?? '',
  responsible_user_id: agent.responsible_user_id,
  max_steps: agent.max_steps,
  max_runtime_seconds: agent.max_runtime_seconds,
})

const stored = (agent: Agent) => ({ value: valueOf(agent), version: agent.version })

/** Which model answers, who is responsible, and how far one run may go (an agent of the
 *  organisation; a personal one takes all of it from its owner). */
export function ModelForm({ agent, onReload }: { agent: Agent; onReload: () => void }) {
  const { t } = useTranslation()
  const connections = useConnections(hasPermission(useMe(), 'ai.manage'))
  const save = useUpdateAgent(agent.id)
  const draft = useSectionDraft(stored(agent), save.error, TOGETHER)
  const { value } = draft
  const hintId = useId()
  const [picked, setPicked] = useState<DirectoryEntry | null>(null)
  const person: DirectoryEntry | null =
    picked?.id === value.responsible_user_id
      ? picked
      : value.responsible_user_id === agent.responsible_user_id
        ? {
            type: 'user',
            id: agent.responsible_user_id,
            name: agent.responsible_name ?? t('agents.fields.currentResponsible'),
          }
        : null
  const issues = bodySchema('AgentUpdate').safeParse({ version: 0, ...value }).error?.issues ?? []
  const said = (field: string) => issues.find((issue) => issue.path[0] === field)?.message
  const noModel = !value.connection_id || !value.model

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const settle = draft.sent()
    save.mutate(draft.body(), { onSuccess: (saved) => settle(stored(saved)) })
  }
  return (
    <SetupSection
      id="agent-model"
      title={t('agents.setup.model.title')}
      hint={t('agents.setup.model.hint')}
    >
      <form onSubmit={submit} noValidate className="flex flex-col gap-4">
        <div className="flex flex-col gap-1">
          <TargetPicker
            connections={connections.items}
            value={
              value.connection_id
                ? { connection_id: value.connection_id, model: value.model }
                : null
            }
            label={t('agents.fields.model')}
            describedBy={hintId}
            onChange={(next) =>
              draft.change({ connection_id: next?.connection_id ?? '', model: next?.model ?? '' })
            }
          />
          <p id={hintId} className="text-xs text-muted-foreground">
            {t('agents.fields.modelHint')}
          </p>
          {noModel && (
            <p className="text-xs text-destructive">{t('agents.fields.modelRequired')}</p>
          )}
        </div>
        <Field
          label={t('agents.fields.responsible')}
          hint={t('agents.fields.responsibleHint')}
          error={value.responsible_user_id ? undefined : t('agents.fields.responsibleRequired')}
        >
          {(props) => (
            <DirectoryCombobox
              control={props}
              type="user"
              selected={person}
              exclude={NONE}
              onSelect={(entry) => {
                setPicked(entry)
                draft.change({ responsible_user_id: entry?.id ?? '' })
              }}
            />
          )}
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <NumberField
            label={t('agents.fields.maxSteps')}
            hint={t('agents.fields.maxStepsHint')}
            error={said('max_steps')}
            max={25}
            min={1}
            value={value.max_steps}
            onChange={(max_steps) => draft.change({ max_steps })}
          />
          <NumberField
            label={t('agents.fields.maxRuntime')}
            hint={t('agents.fields.maxRuntimeHint')}
            error={said('max_runtime_seconds')}
            max={600}
            min={10}
            value={value.max_runtime_seconds}
            onChange={(max_runtime_seconds) => draft.change({ max_runtime_seconds })}
          />
        </div>
        <ChangedMeanwhile fields={draft.meanwhile} labels={LABELS} />
        <SaveError error={save.error} onReload={onReload} />
        <div>
          <Button
            type="submit"
            size="sm"
            disabled={!draft.changed || noModel || issues.length > 0 || save.isPending}
          >
            {t('agents.setup.model.save')}
          </Button>
        </div>
      </form>
    </SetupSection>
  )
}

function NumberField({
  value,
  onChange,
  min,
  max,
  ...field
}: {
  label: string
  hint: string
  error?: string
  min: number
  max: number
  value: number
  onChange: (value: number) => void
}) {
  return (
    <Field {...field}>
      {(props) => (
        <Input
          {...props}
          type="number"
          min={min}
          max={max}
          value={Number.isNaN(value) ? '' : value}
          onChange={(e) => onChange(e.target.valueAsNumber)}
        />
      )}
    </Field>
  )
}
