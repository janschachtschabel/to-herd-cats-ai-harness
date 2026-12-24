import type { SpaceRole } from '@/lib/api'

const RANK: Record<SpaceRole, number> = { viewer: 0, editor: 1, moderator: 2, admin: 3 }

/** Whether a role may make pages in a space (`page.create`, editor): offered by the
 *  take-overs of a Drive file and of a converted attachment; the server judges again. */
export function makesPages(role: SpaceRole | null | undefined): boolean {
  return role ? RANK[role] >= RANK.editor : false
}
