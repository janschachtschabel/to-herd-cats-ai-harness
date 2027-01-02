import { Link, Outlet, useMatchRoute, useParams, useSearch } from '@tanstack/react-router'
import { Settings } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { LostWords } from '@/features/boards/LostWords'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { isOwnPersonal } from '@/features/spaces/display'
import { useSpace } from '@/features/spaces/queries'
import { SpaceIcon } from '@/features/spaces/SpaceIcon'
import type { Space } from '@/lib/api'
import { wikiAbilities } from './abilities'
import { KeptByAi } from './care/KeptByAi'
import { NewPageDialog } from './NewPageDialog'
import { useTree } from './queries'
import { type SpaceView, SpaceTabs } from './SpaceTabs'
import { SpaceMenu } from './transfer/SpaceMenu'
import { pageNames } from './obsidian/names'
import { WikiContext, type Wiki } from './WikiContext'
import { WikiTreePanel } from './WikiTreePanel'

/** The views with an address of their own; every other one is the wiki's. */
const VIEWS = [
  'files',
  'proposals',
  'whiteboards',
  'calendar',
  'board',
  'epics',
  'sprints',
  'backlog',
  'skills',
  'automations',
  'settings',
] as const satisfies readonly SpaceView[]

/** A space: its page tree on the left, the page (or trash) on the right;
 *  every other view (files, tickets, settings) takes the whole width, without the tree. */
export function WikiLayout({ spaceId }: { spaceId: string }) {
  const space = useSpace(spaceId)
  const { view } = useSearch({ strict: false })
  const { boardId } = useParams({ strict: false })
  const editing = view === 'live' || view === 'edit'
  if (space.isPending) return <LoadingState />
  // A failed refetch never closes an open editor (see `PageScreen`).
  if (space.isError && !(space.data && editing))
    return (
      <div className="flex flex-col gap-6">
        <ErrorState error={space.error} onRetry={() => void space.refetch()} />
        {boardId && <LostWords boardId={boardId} />}
      </div>
    )
  return <WikiFrame space={space.data} />
}

function WikiFrame({ space }: { space: Space }) {
  const { t } = useTranslation()
  const me = useMe()
  const tree = useTree(space.id)
  const [creating, setCreating] = useState<{ title?: string; parentId?: string | null } | null>(
    null,
  )
  const [tagFilter, setTagFilter] = useState<string | null>(null)
  const [reviewFilter, setReviewFilter] = useState(false)
  const nodes = useMemo(() => tree.data ?? [], [tree.data])
  const wiki: Wiki = useMemo(
    () => ({
      space,
      me,
      abilities: wikiAbilities(space, me),
      nodes,
      titles: pageNames(nodes),
      createPage: (initial) => setCreating(initial ?? {}),
      tagFilter,
      filterByTag: setTagFilter,
      reviewFilter,
      filterByReview: setReviewFilter,
    }),
    [space, me, nodes, tagFilter, reviewFilter],
  )
  const { abilities } = wiki
  const matchRoute = useMatchRoute()
  const params = { spaceId: space.id }
  const view: SpaceView =
    VIEWS.find((name) =>
      matchRoute({
        to: `/spaces/$spaceId/${name}`,
        params,
        fuzzy: name === 'proposals' || name === 'whiteboards',
      }),
    ) ?? 'wiki'

  return (
    <WikiContext.Provider value={wiki}>
      <header className="mb-4 flex print:hidden flex-wrap items-start justify-between gap-4">
        <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1">
          <h1 className="flex min-w-0 items-center gap-2 text-xl font-semibold tracking-tight">
            <SpaceIcon space={space} className="size-5" />
            <Link to="/spaces/$spaceId" params={{ spaceId: space.id }} className="truncate">
              {isOwnPersonal(space, me?.user.id) ? t('spaces.mine') : space.name}
            </Link>
          </h1>
          <div className="flex flex-wrap gap-2">
            <Badge variant="outline">{t(`spaces.kinds.${space.kind}.label`)}</Badge>
            {space.my_role && (
              <Badge variant="secondary">
                {t('spaces.myRole', { role: t(`roles.${space.my_role}`) })}
              </Badge>
            )}
          </div>
        </div>
        <div className="flex max-w-full shrink-0 flex-wrap gap-2">
          <Button variant="outline" asChild>
            <Link to="/spaces/$spaceId/settings" params={{ spaceId: space.id }}>
              <Settings aria-hidden />
              {t('wiki.space.settings')}
            </Link>
          </Button>
          <SpaceMenu />
        </div>
      </header>
      <SpaceTabs space={space} me={me} current={view} />
      {view === 'wiki' && <KeptByAi />}
      {view === 'wiki' ? (
        <div className="grid gap-6 md:grid-cols-[14rem_minmax(0,1fr)] print:block">
          <WikiTreePanel />
          <div className="min-w-0">
            <Outlet />
          </div>
        </div>
      ) : (
        // A one-column grid keeps the board's width (its columns scroll inside) out of
        // the page's: without it the whole page scrolls sideways on a phone.
        <div className="grid grid-cols-[minmax(0,1fr)]">
          <Outlet />
        </div>
      )}
      {abilities.create && (
        <NewPageDialog
          open={creating !== null}
          spaceId={space.id}
          initial={creating ?? {}}
          onOpenChange={(open) => !open && setCreating(null)}
        />
      )}
    </WikiContext.Provider>
  )
}
