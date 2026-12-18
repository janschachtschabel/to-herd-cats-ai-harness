import type { SpaceMember, SpaceRole } from '@/lib/api'
import { SPACE_ROLES } from './display'

/** A change in the member list that asks first (review rows R2, R3): removing anyone,
 *  giving „Verwalter“, and lowering one's own role. Any other role change goes at once. */
export type MemberQuestion =
  | { kind: 'remove'; member: SpaceMember }
  | { kind: 'giveAdmin'; member: SpaceMember; role: SpaceRole }
  | { kind: 'lowerOwn'; member: SpaceMember; role: SpaceRole }

const rank = (role: SpaceRole) => SPACE_ROLES.indexOf(role)

/** The question a new role asks, or null when it goes without one. */
export function roleQuestion(
  member: SpaceMember,
  role: SpaceRole,
  meId: string | undefined,
): MemberQuestion | null {
  if (role === member.role) return null
  if (member.member_type === 'user' && member.member_id === meId && rank(role) < rank(member.role))
    return { kind: 'lowerOwn', member, role }
  if (role === 'admin') return { kind: 'giveAdmin', member, role }
  return null
}
