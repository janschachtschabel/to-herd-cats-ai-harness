import { Activity, Bot, CalendarClock, Plug, ShieldCheck } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usesAi } from '@/features/ai/display'
import { usePendingApprovalCount } from '@/features/approvals/queries'
import { useMe } from '@/features/auth/queries'
import { CountBadge } from '@/features/shared/CountBadge'
import { NavGroup } from './groups/NavGroup'
import { pageItem } from './groups/pageItem'

/** "AI agents" (plan M6, M7, M8): releases waiting for me, my runs, my own agents,
 *  my automations, my connections to external servers. Shown to
 *  people with AI or who manage agents. */
export function AgentsSection() {
  const { t } = useTranslation()
  const ai = usesAi(useMe())
  // Only people with AI are asked for a release.
  const { count, more } = usePendingApprovalCount(ai)
  const badge = count > 0 && (
    <CountBadge label={t('nav.approvalsCount', { count })}>{more ? `${count}+` : count}</CountBadge>
  )
  const runs = pageItem('/runs', Activity, t('nav.myRuns'))
  const items = ai
    ? [
        pageItem('/approvals', ShieldCheck, t('nav.approvals'), { badge, waiting: count > 0 }),
        runs,
        pageItem('/my-agents', Bot, t('nav.myAgents')),
        pageItem('/automations', CalendarClock, t('nav.myAutomations')),
        pageItem('/my-connections', Plug, t('nav.myConnections')),
      ]
    : [runs]
  return <NavGroup id="agents" label={t('nav.agentWork')} parts={[{ key: 'all', items }]} />
}
