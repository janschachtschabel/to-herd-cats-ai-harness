import { useCallback, useEffect, useRef, useState } from 'react'
import * as Y from 'yjs'
import type { WikiPage } from '@/lib/api'
import { beforeLogout } from '@/lib/beforeLogout'
import { trackConfirmation } from './confirmation'
import { connectLive, type Connect, type LiveConnection } from './connect'
import { liveMarkdown } from './liveMarkdown'
import type { Unsaveable } from './unsaveable'
import { closeOutcome, liveStatus, peersOf, type Peer, type StopReason } from './liveSession'

export interface LiveSession {
  doc: Y.Doc
  connection: LiveConnection | null
  generation: number
  status: ReturnType<typeof liveStatus>
  peers: Peer[]
  /** Not live any more (the editor turns read-only) and why. */
  stopped: StopReason | null
  /** The previous generation ended (a 4409, or the page read anew named a later one);
   *  this is a fresh document. */
  regenerated: boolean
  /** The Markdown of every local document that ended with a change of this browser not
   *  confirmed as stored, so it can be copied; kept through reloads and generations. */
  lost: string | null
  unsynced: number
  /** The latest state cannot be saved as Markdown (why and where): the edits stay
   *  unsaved. */
  unrepresentable: Unsaveable | null
  /** A change made here is not yet acknowledged as stored (review M2 T5). */
  unconfirmed: boolean
  retry: () => void
  /** Stop for good on the browser's side (the shared document cannot be shown). */
  refuse: (reason: StopReason) => void
  /** The editor changed the document it had just loaded (review M2 ruling B): report
   *  it and stop for good, as for content the editor cannot show. */
  loadMutation: () => void
  /** "Fertig": true once the server has stored everything typed here (or nothing more
   *  can be stored because the session ended); false while that is not confirmed. */
  finish: () => Promise<boolean>
}

/** Two unconfirmed texts, the later below the earlier unless it holds it. */
function together(before: string | null, text: string): string {
  if (!before || text.includes(before)) return text
  return before.includes(text) ? before : `${before}\n\n---\n\n${text}`
}

/**
 * The page's live document: one Y.Doc and connection per generation. A new generation
 * is learned from the socket (4409) or from any refetch of the page, whichever comes
 * first; both keep what was not confirmed as stored (review 1.3.0, B-1). Close codes
 * (see liveSession.ts): 4409 → the connection ends, the page is fetched again and a
 * new connection with a fresh document joins the new generation; 4401/4403/4404/4413
 * (and 4400/4503/4507, and 1011 three times before getting in) → stop reconnecting, keep the
 * text read-only; anything else → the provider reconnects by itself.
 */
export function useLiveSession(
  page: WikiPage,
  refetch: () => Promise<WikiPage>,
  connect: Connect = connectLive,
): LiveSession {
  const generation = page.collab_generation
  const [doc, setDoc] = useState(() => new Y.Doc())
  const [connection, setConnection] = useState<LiveConnection | null>(null)
  const [connected, setConnected] = useState(false)
  const [synced, setSynced] = useState(false)
  const [unsynced, setUnsynced] = useState(0)
  const [unrepresentable, setUnrepresentable] = useState<Unsaveable | null>(null)
  const [unconfirmed, setUnconfirmed] = useState(false)
  const [peers, setPeers] = useState<Peer[]>([])
  const [stopped, setStopped] = useState<StopReason | null>(null)
  const [regenerated, setRegenerated] = useState(false)
  const [lost, setLost] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  const ended = useRef<number | null>(null) // the generation a 4409 ended
  const joined = useRef(generation)
  const current = useRef<{
    live: LiveConnection
    open: () => boolean
    stop: (reason: StopReason) => void
    unconfirmed: () => boolean
  } | null>(null)
  const refetchRef = useRef(refetch)
  useEffect(() => {
    refetchRef.current = refetch
  })

  useEffect(() => {
    if (ended.current !== null && ended.current >= generation) return // waiting for the refetch
    if (generation > joined.current) setRegenerated(true)
    joined.current = generation
    const fresh = new Y.Doc()
    let open = true
    let serverErrors = 0 // 1011 closes since this connection last got in (U3)
    const confirmation = trackConfirmation(fresh, (value) => open && setUnconfirmed(value))
    const live = connect({
      pageId: page.id,
      generation,
      doc: fresh,
      handlers: {
        onConnected: (value) => open && setConnected(value),
        onSynced: () => {
          serverErrors = 0
          if (open) setSynced(true)
        },
        onUnsynced: (count) => open && setUnsynced(count),
        onPeers: (states) => open && setPeers(peersOf(states, live.clientId)),
        onUnrepresentable: (value) => open && setUnrepresentable(value),
        onStored: (snapshot) => open && confirmation.stored(snapshot),
        onClose: (code) => {
          if (!open) return
          const outcome = closeOutcome(code, serverErrors)
          if (code === 1011) serverErrors += 1
          if (outcome.kind === 'retry') return
          end()
          queueMicrotask(() => live.destroy())
          if (outcome.kind === 'stop') {
            setStopped(outcome.reason)
            return
          }
          ended.current = generation
          refetchRef.current().then(
            (latest) => {
              if (latest.collab_generation <= generation) setStopped('invalid')
            },
            () => setStopped('not_found'),
          )
        },
      },
    })
    /** Before the document goes: what the server never confirmed is offered. */
    function keepUnconfirmed() {
      if (!confirmation.unconfirmed()) return
      try {
        const text = liveMarkdown(fresh).trim()
        if (text) setLost((before) => together(before, text))
      } catch {
        // content the schema does not allow: nothing to copy
      }
    }
    function end() {
      open = false
      keepUnconfirmed()
      setConnected(false)
      setPeers([])
    }
    const stop = (reason: StopReason) => {
      if (!open) return
      live.destroy() // at once: nothing more may reach the server
      end()
      setStopped(reason)
    }
    current.current = { live, open: () => open, stop, unconfirmed: confirmation.unconfirmed }
    const unregister = beforeLogout(async () => {
      if (open) await live.finish?.()
      open = false
      live.destroy()
    })
    setDoc(fresh)
    setConnection(live)
    setSynced(false)
    setUnsynced(0)
    setUnrepresentable(null)
    setUnconfirmed(false)
    setStopped(null)
    return () => {
      if (open) end() // a refetch of the page named a new generation before the socket
      current.current = null
      confirmation.destroy()
      unregister()
      live.destroy()
      fresh.destroy()
    }
  }, [connect, page.id, generation, attempt])

  const retry = useCallback(() => {
    ended.current = null
    setRegenerated(false)
    setAttempt((n) => n + 1)
  }, [])

  const refuse = useCallback((reason: StopReason) => current.current?.stop(reason), [])

  const loadMutation = useCallback(() => {
    const session = current.current
    if (!session || !session.open()) return
    session.live.reportLoadMutation?.()
    session.stop('invalid_content')
  }, [])

  const finish = useCallback(async () => {
    const session = current.current
    if (!session || !session.open() || !session.live.finish) return true
    // Stored, and the acknowledgement holds every change made here.
    return (await session.live.finish()) && !session.unconfirmed()
  }, [])

  return {
    doc,
    connection,
    generation,
    status: liveStatus({ connected, synced, unsynced }),
    peers,
    stopped,
    regenerated,
    lost,
    unsynced,
    unrepresentable,
    unconfirmed,
    retry,
    refuse,
    loadMutation,
    finish,
  }
}
