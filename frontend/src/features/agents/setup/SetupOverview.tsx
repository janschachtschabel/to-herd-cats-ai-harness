import { CircleAlert, CircleCheck } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { useAgentSpaces } from '../adminQueries'
import { useUpdateAgent, type Agent } from '../queries'

/** What still keeps the agent from working, each with the way to it; else that it is
 *  ready. A draft or a paused agent is switched on right here. */
export function SetupOverview({ agent, onReload }: { agent: Agent; onReload: () => void }) {
  const { t } = useTranslation()
  const spaces = useAgentSpaces(agent.id)
  const update = useUpdateAgent(agent.id)
  const active = agent.status === 'active'
  // Nobody but its owner reaches a personal agent.
  const word = active && agent.owner_user_id ? 'activePersonal' : agent.status
  const missing = [
    !agent.instructions.trim() && ['agent-instructions', 'instructions'],
    !agent.reads_open_spaces &&
      !spaces.isPending &&
      !spaces.isError &&
      spaces.items.length === 0 && ['agent-spaces', 'spaces'],
  ].filter((entry): entry is [string, string] => Array.isArray(entry))
  const Icon = active && missing.length === 0 ? CircleCheck : CircleAlert
  return (
    <section
      aria-label={t('agents.setup.overview.label')}
      className="flex flex-col gap-2 rounded-lg border border-dashed p-4 text-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="flex items-start gap-2">
          <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span className="max-w-4xl">{t(`agents.setup.overview.${word}`)}</span>
        </p>
        {!active && (
          <Button
            size="sm"
            disabled={update.isPending}
            onClick={() => update.mutate({ status: 'active', version: agent.version })}
          >
            {t('agents.activate')}
          </Button>
        )}
      </div>
      {missing.length > 0 && (
        <ul className="list-inside list-disc">
          {missing.map(([target, word]) => (
            <li key={target}>
              <a href={`#${target}`} className="underline underline-offset-4">
                {t(`agents.setup.overview.missing.${word}`)}
              </a>
            </li>
          ))}
        </ul>
      )}
      <SaveError error={update.error} onReload={onReload} />
    </section>
  )
}
