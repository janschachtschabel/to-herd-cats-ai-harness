import type { Attachment, Schemas } from '@/lib/api'

/** A file's conversion as the list carries it (never its text). */
export type Conversion = Schemas['ConversionOut']

/** How soon the list first asks again while a file still waits for the worker (no
 *  live event tells when a conversion ends, plan M5 rest decision 5); each answer
 *  that still holds a waiting file doubles the wait, up to `LONGEST_POLL_MS` (RA6-5: a
 *  file may wait an hour through the worker's backoff, or for good without a worker). */
export const POLL_MS = 3_000
export const LONGEST_POLL_MS = 60_000

/** The words of a conversion's state; none for a file that is not converted at all
 *  (plan M5 rest decision 2: an image or a PDF carries no state). */
export function stateLabel(conversion: Conversion | null): string | null {
  if (!conversion) return null
  if (conversion.switched_off) return 'wiki.attachments.conversion.switchedOff'
  if (conversion.state === 'queued') return 'wiki.attachments.conversion.queued'
  if (conversion.state === 'failed') return 'wiki.attachments.conversion.failed'
  return conversion.truncated
    ? 'wiki.attachments.conversion.truncated'
    : 'wiki.attachments.conversion.done'
}

const KNOWN = new Set(['too_large', 'too_costly', 'empty', 'unavailable', 'error'])

/** Why a conversion failed, by its code (`conversion.<word>`); an unknown one in
 *  general words. Null unless it failed. */
export function failureKey(conversion: Conversion | null): string | null {
  if (conversion?.state !== 'failed') return null
  const word = conversion.error_code?.startsWith('conversion.')
    ? conversion.error_code.slice('conversion.'.length)
    : null
  return word && KNOWN.has(word) ? `errors.conversion.${word}` : 'errors.conversion.other'
}

function isAwaited({ conversion }: Attachment): boolean {
  return conversion?.state === 'queued' && !conversion.switched_off
}

/** The wait before asking again: none unless a loaded file is queued and somebody
 *  converts it (`switched_off`, review M5 MB5-2); else `POLL_MS` doubled for each answer (`polls`) since a file was first seen waiting. */
export function pollDelay(attachments: readonly Attachment[], polls: number): number | false {
  if (!attachments.some(isAwaited)) return false
  return Math.min(POLL_MS * 2 ** Math.min(polls, 16), LONGEST_POLL_MS)
}

interface Polled {
  state: {
    status: string
    dataUpdateCount: number
    data?: { pages: { items: readonly Attachment[] }[] }
  }
}

/** A list's `refetchInterval`: `pollDelay` counted from the answer in which a file was
 *  first seen waiting (forgotten once none waits); no asking after a failed request
 *  until an answer comes again (a reload, „Erneut versuchen“, an invalidation). */
export function pollingInterval(): (query: Polled) => number | false {
  let since: number | null = null
  return ({ state }) => {
    if (state.status === 'error') return false
    const items = state.data?.pages.flatMap((page) => page.items) ?? []
    const delay = pollDelay(items, state.dataUpdateCount - (since ?? state.dataUpdateCount))
    since = delay === false ? null : (since ?? state.dataUpdateCount)
    return delay
  }
}

const MAX_TITLE = 200

/** The title a page made from the file starts with: its name without the last
 *  extension (as the server's default), trimmed, at most 200 characters; a name that
 *  is only an extension stays whole. */
export function titleFrom(filename: string): string {
  const name = filename.trim()
  const dot = name.lastIndexOf('.')
  const stem = dot > 0 ? name.slice(0, dot).trim() : name
  return [...(stem || name)].slice(0, MAX_TITLE).join('')
}
