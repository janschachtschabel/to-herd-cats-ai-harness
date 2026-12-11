import { useQueryClient, type InfiniteData, type QueryClient } from '@tanstack/react-query'
import { useMe } from '@/features/auth/queries'
import type { Page } from '@/lib/api'
import { driveAbilities } from '../abilities'
import { driveKeys } from '../keys'
import type { DriveLink } from '../queries'

/** Whether a folder link she reads is among the links this session has loaded. */
export function knowsFolderLink(queryClient: QueryClient): boolean {
  return queryClient
    .getQueriesData<InfiniteData<Page<DriveLink>>>({ queryKey: driveKeys.links })
    .some(([, data]) =>
      (data?.pages ?? []).some((page) => page.items.some((link) => link.kind === 'folder')),
    )
}

/** Whether „In Drive suchen“ is offered (review M11 R7-5): with `drive.connect` (Drive is
 *  on and she may connect), or once she has seen a folder link (a guest or a viewer may
 *  search through a space's connection). Nothing is asked to decide it. */
export function useOffersDriveSearch(): boolean {
  const me = useMe()
  const queryClient = useQueryClient()
  return driveAbilities(me, null).connect || knowsFolderLink(queryClient)
}
