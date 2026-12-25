import { Link } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import type { Schemas } from '@/lib/api'
import { AiAdminTabs } from '../AiAdminTabs'
import { useAssignments, type Assignments } from '../assignmentQueries'
import type { Connection } from '../display'
import { useConnections } from '../queries'
import { DefaultAssignment } from './DefaultAssignment'
import { GroupAssignments } from './GroupAssignments'
import { PersonalAgentsSwitch } from './PersonalAgentsSwitch'
import { UserAssignments } from './UserAssignments'

/** Who uses which model (`ai.manage`): person before group before the standard. */
export function AssignmentsPage() {
  const { t } = useTranslation()
  const assignments = useAssignments()
  const connections = useConnections()
  // A reload after a conflict starts the edited parts afresh from the server's state;
  // one that fails leaves them as they are.
  const [generation, setGeneration] = useState(0)
  const reload = () => {
    void assignments.refetch().then((read) => {
      if (read.isSuccess) setGeneration((n) => n + 1)
    })
  }

  return (
    <div>
      <PageHeader
        title={t('ai.pageTitle', { tab: t('ai.tabs.assignments') })}
        description={t('ai.assignments.description')}
      />
      <AiAdminTabs />
      {!assignments.data && assignments.isError ? (
        <ErrorState error={assignments.error} onRetry={reload} />
      ) : connections.isError && connections.items.length === 0 ? (
        <ErrorState error={connections.error} onRetry={() => void connections.refetch()} />
      ) : !assignments.data || connections.isPending ? (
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
        <div className="flex flex-col gap-8">
          {assignments.isError && (
            <ErrorState error={assignments.error} onRetry={() => void assignments.refetch()} />
          )}
          <Edited
            key={generation}
            current={assignments.data}
            connections={connections.items}
            onReload={reload}
          />
        </div>
      )}
    </div>
  )
}

type Part = 'default' | 'groups'

/** The parts edited here share one version: the one they were read at. A change by
 *  somebody else is then a conflict; one's own saves move it on. While nothing here is
 *  touched the parts follow what is stored: the page may open with an older read. */
function Edited({
  current,
  connections,
  onReload,
}: {
  current: Assignments
  connections: readonly Connection[]
  onReload: () => void
}) {
  const [read, setRead] = useState(current)
  const [version, setVersion] = useState(current.overview.version)
  const [touched, setTouched] = useState<Record<Part, boolean>>({ default: false, groups: false })
  if (current.overview.version > version && !touched.default && !touched.groups) {
    setRead(current)
    setVersion(current.overview.version)
  }
  const touch = (part: Part, now: boolean) => setTouched((parts) => ({ ...parts, [part]: now }))
  const saved = (now: Schemas['AssignmentsOut']) => setVersion(now.version)
  const partSaved = (part: Part) => (now: Schemas['AssignmentsOut']) => {
    touch(part, false)
    saved(now)
  }
  const { overview } = current
  return (
    <div className="section-grid">
      <div className="flex flex-col gap-8">
        <DefaultAssignment
          key={`default-${read.overview.version}`}
          initial={read.overview.default}
          version={version}
          connections={connections}
          onTouched={() => touch('default', true)}
          onSaved={partSaved('default')}
          onReload={onReload}
        />
        <GroupAssignments
          key={`groups-${read.overview.version}`}
          initial={read.groups}
          version={version}
          connections={connections}
          onTouched={() => touch('groups', true)}
          onSaved={partSaved('groups')}
          onReload={onReload}
        />
      </div>
      <div className="flex flex-col gap-8">
        <UserAssignments connections={connections} />
        <PersonalAgentsSwitch
          overview={overview}
          onSaved={overview.version === version ? saved : undefined}
          onReload={onReload}
        />
      </div>
    </div>
  )
}
