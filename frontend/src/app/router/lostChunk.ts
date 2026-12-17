// The messages browsers give when a lazily loaded module cannot be fetched (its file is
// gone after a new version was deployed, or the network dropped): Chromium, Firefox, Safari.
const LOST = [
  'Failed to fetch dynamically imported module',
  'error loading dynamically imported module',
  'Importing a module script failed',
]

/** Whether `error` says a page's code could not be loaded. */
export function isLostChunk(error: unknown): boolean {
  if (!(error instanceof Error)) return false
  return LOST.some((words) => error.message.includes(words))
}
