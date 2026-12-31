import { Copy } from 'lucide-react'
import { useEffect, useState, useSyncExternalStore } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { copyText } from '@/lib/clipboard'
import type { BoardSync } from './canvas/sync'
import { leftOn, show } from './canvas/syncs'

/** Where a board was: what she had written on it and nobody has stored, to copy. */
export function LostWords({ boardId }: { boardId: string }) {
  const [sync] = useState(() => leftOn(boardId))
  return sync ? <Words boardId={boardId} sync={sync} /> : null
}

function Words({ boardId, sync }: { boardId: string; sync: BoardSync }) {
  const { t } = useTranslation()
  useSyncExternalStore(sync.subscribe, sync.snapshot)
  const [copied, setCopied] = useState<boolean | null>(null)
  useEffect(() => show(boardId, sync), [boardId, sync])
  const text = sync.words().join('\n\n')
  if (!text) return null
  return (
    <section aria-label={t('boards.lost.title')} className="flex max-w-3xl flex-col gap-2">
      <p>{t('boards.lost.text')}</p>
      <Textarea
        readOnly
        rows={8}
        aria-label={t('boards.lost.title')}
        value={text}
        onFocus={(event) => event.target.select()}
      />
      <div className="flex items-center gap-3">
        <Button
          size="sm"
          variant="outline"
          onClick={() => void copyText(text).then((ok) => setCopied(ok))}
        >
          <Copy aria-hidden />
          {t(copied ? 'boards.lost.copied' : 'boards.lost.copy')}
        </Button>
        {copied === false && <span role="alert">{t('states.copyFailed')}</span>}
      </div>
    </section>
  )
}
