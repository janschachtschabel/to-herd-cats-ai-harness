import type { Schemas, SpaceRole } from '@/lib/api'

export type CalendarKind = Schemas['CalendarKind']

/** What the person may do with a space's calendars, decided only from the space's
 *  `my_role` (CLAUDE.md rule 12) and the calendar's `kind`; the server checks every
 *  action again. Mirrors `SPACE_ACTION_MIN_ROLE` in core/permissions.py (plan M10). */
export interface CalendarAbilities {
  read: boolean // calendar.read: see the calendars and their events
  write: boolean // calendar.write: create, change and delete events
  moderate: boolean // calendar.moderate: create, rename and archive calendars, import
}

const RANK: Record<SpaceRole, number> = { viewer: 0, editor: 1, moderator: 2, admin: 3 }

/** `kind`: a `local` calendar takes events, and so does a linked (`external`) one whose
 *  link (`mode` and `state`, known only to the link's person, task 17) is `two_way` and
 *  `ok`; a subscription, another person's linked calendar (M10b-A-4: an admin's too)
 *  and a link too large or gone at its provider (M10b-A-5) are read-only (409
 *  `calendar.read_only`), though moderators still rename and recolour them. */
export function calendarAbilities(
  role: SpaceRole | null | undefined,
  kind: CalendarKind = 'local',
  mode?: Schemas['LinkMode'],
  state: Schemas['LinkStatus'] = 'ok',
): CalendarAbilities {
  const rank = role ? RANK[role] : -1
  const takesEvents =
    kind === 'local' || (kind === 'external' && mode === 'two_way' && state === 'ok')
  return {
    read: rank >= RANK.viewer,
    write: rank >= RANK.editor && takesEvents,
    moderate: rank >= RANK.moderator,
  }
}
