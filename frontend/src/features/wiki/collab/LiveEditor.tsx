import { useNavigate } from '@tanstack/react-router'
import { Check } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import type { WikiPage } from '@/lib/api'
import { cn } from '@/lib/utils'
import { leaveReason, unsavedWork, type LeaveState } from './leaveRisk'
import { useLeaveGuard } from '../editor/useLeaveGuard'
import { useFetchLatestPage, useRefreshPage } from '../queries'
import { useWiki } from '../WikiContext'
import type { Connect } from './connect'
import { EditorBar } from './EditorBar'
import { Uploads } from './insert/uploads'
import { LiveSurface } from './LiveSurface'
import { Presence } from './Presence'
import { UnsaveableNotice } from './UnsaveableNotice'
import { SessionNotice } from './SessionNotice'
import { useLiveSession } from './useLiveSession'
import { useUnreachable } from './useUnreachable'

const STATUS_STYLE = {
  connecting: 'bg-muted text-muted-foreground',
  synced: 'bg-emerald-500/15 text-emerald-800 dark:text-emerald-300',
  saving: 'bg-amber-500/15 text-amber-800 dark:text-amber-300',
  offline: 'bg-destructive/10 text-destructive',
} as const

/** How long leaving within the app waits for a file on its way before it asks. */
const UPLOAD_WAIT_MS = 10_000

/** "Bearbeiten": the visual editor on the page's live session, the people
 *  in it and the connection state. When the session ends for good the text stays
 *  read-only and can be copied as Markdown. */
