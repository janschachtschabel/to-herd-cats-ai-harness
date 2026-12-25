import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { MoreFailed } from '@/features/shared/states'
import { isOwnPersonal, sidebarSpaces } from '@/features/spaces/display'
import { useSidebarSpaces } from '@/features/spaces/queries'
import { SpaceIcon } from '@/features/spaces/SpaceIcon'
import { spacesByTeam } from '@/features/spaces/teams'
import type { Space } from '@/lib/api'
import { ListFailed, ListLoading } from './groups/ListNotes'
import { NavGroup } from './groups/NavGroup'
import { navLinkActive, navLinkClass } from './navStyles'

export function SpacesSection() {
  const { t } = useTranslation()
  const me = useMe()
  const spaces = useSidebarSpaces()
  const listed = sidebarSpaces(spaces.items, me?.user.id)
  const itemOf = (space: Space) => ({
    key: space.id,
    path: `/spaces/${space.id}`,
    // Hers and those of everyone show even below many teams.
    early: space.kind !== 'team',
    link: (
      <Link
        to="/spaces/$spaceId"
        params={{ spaceId: space.id }}
        className={navLinkClass}
        activeProps={navLinkActive}
      >
        <SpaceIcon space={space} className="size-4" />
        <span className="truncate">
          {isOwnPersonal(space, me?.user.id) ? t('spaces.mine') : space.name}
        </span>
      </Link>
    ),
  })
  // One's own space belongs to no team and stands above them all.
  const own = listed.filter((space) => space.kind === 'personal')
  const teams = spacesByTeam(listed.filter((space) => space.kind !== 'personal'))
  const grouped = teams.some((group) => group.team)
  const parts = [
    { key: 'own', items: own.map(itemOf) },
    ...teams.map(({ team, spaces: ofTeam }) => ({
      key: team?.id ?? 'no-team',
      label: grouped ? (team?.name ?? t('spaces.noTeam.title')) : undefined,
      items: ofTeam.map(itemOf),
    })),
  ]
  return (
    <NavGroup
      id="spaces"
      label={t('nav.spaces')}
      parts={parts}
      note={spaces.isPending && <ListLoading />}
      failure={spaces.isError && <ListFailed text={t('nav.spacesFailed')} />}
      after={
        <>
          <MoreFailed error={spaces.loadingMore ? null : spaces.moreError} />
          {spaces.hasMore && (
            <button
              type="button"
              className={navLinkClass}
              onClick={spaces.loadMore}
              disabled={spaces.loadingMore}
            >
              {spaces.loadingMore ? t('states.loadingMore') : t('nav.moreSpaces')}
            </button>
          )}
        </>
      }
      foot={{
        path: '/spaces',
        link: (
          <Link
            to="/spaces"
            activeOptions={{ exact: true }}
            className={navLinkClass + ' text-sidebar-muted-foreground'}
            activeProps={navLinkActive}
          >
            {t('nav.allSpaces')}
          </Link>
        ),
      }}
    />
  )
}
