import { TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { SaveError } from '@/features/shared/forms'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import { useUpdateAgent, type Agent } from '../queries'
import { SetupSection } from './SetupSection'

/** From here on an agent writes pages, appointments and messages itself. */
const WRITES_FROM = 3

/** Whether the agent works on its own (Jan, 30 Dec 2026): switched on, it is not asked
 *  about its work inside the app, also when an event woke it or it read an e-mail from
 *  outside. Says what is asked about all the same, who may influence it, and when its
 *  level keeps it from writing. */
export function AutonomySection({ agent, onReload }: { agent: Agent; onReload: () => void }) {
  const { t } = useTranslation()
  const update = useUpdateAgent(agent.id)
  return (
    <SetupSection
      id="agent-autonomy"
      title={t('agents.autonomy.title')}
      hint={t('agents.autonomy.hint')}
    >
      <HelpSwitch
        checked={agent.autonomous}
        disabled={update.isPending}
        onChange={(autonomous) => update.mutate({ autonomous, version: agent.version })}
        label={t('agents.autonomy.label')}
        help={t('agents.autonomy.help')}
      />
      <p className="flex max-w-4xl items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-2 text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-100">
        <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
        <span>{t('agents.autonomy.warning')}</span>
      </p>
      {agent.autonomous && agent.level < WRITES_FROM && (
        <p role="status" className="text-sm">
          {t('agents.autonomy.levelLow', { level: agent.level })}
        </p>
      )}
      <SaveError error={update.error} onReload={onReload} />
    </SetupSection>
  )
}
