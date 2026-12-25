import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { MoreFailed } from '@/features/shared/states'
import { isOwnPersonal, sidebarSpaces } from '@/features/spaces/display'
import { useSidebarSpaces } from '@/features/spaces/queries'
import { SpaceIcon } from '@/features/spaces/SpaceIcon'
import { ListFailed, ListLoading } from './groups/ListNotes'
import { NavGroup } from './groups/NavGroup'
import { navLinkActive, navLinkClass } from './navStyles'

export function SpacesSection() {
  const { t } = useTranslation()
  const me = useMe()
  const spaces = useSidebarSpaces()
  const items = sidebarSpaces(spaces.items, me?.user.id).map((space) => ({
    key: space.id,
    path: `/spaces/${space.id}`,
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
  }))
  return (
    <NavGroup
      id="spaces"
      label={t('nav.spaces')}
      parts={[{ key: 'all', items }]}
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
