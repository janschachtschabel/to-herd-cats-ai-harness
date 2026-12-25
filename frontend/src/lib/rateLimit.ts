import { ApiError } from './api'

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
 *  it waits as long as `Retry-After` says and is sent again. Any other failure is
 *  thrown at once. */
export async function onceAdmitted<T>(
  send: () => Promise<T>,
  { signal, onWait }: Waiting = {},
): Promise<T> {
  for (let waits = 0; ; waits += 1) {
    try {
      return await send()
    } catch (error) {
      if (!isLimited(error) || waits === MAX_WAITS || signal?.aborted) throw error
      onWait?.()
      await pause(Math.min(Math.max(error.retryAfter ?? DEFAULT_WAIT_S, 1), LONGEST_WAIT_S), signal)
      if (signal?.aborted) throw error
    }
  }
}

export function isLimited(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 429 && error.code === 'rate.limited'
}

function pause(seconds: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const timer = setTimeout(done, seconds * 1000)
    function done() {
      clearTimeout(timer)
      signal?.removeEventListener('abort', done)
      resolve()
    }
    signal?.addEventListener('abort', done)
  })
}
