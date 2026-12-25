import { Link } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { usePermission } from '@/features/auth/queries'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { CreateSpaceDialog } from '@/features/spaces/CreateSpaceDialog'
import { useTeamSpaces } from '@/features/spaces/queries'
import { SpaceIcon } from '@/features/spaces/SpaceIcon'
import type { Group } from '@/lib/api'

/** The spaces that belong to a team, and the way to a further one. */
export function TeamSpaces({ team }: { team: Group }) {
  const { t } = useTranslation()
  const canCreate = usePermission('space.create')
  const spaces = useTeamSpaces(team.id)
  const [creating, setCreating] = useState(false)
  return (
    <section aria-labelledby="team-spaces-heading" className="mb-8">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="team-spaces-heading" className="text-base font-semibold">
            {t('teams.spaces.title')}
          </h2>
          <p className="max-w-3xl text-sm text-muted-foreground">{t('teams.spaces.hint')}</p>
        </div>
        {canCreate && (
          <Button variant="outline" size="sm" onClick={() => setCreating(true)}>
            <Plus aria-hidden />
            {t('spaces.create.open')}
          </Button>
        )}
      </div>
      {spaces.isPending ? (
        <LoadingState rows={1} />
      ) : spaces.isError ? (
        <ErrorState error={spaces.error} onRetry={() => void spaces.refetch()} />
      ) : spaces.items.length === 0 ? (
        <EmptyState text={t('teams.spaces.empty')} />
      ) : (
        <ul className="flex flex-wrap gap-2">
          {spaces.items.map((space) => (
            <li key={space.id} className="min-w-0">
              <Link
                to="/spaces/$spaceId"
                params={{ spaceId: space.id }}
                className="flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium hover:bg-accent"
              >
                <SpaceIcon space={space} className="size-4" />
                <span className="truncate">{space.name}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={spaces.hasMore}
        loading={spaces.loadingMore}
        error={spaces.moreError}
        onLoad={spaces.loadMore}
      />
      <CreateSpaceDialog
        open={creating}
        onOpenChange={setCreating}
        team={{ id: team.id, name: team.name }}
      />
    </section>
  )
}
