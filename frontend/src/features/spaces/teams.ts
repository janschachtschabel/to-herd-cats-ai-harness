import type { Schemas, Space } from '@/lib/api'

export interface TeamSpaces {
  /** Null: the spaces of no team. */
  team: Schemas['TeamRef'] | null
  spaces: Space[]
}

/** Spaces under the team they belong to: the teams by name, last those of no team, each
 *  group's spaces in the order given. Without any team it is one group with `team: null`. */
export function spacesByTeam(spaces: readonly Space[]): TeamSpaces[] {
  const groups = new Map<string, { team: Schemas['TeamRef']; spaces: Space[] }>()
  const others: Space[] = []
  for (const space of spaces) {
    if (space.team === null) {
      others.push(space)
      continue
    }
    const group = groups.get(space.team.id) ?? { team: space.team, spaces: [] }
    group.spaces.push(space)
    groups.set(space.team.id, group)
  }
  const teams: TeamSpaces[] = [...groups.values()].sort((a, b) =>
    a.team.name.localeCompare(b.team.name),
  )
  return others.length > 0 ? [...teams, { team: null, spaces: others }] : teams
}
