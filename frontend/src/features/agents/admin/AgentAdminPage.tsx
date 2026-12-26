import { useQueryClient } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { agentKeys } from '../keys'
import { useAgent, useAgentTools } from '../adminQueries'
import { AgentLevelForm } from './AgentLevelForm'
import { AgentToolsForm } from './AgentToolsForm'
import { AgentTokensPanel } from '../external/AgentTokensPanel'
import { ExternalAgentTools } from '../external/ExternalAgentTools'
import { ExternalBadge } from '../external/ExternalBadge'
import { AgentSetup } from '../setup/AgentSetup'
import { EditBasics } from '../setup/EditBasics'
import { KnowledgeSection } from '../setup/KnowledgeSection'

/** One agent for its managers (`agent.manage`): everything it is made of
 *  (`setup/AgentSetup`). An external agent (plan M8) has no instructions, skills, runs
 *  or automations here: its page shows the tools its tokens can reach, its tokens and
 *  the spaces it sees. */
export function AgentAdminPage({ agentId }: { agentId: string }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const agent = useAgent(agentId)
  const tools = useAgentTools(agentId)
  const reload = () => void queryClient.invalidateQueries({ queryKey: agentKeys.detail(agentId) })

  if (agent.isPending) return <LoadingState />
  if (agent.isError) return <ErrorState error={agent.error} onRetry={() => void agent.refetch()} />
  const external = agent.data.kind === 'external'

  const levelAndTools = tools.isPending ? (
    <LoadingState />
  ) : tools.isError ? (
    <ErrorState error={tools.error} onRetry={() => void tools.refetch()} />
  ) : (
    <>
      <AgentLevelForm
        agentId={agentId}
        level={tools.data.level}
        maxLevel={tools.data.max_level}
        version={tools.data.version}
        onReload={reload}
        withheldNote={external ? t('agents.external.levelNote') : undefined}
        explainKey={external ? 'agents.external.levels' : undefined}
      />
      {external ? (
        <ExternalAgentTools shown={tools.data} onReload={reload} />
      ) : (
        <AgentToolsForm shown={tools.data} onReload={reload} />
      )}
    </>
  )

  return (
    <div className="flex flex-col gap-6">
      <div className="-mb-4">
        <Breadcrumbs label={t('common.breadcrumbs')} current={agent.data.name}>
          <Link to="/admin/agents" activeOptions={{ exact: true }}>
            {t('nav.agents')}
          </Link>
        </Breadcrumbs>
      </div>
      <PageHeader
        title={agent.data.name}
        description={agent.data.intro || t('agents.admin.fallbackDescription')}
        actions={<EditBasics agent={agent.data} />}
      >
        <div className="mt-2 flex flex-wrap gap-2">
          {external && <ExternalBadge />}
          <Badge variant="secondary">{t(`agents.status.${agent.data.status}`)}</Badge>
          <Badge variant="outline">{t('agents.level.badge', { level: agent.data.level })}</Badge>
        </div>
      </PageHeader>
      {external ? (
        <>
          {levelAndTools}
          <div className="grid gap-6 lg:grid-cols-2">
            <AgentTokensPanel agentId={agentId} name={agent.data.name} />
            <KnowledgeSection agent={agent.data} onReload={reload} />
          </div>
        </>
      ) : (
        <AgentSetup agent={agent.data} tools={levelAndTools} />
      )}
    </div>
  )
}
