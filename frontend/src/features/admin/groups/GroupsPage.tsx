import { Link } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { CreateTeamDialog } from '@/features/teams/CreateTeamDialog'
import { GroupDialog } from './GroupDialog'
import { useGroups } from './queries'

export function GroupsPage() {
  const { t } = useTranslation()
  const groups = useGroups()
  const [creating, setCreating] = useState<'team' | 'group' | null>(null)

  return (
    <div>
      <PageHeader
        title={t('groups.title')}
        description={t('groups.description')}
        actions={
          <>
            <Button variant="outline" onClick={() => setCreating('group')}>
              {t('groups.create.open')}
            </Button>
            <Button onClick={() => setCreating('team')}>
              <Plus aria-hidden />
              {t('teams.create.open')}
            </Button>
          </>
        }
      />
      {groups.isPending ? (
        <LoadingState />
      ) : groups.isError ? (
        <ErrorState error={groups.error} onRetry={() => void groups.refetch()} />
      ) : groups.items.length === 0 ? (
        <EmptyState text={t('groups.empty')} />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{t('groups.fields.name')}</TableHead>
              <TableHead>{t('groups.fields.description')}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {groups.items.map((group) => (
              <TableRow key={group.id}>
                <TableCell>
                  <Link
                    to="/admin/groups/$groupId"
                    params={{ groupId: group.id }}
                    className="font-medium underline-offset-4 hover:underline"
                  >
                    {group.name}
                  </Link>
                  {group.is_team && (
                    <Badge variant="secondary" className="ml-2">
                      {t('teams.badge')}
                    </Badge>
                  )}
                </TableCell>
                <TableCell className="text-muted-foreground">{group.description}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <LoadMore
        hasMore={groups.hasMore}
        loading={groups.loadingMore}
        error={groups.moreError}
        onLoad={groups.loadMore}
      />
      <GroupDialog open={creating === 'group'} onOpenChange={() => setCreating(null)} />
      <CreateTeamDialog open={creating === 'team'} onOpenChange={() => setCreating(null)} />
    </div>
  )
}
