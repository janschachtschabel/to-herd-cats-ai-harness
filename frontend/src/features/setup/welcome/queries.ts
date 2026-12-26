import { useQuery } from '@tanstack/react-query'
import { hasPermission, usePermission } from '@/features/auth/queries'
import { oidcProvidersQuery } from '@/features/admin/oidc/queries'
import { useUsers } from '@/features/admin/users/queries'
import { useConnections } from '@/features/ai/queries'
import { useDemo } from '@/features/backup/demo/queries'
import { useArchives } from '@/features/backup/queries'
import { useTotpStatus } from '@/features/profile/totp/queries'
import { useTickets } from '@/features/tickets/queries'
import { treeQuery } from '@/features/wiki/queries'
import type { Me } from '@/lib/api'
import { usePaged } from '@/lib/paging'
import type { WelcomeData } from './cards'

/** What the first steps read: only the existing lists, each asked only with the right
 *  its page needs (plan Einrichtungsassistent, decision 12). A count is known once its
 *  first page arrived. */
export function useWelcomeData(me: Me): WelcomeData {
  const people = useUsers(hasPermission(me, 'user.manage'))
  const providers = usePaged({
    ...oidcProvidersQuery,
    enabled: hasPermission(me, 'user.manage'),
  })
  const totp = useTotpStatus()
  const connections = useConnections(hasPermission(me, 'ai.manage'))
  const archives = useArchives()
  const demo = useDemo()
  const count = (list: { isPending: boolean; isError: boolean; items: unknown[] }) =>
    list.isPending || list.isError ? undefined : list.items.length
  return {
    people: count(people),
    providers: count(providers),
    totp: totp.data,
    connections: count(connections),
    archives: count(archives),
    demo: demo.data,
  }
}

/** Whether the installation is still empty, for its owner; `spaceId` is the one shared
 *  space there is. The demo data's `fresh` says it. Where the demo is switched off (null),
 *  the lists do: one person, no ticket and no page. Unknown or unreadable: not empty. */
export function useStillEmpty(spaceId: string | undefined): boolean {
  const owner = usePermission('backup.manage')
  const seesPeople = usePermission('user.manage')
  const demo = useDemo(owner)
  const byLists = owner && seesPeople && demo.data === null
  const people = useUsers(byLists)
  const tickets = useTickets({ who: 'all', state: 'all' }, byLists)
  const pages = useQuery({ ...treeQuery(spaceId ?? ''), enabled: byLists && !!spaceId })
  if (!byLists) return owner && demo.data?.fresh === true
  const loaded = !people.isPending && !people.isError && !tickets.isPending && !tickets.isError
  const noPage = !spaceId || pages.data?.length === 0
  return loaded && people.items.length === 1 && tickets.items.length === 0 && noPage
}
