import { useBlocker } from '@tanstack/react-router'

interface Place {
  pathname: string
  search: unknown
}

/** A step within the app: from where to where. */
export interface Step {
  current: Place
  next: Place
}

/** Asks before leaving (route change, reload, closing the tab) while `dirty` (a value,
 *  or a function read at the moment of leaving). `question` may be a function, read
 *  when asking. `settle`, if given, runs first when leaving within the app (saving what
 *  can be saved); `dirty` is read again after it, so a settled state leaves without a
 *  question. `stays` says of a step that it leaves what is being written open: then
 *  nothing is asked. Reloading or closing the tab cannot wait: it asks while `dirty`. */
export function useLeaveGuard(
  dirty: boolean | (() => boolean),
  question: string | (() => string),
  { settle, stays }: { settle?: () => Promise<void>; stays?: (step: Step) => boolean } = {},
): void {
  const isDirty = typeof dirty === 'function' ? dirty : () => dirty
  const ask = () => window.confirm(typeof question === 'function' ? question() : question)
  useBlocker({
    shouldBlockFn: async (step) => {
      if (!isDirty() || stays?.(step)) return false
      if (settle) {
        await settle()
        if (!isDirty()) return false
      }
      return !ask()
    },
    enableBeforeUnload: isDirty,
  })
}
