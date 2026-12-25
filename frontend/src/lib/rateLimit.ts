import { ApiError } from './api'
import { confirmSignedIn, personChanged, whileSignedIn } from './signedIn'

const DEFAULT_WAIT_S = 5
const LONGEST_WAIT_S = 60
/** How often in a row one request waits before its refusal is the caller's answer. */
const MAX_WAITS = 10

export interface Waiting {
  /** Ends the wait: the request is not sent again and its refusal is thrown. */
  signal?: AbortSignal
  /** Told each time the request has to wait. */
  onWait?: () => void
}

/** Sends a request that may meet the person's limit per minute (429 `rate.limited`):
 *  it waits as long as `Retry-After` says and is sent again, but only in the name of the
 *  person it began with: signed out or somebody else signed in meanwhile, here or in
 *  another tab, it is `auth.person_changed`. Any other failure is thrown at once. */
export async function onceAdmitted<T>(
  send: () => Promise<T>,
  { signal, onWait }: Waiting = {},
): Promise<T> {
  const session = whileSignedIn()
  for (let waits = 0; ; waits += 1) {
    try {
      return await send()
    } catch (error) {
      if (!isLimited(error) || waits === MAX_WAITS || signal?.aborted) throw error
      if (session.aborted) throw personChanged()
      onWait?.()
      const seconds = Math.min(Math.max(error.retryAfter ?? DEFAULT_WAIT_S, 1), LONGEST_WAIT_S)
      await pause(seconds, [signal, session])
      if (!signal?.aborted && !session.aborted) await confirmSignedIn()
      if (session.aborted) throw personChanged()
      if (signal?.aborted) throw error
    }
  }
}

export function isLimited(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 429 && error.code === 'rate.limited'
}

/** Ends early once one of `signals` is aborted. */
function pause(seconds: number, signals: (AbortSignal | undefined)[]): Promise<void> {
  return new Promise((resolve) => {
    const timer = setTimeout(done, seconds * 1000)
    function done() {
      clearTimeout(timer)
      for (const signal of signals) signal?.removeEventListener('abort', done)
      resolve()
    }
    for (const signal of signals) signal?.addEventListener('abort', done)
  })
}
