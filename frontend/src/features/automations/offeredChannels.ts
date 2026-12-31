import { useChannels } from '@/features/messaging/queries'
import { useSidebarSpaces } from '@/features/spaces/queries'
import type { AutomationValues } from './form'

/** The channels an automation may report to: those I may post in (of the space when made
 *  in one). An event rule stands only in a space one manages (as the API has it). */
export function useOfferedChannels({ kind }: AutomationValues, spaceId: string | null) {
  const channels = useChannels()
  const spaces = useSidebarSpaces()
  const managed = new Set(spaces.items.filter((s) => s.my_role === 'admin').map((s) => s.id))
  return channels.items.filter(
    (c) =>
      c.kind === 'channel' &&
      !c.archived_at &&
      c.can_post &&
      (spaceId ? c.space_id === spaceId : kind !== 'event' || managed.has(c.space_id ?? '')),
  )
}
