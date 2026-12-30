import { useQueryClient } from '@tanstack/react-query'
import { useRef, type ReactNode } from 'react'
import { PageSections } from '@/features/shared/PageSections'
import { AgentSkillsPanel } from '../admin/AgentSkillsPanel'
import { agentKeys } from '../keys'
import type { Agent } from '../queries'
import { AutonomySection } from './AutonomySection'
import { InstructionsForm } from './InstructionsForm'
import { KnowledgeSection } from './KnowledgeSection'
import { ModelForm } from './ModelForm'
import { SetupOverview } from './SetupOverview'
import { TasksSection } from './TasksSection'

/** Everything that makes an agent, in the order one sets it up: what it is told, what it
 *  sees, its skills, when it works, whether it works on its own, what it may do (`tools`: level and tools) and, for an
 *  agent of the organisation, its model and limits. Every part saves by itself. */
export function AgentSetup({ agent, tools }: { agent: Agent; tools: ReactNode }) {
  const queryClient = useQueryClient()
  const reload = () => void queryClient.invalidateQueries({ queryKey: agentKeys.detail(agent.id) })
  const sections = useRef<HTMLDivElement>(null)
  return (
    <>
      <SetupOverview agent={agent} onReload={reload} />
      <PageSections within={sections} level="h2" />
      <div ref={sections} className="contents">
        <div className="grid items-start gap-6 xl:grid-cols-2">
          <InstructionsForm agent={agent} onReload={reload} />
          <KnowledgeSection agent={agent} onReload={reload} />
        </div>
        <div className="grid items-start gap-6 xl:grid-cols-2">
          <AgentSkillsPanel agent={agent} onReload={reload} />
          <TasksSection agent={agent} />
        </div>
        <AutonomySection agent={agent} onReload={reload} />
        {tools}
        {!agent.owner_user_id && <ModelForm agent={agent} onReload={reload} />}
      </div>
    </>
  )
}
