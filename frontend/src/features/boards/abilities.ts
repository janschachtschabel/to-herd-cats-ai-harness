import type { Me, SpaceRole } from '@/lib/api'

/** What a person may do with a space's whiteboards, decided only from `/auth/me` and the
 *  space's `my_role` (CLAUDE.md rule 12); the server judges again. Mirrors
 *  `SPACE_ACTION_MIN_ROLE` in core/permissions.py; `board.use` is there while whiteboards
 *  are switched on. */
export interface BoardAbilities {
  read: boolean
  /** `board.edit`: make boards and change what lies on them; delete one's own. */
  edit: boolean
  /** `board.moderate`: lock a board for AI, delete another person's. */
  moderate: boolean
}

const RANK: Record<SpaceRole, number> = { viewer: 0, editor: 1, moderator: 2, admin: 3 }

export function boardAbilities(
  me: Me | null | undefined,
  role: SpaceRole | null | undefined,
): BoardAbilities {
  const on = me?.permissions.includes('board.use') ?? false
  const rank = on && role ? RANK[role] : -1
  return {
    read: rank >= RANK.viewer,
    edit: rank >= RANK.editor,
    moderate: rank >= RANK.moderator,
  }
}
