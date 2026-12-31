import { useEffect, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, SaveError } from '@/features/shared/forms'
import { bodySchema } from '@/lib/schemas'
import { useUpdateAgent, type Agent } from '../queries'
import { SetupSection } from './SetupSection'
import { useSectionDraft } from './useSectionDraft'

const MAX_INSTRUCTIONS = 20_000
const LABELS = { instructions: 'agents.fields.instructions' }

const stored = ({ instructions, version }: Agent) => ({ value: { instructions }, version })

/** What the agent is told: its task, its tone, its limits. Saves by itself, and
 *  says whether something typed is not saved yet (`onUnsaved`). */
export function InstructionsForm({
  agent,
  onReload,
  onUnsaved,
}: {
  agent: Agent
  onReload: () => void
  onUnsaved: (unsaved: boolean) => void
}) {
  const { t } = useTranslation()
  const save = useUpdateAgent(agent.id)
  const draft = useSectionDraft(stored(agent), save.error)
  const { changed } = draft
  useEffect(() => onUnsaved(changed), [changed, onUnsaved])
  const text = draft.value.instructions
  const problem = bodySchema('AgentUpdate').safeParse({ version: 0, instructions: text }).error
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const settle = draft.sent()
    save.mutate(draft.body(), { onSuccess: (saved) => settle(stored(saved)) })
  }
  return (
    <SetupSection
      id="agent-instructions"
      title={t('agents.setup.instructions.title')}
      hint={t('agents.setup.instructions.hint')}
    >
      <form onSubmit={submit} noValidate className="flex flex-col gap-3">
        <Field
          label={t('agents.fields.instructions')}
          hint={t(
            agent.owner_user_id
              ? 'agents.setup.instructions.count'
              : 'agents.fields.instructionsHint',
            { count: text.length, max: MAX_INSTRUCTIONS },
          )}
          error={problem?.issues[0]?.message}
        >
          {(props) => (
            <Textarea
              {...props}
              rows={10}
              value={text}
              placeholder={t('agents.setup.instructions.example')}
              onChange={(e) => draft.change({ instructions: e.target.value })}
            />
          )}
        </Field>
        <ChangedMeanwhile fields={draft.meanwhile} labels={LABELS} />
        <SaveError error={save.error} onReload={onReload} />
        <div>
          <Button
            type="submit"
            size="sm"
            disabled={!draft.changed || Boolean(problem) || save.isPending}
          >
            {t('agents.setup.instructions.save')}
          </Button>
        </div>
      </form>
    </SetupSection>
  )
}
