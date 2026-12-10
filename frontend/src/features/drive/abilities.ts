import type { Me, SpaceRole } from '@/lib/api'

/** What a person may do with Drive, decided only from `/auth/me`'s permissions and a
 *  space's `my_role` (CLAUDE.md rule 12); the server judges every action again.
 *  Mirrors `SPACE_ACTION_MIN_ROLE` in core/permissions.py (plan M11 decision 4). */
export interface DriveAbilities {
  /** `drive.connect`: her own connections (an active non-guest while Drive is on). */
  connect: boolean
  /** `drive.manage`: the switch, the Drive apps and the overview (admins). */
  manage: boolean
  /** `drive.read` (viewer): details and content through the space's connection. */
  read: boolean
  /** `drive.moderate` (moderator): the space's connection, attaching any file through
   *  it, links on the space itself, the AI lock of a link. */
  moderate: boolean
}

const RANK: Record<SpaceRole, number> = { viewer: 0, editor: 1, moderator: 2, admin: 3 }

export function driveAbilities(
  me: Me | null | undefined,
  role: SpaceRole | null | undefined,
): DriveAbilities {
  const rank = role ? RANK[role] : -1
  const holds = (permission: 'drive.connect' | 'drive.manage') =>
    me?.permissions.includes(permission) ?? false
  return {
    connect: holds('drive.connect'),
    manage: holds('drive.manage'),
    read: rank >= RANK.viewer,
    moderate: rank >= RANK.moderator,
  }
}

/** Whether a role may make pages in a space (`page.create`, editor), for the take-over. */
export function makesPages(role: SpaceRole | null | undefined): boolean {
  return role ? RANK[role] >= RANK.editor : false
}
