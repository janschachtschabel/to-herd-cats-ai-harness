import { hasPermission } from '@/features/auth/queries'
import { oidcProvidersQuery } from '@/features/admin/oidc/queries'
import { useUsers } from '@/features/admin/users/queries'
import { useConnections } from '@/features/ai/queries'
import { useDemo } from '@/features/backup/demo/queries'
import { useArchives } from '@/features/backup/queries'
import { useTotpStatus } from '@/features/profile/totp/queries'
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
