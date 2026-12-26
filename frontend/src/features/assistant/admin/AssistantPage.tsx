import { useQueryClient } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { AgentSkillsPanel } from '@/features/agents/admin/AgentSkillsPanel'
import { AgentToolsForm } from '@/features/agents/admin/AgentToolsForm'
import { useAgentTools } from '@/features/agents/adminQueries'
import { agentKeys } from '@/features/agents/keys'
import { useAgent } from '@/features/agents/adminQueries'
import { hasPermission, useMe } from '@/features/auth/queries'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { AssistantForm } from './AssistantForm'
import { useAssistant } from '../queries'
import { useAssistantSettings } from './queries'

/** The AI chat's settings: on or off, what it may do, and for the exact choice its
 *  single tools and skills (they are those of an ordinary agent). */
export function AssistantPage() {
  const { t } = useTranslation()
  const me = useMe()
  const settings = useAssistantSettings()
  const mine = useAssistant()
  if (settings.isPending) return <LoadingState />
  if (settings.isError) {
    return <ErrorState error={settings.error} onRetry={() => void settings.refetch()} />
  }
  return (
    <section className="flex flex-col gap-6">
      <PageHeader title={t('assistant.admin.title')} description={t('assistant.admin.intro')} />
      <div className="flex max-w-4xl flex-col gap-2 text-sm">
        {mine.data?.without_tools && (
          <p role="status" className="text-amber-800 dark:text-amber-300">
            {t('assistant.admin.withoutTools')}
          </p>
        )}
        <p>
          {t('assistant.admin.model')}{' '}
          {hasPermission(me, 'ai.manage') && (
            <Link to="/admin/ai/assignments" className="underline">
              {t('assistant.admin.modelLink')}
            </Link>
          )}
        </p>
        <p>{t('assistant.admin.toolsNeeded')}</p>
        <p>
          <HelpLink doc="chat">{t('assistant.admin.docs')}</HelpLink>
        </p>
      </div>
      <AssistantForm settings={settings.data} onReload={() => void settings.refetch()} />
      {settings.data.agent_id && <FineSettings agentId={settings.data.agent_id} />}
    </section>
  )
}

function FineSettings({ agentId }: { agentId: string }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const agent = useAgent(agentId)
  const tools = useAgentTools(agentId)
  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: agentKeys.detail(agentId) })
    void queryClient.invalidateQueries({ queryKey: agentKeys.list })
  }
  const failed = agent.error ?? tools.error
  if (failed) return <ErrorState error={failed} onRetry={reload} />
  if (!agent.data || !tools.data) return <LoadingState />
  return (
    <div className="flex flex-col gap-4">
      <p className="max-w-4xl text-sm text-muted-foreground">{t('assistant.admin.fine')}</p>
      <AgentSkillsPanel agent={agent.data} onReload={reload} />
      <AgentToolsForm chat shown={tools.data} onReload={reload} />
    </div>
  )
}
