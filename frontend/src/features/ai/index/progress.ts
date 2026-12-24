import type { Schemas } from '@/lib/api'

type Generation = Schemas['GenerationOut']

/** A generation's progress in whole percent (0 to 100); an empty one is done. */
export function percent(generation: Generation): number {
  if (generation.jobs_total <= 0) return generation.state === 'ready' ? 100 : 0
  return Math.min(100, Math.floor((generation.jobs_done * 100) / generation.jobs_total))
}

/** The ready generation first, then the one that builds. */
export function ordered(generations: readonly Generation[]): Generation[] {
  return [...generations].sort((a, b) =>
    a.state === b.state ? a.generation - b.generation : a.state === 'ready' ? -1 : 1,
  )
}
