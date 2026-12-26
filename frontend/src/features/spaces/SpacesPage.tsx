import type { TFunction } from 'i18next'
import { Link } from '@tanstack/react-router'
import { BotOff, Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useMe, usePermission } from '@/features/auth/queries'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { StartCard } from '@/features/setup/welcome/StartCard'
import type { Space } from '@/lib/api'
import { CreateSpaceDialog } from './CreateSpaceDialog'
import { groupByKind, isOwnPersonal } from './display'
import { useSpaces } from './queries'
import { SpaceIcon } from './SpaceIcon'
import { spacesByTeam } from './teams'

interface Section {
  key: string
  title: string
  hint: string
  spaces: Space[]
  /** Holds open and closed spaces, so an open one says so itself. */
  mixed: boolean
}

/** By kind; once a space belongs to a team, by team, the personal ones last. */
function sectionsOf(t: TFunction, spaces: readonly Space[], meId: string | undefined): Section[] {
  const kinds = groupByKind(spaces, meId)
  const byKind = (group: (typeof kinds)[number]): Section => ({
    key: group.kind,
    title: t(`spaces.kinds.${group.kind}.plural`),
    hint: t(`spaces.kinds.${group.kind}.hint`),
    spaces: group.spaces,
    mixed: false,
  })
  if (!spaces.some((space) => space.team)) return kinds.map(byKind)
  const shared = kinds.filter((group) => group.kind !== 'personal')
  return [
    ...spacesByTeam(shared.flatMap((group) => group.spaces)).map((group) => ({
      key: group.team?.id ?? 'no-team',
      title: group.team?.name ?? t('spaces.noTeam.title'),
      hint: group.team ? t('spaces.ofTeam') : t('spaces.noTeam.hint'),
      spaces: group.spaces,
      mixed: true,
    })),
    ...kinds.filter((group) => group.kind === 'personal').map(byKind),
  ]
}

function SpaceRow({ space, own, showOpen }: { space: Space; own: boolean; showOpen: boolean }) {
  const { t } = useTranslation()
  return (
    <li>
      <Link
        to="/spaces/$spaceId"
        params={{ spaceId: space.id }}
        className="flex items-center gap-3 rounded-lg border bg-card px-4 py-3 transition-colors hover:bg-accent"
      >
        <span className="flex size-9 items-center justify-center rounded-md bg-muted text-muted-foreground">
          <SpaceIcon space={space} className="size-4" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{own ? t('spaces.mine') : space.name}</span>
          {space.description && (
            <span className="block truncate text-sm text-muted-foreground">
              {space.description}
            </span>
          )}
        </span>
        {space.ai_policy === 'none' && (
          <Badge variant="outline">
            <BotOff aria-hidden />
            {t('ai.lock.locked')}
          </Badge>
        )}
        {showOpen && space.kind === 'open' && (
          <Badge variant="outline">{t('spaces.kinds.open.label')}</Badge>
        )}
        {space.my_role && <Badge variant="secondary">{t(`roles.${space.my_role}`)}</Badge>}
      </Link>
    </li>
  )
}

export function SpacesPage() {
  const { t } = useTranslation()
  const me = useMe()
  const canCreate = usePermission('space.create')
  const spaces = useSpaces()
  const [creating, setCreating] = useState(false)
  const shared = spaces.items.filter((space) => space.kind !== 'personal')

  return (
    <div>
      <PageHeader
        title={t('spaces.title')}
        description={t('spaces.description')}
        actions={
          canCreate && (
            <Button onClick={() => setCreating(true)}>
              <Plus aria-hidden />
              {t('spaces.create.open')}
            </Button>
          )
        }
      />
      {/* A fresh installation holds the one shipped space besides the personal ones. */}
      {!spaces.isPending && !spaces.isError && shared.length <= 1 && (
        <StartCard spaceId={shared[0]?.id} />
      )}
      {spaces.isPending ? (
        <LoadingState />
      ) : spaces.isError ? (
        <ErrorState error={spaces.error} onRetry={() => void spaces.refetch()} />
      ) : spaces.items.length === 0 ? (
        <EmptyState text={t('spaces.empty')} />
      ) : (
        <div className="flex flex-col gap-8">
          {sectionsOf(t, spaces.items, me?.user.id).map((section) => (
            <section key={section.key} aria-labelledby={`spaces-${section.key}`}>
              <h2 id={`spaces-${section.key}`} className="mb-1 text-sm font-semibold wrap-anywhere">
                {section.title}
              </h2>
              <p className="mb-3 text-sm text-muted-foreground">{section.hint}</p>
              <ul className="card-grid gap-2">
                {section.spaces.map((space) => (
                  <SpaceRow
                    key={space.id}
                    space={space}
                    own={isOwnPersonal(space, me?.user.id)}
                    showOpen={section.mixed}
                  />
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
      <LoadMore
        hasMore={spaces.hasMore}
        loading={spaces.loadingMore}
        error={spaces.moreError}
        onLoad={spaces.loadMore}
      />
      <CreateSpaceDialog open={creating} onOpenChange={setCreating} />
    </div>
  )
}
