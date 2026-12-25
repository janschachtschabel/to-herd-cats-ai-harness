import type { Schemas, Space, SpaceRole } from '@/lib/api'

/** The most people a team is made with at once; more join on the team's page. */
export const MAX_PEOPLE = 100

/** Where the team works from the start: a new space of its name, one there is, none yet. */
export type SpaceChoice = 'new' | 'existing' | 'none'
export const SPACE_CHOICES: readonly SpaceChoice[] = ['new', 'existing', 'none']

export interface TeamValues {
  name: string
  description: string
  space: SpaceChoice
  spaceId: string
  role: SpaceRole
}

export function bodyOf(values: TeamValues, memberIds: string[]): Schemas['TeamCreate'] {
  const body = {
    name: values.name.trim(),
    description: values.description.trim() || null,
    member_ids: memberIds,
    role: values.role,
  }
  if (values.space === 'existing') return { ...body, space_id: values.spaceId }
  return { ...body, create_space: values.space === 'new' }
}

/** The spaces a new team can take: managed by the person, nobody's own, no other team's. */
export function freeSpaces(spaces: readonly Space[]): Space[] {
  return spaces.filter((s) => s.my_role === 'admin' && s.kind !== 'personal' && s.team === null)
}