export function LiveEditor({ page, connect }: { page: WikiPage; connect?: Connect }) {
  const { t } = useTranslation()
  const { space, me } = useWiki()
  const fetchLatest = useFetchLatestPage()
  const navigate = useNavigate()
  const here = useRef(false)
  useEffect(() => {
    here.current = true
    return () => void (here.current = false)
  }, [])
  // A moved page is followed to its new address; what was not saved goes along. Never
  // somebody who has left the editor before the answer came.
  async function latestPage() {
    const latest = await fetchLatest(page)
    if (here.current && latest.path !== page.path) {
      await navigate({
        to: '/spaces/$spaceId/p/$',
        params: { spaceId: latest.space_id, _splat: latest.path },
        search: { view: 'live' },
        replace: true,
        ignoreBlocker: true,
      })
    }
    return latest
  }
  const live = useLiveSession(page, latestPage, connect)
  const [copied, setCopied] = useState<string | null>(null)
  const [uploads] = useState(() => new Uploads())
  const [finishing, setFinishing] = useState(false)
  const [notSaved, setNotSaved] = useState(false)
  const [toolbarSlot, setToolbarSlot] = useState<HTMLElement | null>(null)
  const notices = useRef<HTMLDivElement>(null)
  const refreshPage = useRefreshPage()
  // Leaving the editor shows the server's state: live saves bypass the page cache.
  const latest = useRef(page)
  useEffect(() => {
    latest.current = page
  })
  useEffect(() => () => refreshPage(latest.current), [refreshPage])
  const editable = live.stopped === null && live.status !== 'connecting'
  const unreachable = useUnreachable(live.stopped === null && live.status === 'connecting')
  const lost = live.lost && live.lost !== page.content_md.trim() ? live.lost : null
  // Unsaved while a change made here is not acknowledged as stored (review M2 T5), never
  // for the sync handshake of an untouched page (M4-1 P15). Once stopped, nothing more
  // reaches the server: only text that differs from the page is at stake (not the
  // editor's own empty paragraph of a refused session).
  const leaveState: LeaveState = {
    stopped: live.stopped,
    unsynced: live.unsynced,
    unrepresentable: !!live.unrepresentable,
    unconfirmed: live.unconfirmed,
    lostText: !!lost && copied !== lost,
  }
  const unsaved = unsavedWork(leaveState)
  // "Fertig" leaves once the server confirmed everything is stored, before this renders
  // again: the guard reads the latest answer when leaving.
  const leave = useRef({ unsaved, lost: false, confirmed: false, filesMissing: false })
  useEffect(() => {
    leave.current.unsaved = unsaved
    leave.current.lost = leaveState.lostText
    if (live.unconfirmed) leave.current.confirmed = false // written on after staying
  })
  // Leaving within the app saves first and asks only if that is not confirmed; the
  // question says why (review M2 U9).
  const reason = useRef('')
  const ongoing = useRef(true)
  const filesAtStake = () => ongoing.current && (uploads.busy || leave.current.filesMissing)
  useEffect(() => {
    reason.current = leaveReason(leaveState)
    ongoing.current = live.stopped === null
  })
  useLeaveGuard(
    () =>
      leave.current.lost || ((leave.current.unsaved || filesAtStake()) && !leave.current.confirmed),
    () => t(`wiki.live.leaveConfirm.${filesAtStake() ? 'uploading' : reason.current}`),
    {
      settle: async () => {
        if (live.stopped !== null) return // nothing more reaches the server
        setFinishing(true)
        const files = await uploads.settled(UPLOAD_WAIT_MS)
        leave.current.filesMissing = !files
        const saved = await live.finish()
        setFinishing(false)
        if (saved && files) leave.current.confirmed = true
      },
    },
  )

  async function done() {
    setFinishing(true)
    // A refused file is told above the text: who reads that decides, and presses again.
    const files = await uploads.settled()
    const saved = files && (await live.finish())
    setFinishing(false)
    setNotSaved(files && !saved)
    // Why it stayed is told above the text, maybe far from where "Fertig" was pressed.
    if (!files || (!saved && live.unrepresentable)) notices.current?.scrollIntoView()
    if (saved) {
      leave.current.confirmed = true
      // The page view then shows the stored text at once, not the old one first (T15).
      const latest = await fetchLatest(page).catch(() => page)
      if (!here.current) return
      await navigate({
        to: '/spaces/$spaceId/p/$',
        params: { spaceId: space.id, _splat: latest.path },
      })
    }
  }

  return (
    <section aria-labelledby="live-heading" className="flex flex-col gap-3">
      <EditorBar toolbarSlot={setToolbarSlot}>
        <div className="flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
            <h2
              id="live-heading"
              className="truncate text-base font-semibold tracking-tight sm:text-xl"
            >
              {page.title}
            </h2>
            <span
              role="status"
              className={cn(
                'shrink-0 rounded-full px-2 py-0.5 text-xs font-medium',
                STATUS_STYLE[live.status],
              )}
            >
              {live.stopped ? t('wiki.live.status.stopped') : t(`wiki.live.status.${live.status}`)}
            </span>
          </div>
          <div className="flex shrink-0 items-center gap-3">
            <Presence peers={live.peers} />
            <Button variant="outline" disabled={finishing} onClick={() => void done()}>
              <Check aria-hidden />
              {t('wiki.live.done')}
            </Button>
          </div>
        </div>
        {notSaved && !live.stopped && (
          <Alert variant="destructive">
            <AlertDescription className="text-foreground">
              {t('wiki.live.notSaved')}
            </AlertDescription>
          </Alert>
        )}
      </EditorBar>
      <div ref={notices} className="-mt-3" />
      {live.unrepresentable && !live.stopped && (
        <UnsaveableNotice notice={live.unrepresentable} doc={live.doc} />
      )}
      <SessionNotice
        page={page}
        live={live}
        lost={lost}
        unreachable={unreachable}
        onCopied={setCopied}
      />
      <LiveSurface
        key={live.doc.guid}
        pageId={page.id}
        doc={live.doc}
        connection={live.connection}
        editable={editable}
        label={t('wiki.live.label', { title: page.title })}
        uploads={uploads}
        toolbarSlot={toolbarSlot}
        userName={me?.user.name ?? ''}
        onContentError={() => live.refuse('invalid_content')}
        onLoadMutation={live.loadMutation}
      />
      <p className="text-xs text-muted-foreground">{t('wiki.live.hint')}</p>
    </section>
  )
}
