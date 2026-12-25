import { Link } from '@tanstack/react-router'
import { Bell, Bot, Hash, Plus, UsersRound } from 'lucide-react'
import { lazy, Suspense, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useActivityCount } from '@/features/activity/queries'
import { agentOf } from '@/features/agents/display'
import { useMe } from '@/features/auth/queries'
import { canCreateChannelIn, canOpenDm } from '@/features/messaging/abilities'
import { dmLabel } from '@/features/messaging/display'
import { useChannels, useDms, useUnread } from '@/features/messaging/queries'
import { UnreadBadge } from '@/features/messaging/sidebar/UnreadBadge'
import { useSidebarSpaces } from '@/features/spaces/queries'
import { CountBadge } from '@/features/shared/CountBadge'
import type { Unread } from '@/lib/api'
import { badgeCount } from '@/lib/format'
import { navLinkActive, navLinkClass } from './navStyles'
import { MoreFailed } from '@/features/shared/states'
import { ListEmpty, ListFailed, ListLoading } from './groups/ListNotes'
import { NavGroup } from './groups/NavGroup'

const CreateChannelDialog = lazy(() =>
  import('@/features/messaging/CreateChannelDialog').then((m) => ({
    default: m.CreateChannelDialog,
  })),
)
const DmDialog = lazy(() =>
  import('@/features/messaging/DmDialog').then((m) => ({ default: m.DmDialog })),
)

export function ActivitySection() {
  const { t } = useTranslation()
  const count = useActivityCount()
  return (
    <div className="pt-3">
      <Link to="/activity" className={navLinkClass} activeProps={navLinkActive}>
        <Bell className="size-4 shrink-0" aria-hidden />
        <span className="flex-1">{t('nav.activity')}</span>
        {count > 0 && (
          <CountBadge label={t('activity.unreadCount', { count })}>{badgeCount(count)}</CountBadge>
        )}
      </Link>
    </div>
  )
}

function AddButton({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <Button
      variant="ghost"
      size="icon-xs"
      className="text-sidebar-muted-foreground"
      aria-label={label}
      onClick={onClick}
    >
      <Plus aria-hidden />
    </Button>
  )
}

function LoadMoreRow({ list, label }: { list: PagedList; label: string }) {
  const { t } = useTranslation()
  return (
    <>
      <MoreFailed error={list.loadingMore ? null : list.moreError} />
      {list.hasMore && (
        <button
          type="button"
          className={navLinkClass}
          onClick={list.loadMore}
          disabled={list.loadingMore}
        >
          {list.loadingMore ? t('states.loadingMore') : label}
        </button>
      )}
    </>
  )
}

type PagedList = Pick<
  ReturnType<typeof useChannels>,
  'hasMore' | 'loadMore' | 'loadingMore' | 'moreError'
>

/** What stands in place of the entries of a list of conversations. */
function noteOf(
  list: { isPending: boolean; isError: boolean; items: unknown[] },
  failed: string,
  empty: string,
) {
  if (list.isPending) return { note: <ListLoading /> }
  if (list.isError) return { failure: <ListFailed text={failed} /> }
  return { note: list.items.length === 0 && <ListEmpty text={empty} /> }
}

const isUnread = (unread: Unread | undefined) =>
  unread !== undefined && (unread.unread > 0 || unread.mentions > 0)

/** Something unread stands in neither list as loaded: it may wait on a further page
 *  (what is unread names no kind, so both lists then offer theirs). */
function useWaitsBeyond(): boolean {
  const channels = useChannels()
  const dms = useDms()
  const unread = useUnread()
  return useMemo(() => {
    const loaded = new Set([...channels.items, ...dms.items].map((item) => item.id))
    return [...unread].some(([id, state]) => isUnread(state) && !loaded.has(id))
  }, [channels.items, dms.items, unread])
}

export function ChannelsSection() {
  const { t } = useTranslation()
  const channels = useChannels()
  const unread = useUnread()
  const waitsBeyond = useWaitsBeyond()
  const spaces = useSidebarSpaces()
  const [creating, setCreating] = useState(false)
  const names = useMemo(() => new Map(spaces.items.map((s) => [s.id, s.name])), [spaces.items])
  const creatable = spaces.items.filter(canCreateChannelIn)
  const spaceCount = new Set(channels.items.map((c) => c.space_id)).size
  const items = channels.items.map((channel) => ({
    key: channel.id,
    path: `/c/${channel.id}`,
    waiting: isUnread(unread.get(channel.id)),
    link: (
      <Link
        to="/c/$conversationId"
        params={{ conversationId: channel.id }}
        className={navLinkClass}
        activeProps={navLinkActive}
      >
        <Hash className="size-4 shrink-0" aria-hidden />
        <span className="truncate">{channel.name}</span>
        {spaceCount > 1 && channel.space_id && names.has(channel.space_id) && (
          <span className="truncate text-xs text-sidebar-muted-foreground">
            {names.get(channel.space_id)}
          </span>
        )}
        <UnreadBadge unread={unread.get(channel.id)} />
      </Link>
    ),
  }))
  return (
    <>
      <NavGroup
        id="channels"
        label={t('nav.channels')}
        action={
          creatable.length > 0 && (
            <AddButton label={t('messaging.channel.create')} onClick={() => setCreating(true)} />
          )
        }
        parts={[{ key: 'all', items }]}
        {...noteOf(channels, t('messaging.sidebar.failed'), t('messaging.sidebar.noChannels'))}
        waitsBeyond={waitsBeyond && channels.hasMore}
        after={<LoadMoreRow list={channels} label={t('messaging.sidebar.moreChannels')} />}
      />
      {creating && (
        <Suspense fallback={null}>
          <CreateChannelDialog spaces={creatable} open={creating} onOpenChange={setCreating} />
        </Suspense>
      )}
    </>
  )
}

export function DirectSection() {
  const { t } = useTranslation()
  const me = useMe()
  const dms = useDms()
  const unread = useUnread()
  const waitsBeyond = useWaitsBeyond()
  const [opening, setOpening] = useState(false)
  const items = dms.items.map((dm) => {
    const Icon = agentOf(dm) ? Bot : UsersRound
    return {
      key: dm.id,
      path: `/c/${dm.id}`,
      waiting: isUnread(unread.get(dm.id)),
      link: (
        <Link
          to="/c/$conversationId"
          params={{ conversationId: dm.id }}
          className={navLinkClass}
          activeProps={navLinkActive}
        >
          <Icon className="size-4 shrink-0" aria-hidden />
          <span className="truncate">{dmLabel(t, dm, me?.user.id)}</span>
          <UnreadBadge unread={unread.get(dm.id)} />
        </Link>
      ),
    }
  })
  return (
    <>
      <NavGroup
        id="direct"
        label={t('nav.direct')}
        action={
          canOpenDm(me) && (
            <AddButton label={t('messaging.dm.open')} onClick={() => setOpening(true)} />
          )
        }
        parts={[{ key: 'all', items }]}
        {...noteOf(dms, t('messaging.sidebar.failed'), t('messaging.sidebar.noDms'))}
        waitsBeyond={waitsBeyond && dms.hasMore}
        after={<LoadMoreRow list={dms} label={t('messaging.sidebar.moreDms')} />}
      />
      {opening && (
        <Suspense fallback={null}>
          <DmDialog open={opening} onOpenChange={setOpening} />
        </Suspense>
      )}
    </>
  )
}
