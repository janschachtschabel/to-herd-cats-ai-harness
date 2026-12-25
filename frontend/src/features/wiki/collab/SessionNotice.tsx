import { Link } from '@tanstack/react-router'
import { Copy } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { MAX_TABLE_CELLS } from '@collab/cells.mjs'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import type { WikiPage } from '@/lib/api'
import { copyText } from '@/lib/clipboard'
import { useWiki } from '../WikiContext'
import { FINAL_STOPS, MARKDOWN_STOPS } from './liveSession'
import type { LiveSession } from './useLiveSession'

/** Why the live session ended, began anew or cannot be reached, with the ways on: copy
 *  the text about to be lost, reload, or go to the Markdown editor. */
export function SessionNotice({
  page,
  live,
  lost,
  unreachable,
  onCopied,
}: {
  page: WikiPage
  live: LiveSession
  lost: string | null
  /** Still no connection after a while (`useUnreachable`). */
  unreachable: boolean
  /** The text now on the clipboard, or null when copying failed. */
  onCopied: (text: string | null) => void
}) {
  const { t, i18n } = useTranslation()
  const [copied, setCopied] = useState<string | null>(null)
  const [byHand, setByHand] = useState(false)
  const { stopped } = live
  if (!stopped && !live.regenerated && !unreachable && !lost) return null

  async function copy() {
    if (!lost) return
    const ok = await copyText(lost)
    setCopied(ok ? lost : null)
    onCopied(ok ? lost : null)
    setByHand(!ok)
  }

  return (
    <Alert variant={stopped ? 'destructive' : 'default'}>
      <AlertDescription className="flex flex-col gap-2 text-foreground">
        {(stopped || live.regenerated) && (
          <p>
            {stopped
              ? t(`wiki.live.stop.${stopped}`, {
                  cells: MAX_TABLE_CELLS.toLocaleString(i18n.language),
                })
              : t('wiki.live.regenerated')}
          </p>
        )}
        {unreachable && <p>{t('wiki.live.unreachable')}</p>}
        {lost && <p>{t('wiki.live.lostText')}</p>}
        <div className="flex flex-wrap gap-2">
          {lost && (
            <Button size="sm" variant="outline" onClick={() => void copy()}>
              <Copy aria-hidden />
              {copied === lost ? t('wiki.live.copied') : t('wiki.live.copy')}
            </Button>
          )}
          {stopped && !FINAL_STOPS.has(stopped) && (
            <Button size="sm" variant="outline" onClick={live.retry}>
              {t('wiki.live.reload')}
            </Button>
          )}
          {(unreachable || (stopped && MARKDOWN_STOPS.has(stopped))) && (
            <MarkdownEditorLink page={page} />
          )}
        </div>
        {lost && byHand && <CopyByHand text={lost} />}
      </AlertDescription>
    </Alert>
  )
}

function MarkdownEditorLink({ page }: { page: WikiPage }) {
  const { t } = useTranslation()
  const { space } = useWiki()
  return (
    <Button size="sm" variant="outline" asChild>
      <Link
        to="/spaces/$spaceId/p/$"
        params={{ spaceId: space.id, _splat: page.path }}
        search={{ view: 'edit' }}
      >
        {t('wiki.live.markdownEditor')}
      </Link>
    </Button>
  )
}

/** The text to select and copy when the browser gives no clipboard (AU5-10). */
function CopyByHand({ text }: { text: string }) {
  const { t } = useTranslation()
  return (
    <label className="flex flex-col gap-1">
      {t('states.copyFailed')}
      <Textarea readOnly rows={8} value={text} onFocus={(event) => event.target.select()} />
    </label>
  )
}
