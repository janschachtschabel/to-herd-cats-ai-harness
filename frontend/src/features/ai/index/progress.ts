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

type Install = Schemas['ModelInstallOut']

/** How much of the model came, in whole percent; 100 only once it is done. */
export function installed(install: Install): number {
  if (install.bytes_total <= 0) return 0
  return Math.min(99, Math.floor((install.bytes_done * 100) / install.bytes_total))
}

/** The sizes the texts name, worded; what the server cannot tell stays a dash. */
export function sizes(install: Install, worded: (bytes: number) => string) {
  const or = (bytes: number | null) => (bytes === null ? '–' : worded(bytes))
  return {
    done: worded(install.bytes_done),
    total: worded(install.bytes_total),
    diskNeeded: worded(install.disk_needed),
    diskFree: or(install.disk_free),
    memoryNeeded: worded(install.memory_needed),
    memoryFree: or(install.memory_free),
  }
}
