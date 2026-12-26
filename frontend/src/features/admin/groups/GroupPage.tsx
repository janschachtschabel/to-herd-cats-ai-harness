import { Link, useNavigate } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { GroupDialog } from './GroupDialog'
import { GroupMembers } from './GroupMembers'
import { useDeleteGroup, useGroup } from './queries'
import { TeamSpaces } from './TeamSpaces'

export function GroupPage({ groupId }: { groupId: string }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const group = useGroup(groupId)
  const remove = useDeleteGroup()
  const [editing, setEditing] = useState(false)
  const [deleting, setDeleting] = useState(false)

  if (group.isPending) return <LoadingState />
  if (group.isError) return <ErrorState error={group.error} onRetry={() => void group.refetch()} />

  return (
    <div>
      <div className="mb-2">
        <Breadcrumbs label={t('common.breadcrumbs')} current={group.data.name}>
          <Link to="/admin/groups" activeOptions={{ exact: true }}>
            {t('groups.title')}
          </Link>
        </Breadcrumbs>
      </div>
      <PageHeader
        title={group.data.name}
        description={
          group.data.description ||
          t(group.data.is_team ? 'teams.fallbackDescription' : 'groups.fallbackDescription')
        }
        actions={
          <>
            <Button variant="outline" onClick={() => setEditing(true)}>
              {t('actions.edit')}
            </Button>
            <Button
              variant="destructive"
              onClick={() => {
                remove.reset()
                setDeleting(true)
              }}
            >
              {t('actions.delete')}
            </Button>
          </>
        }
      />
      {group.data.is_team && <TeamSpaces team={group.data} />}
      <section aria-labelledby="group-members-heading">
        <h2 id="group-members-heading" className="mb-3 text-base font-semibold">
          {t(group.data.is_team ? 'teams.members.title' : 'groups.members.title')}
        </h2>
        <GroupMembers groupId={groupId} isTeam={group.data.is_team} />
      </section>
      <GroupDialog open={editing} group={group.data} onOpenChange={setEditing} />
      <ConfirmDialog
        open={deleting}
        title={t(group.data.is_team ? 'teams.delete.title' : 'groups.delete.title')}
        text={t(group.data.is_team ? 'teams.delete.text' : 'groups.delete.text', {
          name: group.data.name,
        })}
        confirmLabel={t('actions.delete')}
        destructive
        pending={remove.isPending}
        error={remove.error}
        onConfirm={() =>
          remove.mutate(groupId, { onSuccess: () => void navigate({ to: '/admin/groups' }) })
        }
        onOpenChange={setDeleting}
      />
    </div>
  )
}
