import { Link } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { AiAdminTabs } from '../AiAdminTabs'
import { useAssignments, useGroupAssignments } from '../assignmentQueries'
import { useConnections } from '../queries'
import { DefaultAssignment } from './DefaultAssignment'
import { GroupAssignments } from './GroupAssignments'
import { PersonalAgentsSwitch } from './PersonalAgentsSwitch'
import { UserAssignments } from './UserAssignments'

/** Who uses which model (`ai.manage`): person before group before the standard. */
export function AssignmentsPage() {
  const { t } = useTranslation()
  const overview = useAssignments()
  const groups = useGroupAssignments()
  const connections = useConnections()
  // A reload after a conflict starts the edited parts afresh from the server's state.
  const [generation, setGeneration] = useState(0)
  const reload = () => {
    void Promise.all([overview.refetch(), groups.refetch()]).then(() => setGeneration((n) => n + 1))
  }

  const failed = overview.error ?? groups.error ?? connections.error
  return (
    <div>
      <PageHeader
        title={t('ai.pageTitle', { tab: t('ai.tabs.assignments') })}
        description={t('ai.assignments.description')}
      />
      <AiAdminTabs />
      {failed ? (
        <ErrorState error={failed} onRetry={reload} />
      ) : !overview.data || groups.isPending || connections.isPending ? (
        <LoadingState />
      ) : connections.items.length === 0 ? (
        <EmptyState text={t('ai.assignments.noConnection')}>
          <Link
            to="/admin/ai"
            className="text-sm font-medium text-primary underline-offset-4 hover:underline"
          >
            {t('ai.toConnections')}
          </Link>
        </EmptyState>
      ) : (
        <div className="flex max-w-3xl flex-col gap-8">
          <DefaultAssignment
            key={`default-${generation}`}
            overview={overview.data}
            connections={connections.items}
            onReload={reload}
          />
          <GroupAssignments
            key={`groups-${generation}`}
            initial={groups.items}
            version={overview.data.version}
            connections={connections.items}
            onReload={reload}
          />
          <UserAssignments connections={connections.items} />
          <PersonalAgentsSwitch overview={overview.data} onReload={reload} />
        </div>
      )}
    </div>
  )
}
