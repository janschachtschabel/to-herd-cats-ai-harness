import type { Schemas } from '@/lib/api'

/** A person's teams in one line. */
export const namesOf = (teams: readonly Schemas['TeamRef'][]) =>
  teams.map((team) => team.name).join(', ')
