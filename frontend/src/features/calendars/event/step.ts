import { hashKey, useQueryClient, type QueryKey } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { calendarKeys } from '../keys'
import { kindOf } from './change'
import type { StoredEvent } from './form'

/** What the window's last answer was read against (review RC-M10a-5). Its occurrences
 *  carry no version, and a series occurrence takes its times from the window and its
 *  version from its own row, which answer apart. `read.version` is the row's version
 *  cached when the answer's fetch began (later pages keep the first page's), so the
 *  answer is at least that version; `at` is when it came, `failedAt` when the window
 *  last failed; `refresh` asks the window again from now. */
export interface WindowRead {
  read: { version: number | undefined; at: number } | undefined
  failedAt: number
  refresh: () => void
}

interface Read {
  hash: string
  eventId: string
  version: number | undefined
  at: number
}

/** `WindowRead.read` for the window `windowKey` and the opened event `eventId`, from
 *  the query cache's own events (never from renders, which may fold a fetch's start
 *  and the row's answer into one): nothing until the window answers after the event
 *  opened. */
export function useWindowRead(
  windowKey: QueryKey,
  eventId: string | null,
): WindowRead['read'] | undefined {
  const client = useQueryClient()
  const hash = hashKey(windowKey)
  const [read, setRead] = useState<Read>()
  useEffect(() => {
    if (!eventId) return
    let started: number | undefined
    return client.getQueryCache().subscribe((change) => {
      if (change.type !== 'updated' || change.query.queryHash !== hash) return
      const { action } = change
      if (action.type === 'fetch' && !action.meta?.fetchMore)
        started = client.getQueryData<StoredEvent>(calendarKeys.event(eventId))?.version
      else if (action.type === 'success' && !action.manual)
        setRead({ hash, eventId, version: started, at: Date.now() })
    })
  }, [client, hash, eventId])
  return read && read.hash === hash && read.eventId === eventId
    ? { version: read.version, at: read.at }
    : undefined
}

/** Whether what the dialog shows of a stored row is one version of it: a series
 *  occurrence's times come from the window, so the window must have been read at the
 *  row's version; a single event or an override shows its own row's times. */
export function inStep(stored: StoredEvent | undefined, window: WindowRead | undefined) {
  if (!stored || kindOf(stored) !== 'series') return true
  return window?.read?.version === stored.version
}

export type Why = 'edit' | 'reload' | 'conflict'
/** `since` the last ask; `asked` once the window was asked again. */
type Waiting = { why: Why; since: number; asked: boolean }

/** Opening or reloading the edit form only once what it starts from is one version of
 *  the row (`stepped`, RC-M10a-5): `ask` waits, asks the window again while it was
 *  read at an older row, and calls `onReady` (from the render that saw it in step,
 *  so with its values); a window that failed since says so (`failed`) and opens
 *  nothing. */
export function useStepGate({
  stepped,
  window,
  ready,
  onReady,
}: {
  stepped: boolean
  window: WindowRead
  ready: boolean
  onReady: (why: Why) => void
}) {
  const [waiting, setWaiting] = useState<Waiting | null>(null)
  const failed = waiting !== null && window.failedAt > waiting.since
  const answeredAt = window.read?.at ?? 0
  useEffect(() => {
    if (!waiting || failed || !ready) return
    if (stepped) {
      setWaiting(null)
      onReady(waiting.why)
    } else if (!waiting.asked || answeredAt > waiting.since) {
      setWaiting({ ...waiting, since: Date.now(), asked: true })
      window.refresh()
    }
  })
  return {
    ask: (why: Why) => setWaiting({ why, since: Date.now(), asked: false }),
    waiting: waiting !== null && !failed,
    failed,
  }
}
