import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { hasPermission, useMe } from '@/features/auth/queries'
import { AutomationFormDialog } from '@/features/automations/AutomationFormDialog'
import { AutomationList } from '@/features/automations/AutomationList'
import { useAgentAutomations, useMyAgentAutomations } from '@/features/automations/queries'
import type { Agent } from '../queries'
import { TasksLink } from '../TasksHint'
import { SetupSection } from './SetupSection'
import { TasksFromInstructions } from './TasksFromInstructions'

/** When the agent works: whenever someone asks it, and by its tasks (once, on a
 *  schedule, a regular look), which are made right here. */
export function TasksSection({ agent, unsaved }: { agent: Agent; unsaved: boolean }) {
  const { t } = useTranslation()
  const me = useMe()
  const [creating, setCreating] = useState(false)
  const draft = agent.status === 'draft'
  return (
    <SetupSection
      id="agent-tasks"
      title={t('automations.agent.title')}
      hint={t(
        agent.owner_user_id ? 'automations.agent.descriptionOwn' : 'automations.agent.description',
      )}
      actions={
        hasPermission(me, 'ai.use') && (
          <Button size="sm" disabled={draft} onClick={() => setCreating(true)}>
            <Plus aria-hidden />
            {t('automations.create')}
          </Button>
        )
      }
    >
      {draft && <p className="text-sm">{t('automations.agent.draft')}</p>}
      {hasPermission(me, 'ai.use') && <TasksFromInstructions agent={agent} unsaved={unsaved} />}
      {agent.owner_user_id ? <OwnTasks agentId={agent.id} /> : <AllTasks agentId={agent.id} />}
      {hasPermission(me, 'ai.use') && (
        <p className="text-sm">
          <TasksLink />
        </p>
      )}
      <AutomationFormDialog
        open={creating}
        onOpenChange={setCreating}
        agent={{ id: agent.id, name: agent.name }}
      />
    </SetupSection>
  )
}

function AllTasks({ agentId }: { agentId: string }) {
  const { t } = useTranslation()
  const list = useAgentAutomations(agentId)
  return <AutomationList list={list} emptyText={t('automations.agent.empty')} showOwner />
}

function OwnTasks({ agentId }: { agentId: string }) {
  const { t } = useTranslation()
  const list = useMyAgentAutomations(agentId)
  return <AutomationList list={list} emptyText={t('automations.agent.empty')} />
}
