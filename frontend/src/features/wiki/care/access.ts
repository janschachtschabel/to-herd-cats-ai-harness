import { isOwnPersonal } from '@/features/spaces/display'
import type { Wiki } from '../WikiContext'

/** Whether I may look at and set up the AI that keeps this space's wiki: in my own space
 *  with an agent of my own, elsewhere as who manages the space and the agents. Never in
 *  another person's space, which an admin may see too. */
export function caresFor({ space, abilities, me }: Pick<Wiki, 'space' | 'abilities' | 'me'>) {
  if (!abilities.manage || !me) return false
  return space.kind === 'personal'
    ? isOwnPersonal(space, me.user.id) && me.permissions.includes('agent.create_personal')
    : me.permissions.includes('agent.manage')
}
