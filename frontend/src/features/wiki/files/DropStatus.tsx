import { X } from 'lucide-react'
import { useRef, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import { WikiError } from '../WikiError'
import type { Drop } from './dropping'

/** Files on their way into the space, then what became of them; the outcome stays,
 *  also over leaving the tab, until it is closed or new files are put down. */
export function DropStatus({
  drop,
  onStop,
  onDismiss,
  dropButton,
}: {
  drop: Drop
  onStop: () => void
  onDismiss: () => void
  /** Gets the focus once the message is closed. */
  dropButton: RefObject<HTMLButtonElement | null>
}) {
  const { t } = useTranslation()
  const region = useRef<HTMLDivElement>(null)
  const { total, stored, page, refused, unsent } = drop
  const done = stored + refused.length
  return (
    <div ref={region} tabIndex={-1} className="mb-4 flex items-start gap-3 text-sm outline-none">
      <div className="flex min-w-0 flex-1 flex-col gap-3">
        {drop.running && (
          <div className="flex max-w-xl flex-wrap items-center gap-3">
            <progress
              className="h-2 min-w-40 flex-1 accent-primary"
              aria-label={t('wiki.files.dropping')}
              max={total}
              value={done}
            />
            <span className="text-muted-foreground tabular-nums">
              {t('wiki.files.progress', { done, total })}
            </span>
            <Button
              size="sm"
              variant="outline"
              disabled={drop.stopping}
              onClick={() => {
                onStop()
                region.current?.focus()
              }}
            >
              {drop.stopping ? t('wiki.files.stopping') : t('wiki.files.stop')}
            </Button>
          </div>
        )}
        <div role="status" className="max-w-prose">
          {drop.running
            ? drop.slowed && !drop.stopping && t('wiki.files.slowed')
            : stored > 0 && t('wiki.files.dropped', { count: stored, page: page?.title })}
        </div>
        <WikiError error={drop.error} />
        {!drop.running && refused.length > 0 && (
          <Alert variant="destructive">
            <AlertDescription>
              <p className="font-medium text-destructive">{t('wiki.files.refused')}</p>
              <ul className="list-disc pl-5">
                {refused.map(({ name, error }, index) => (
                  <li key={index} className="wrap-anywhere">
                    {name}: {errorMessage(t, error)}
                  </li>
                ))}
              </ul>
            </AlertDescription>
          </Alert>
        )}
        {unsent.length > 0 && (
          <Alert>
            <AlertDescription>
              <p className="font-medium">{t('wiki.files.unsent', { count: unsent.length })}</p>
              <ul className="list-disc pl-5">
                {unsent.map((name, index) => (
                  <li key={index} className="wrap-anywhere">
                    {name}
                  </li>
                ))}
              </ul>
            </AlertDescription>
          </Alert>
        )}
      </div>
      {!drop.running && (
        <Button
          size="icon-sm"
          variant="ghost"
          aria-label={t('wiki.files.dismiss')}
          onClick={() => {
            onDismiss()
            dropButton.current?.focus()
          }}
        >
          <X aria-hidden />
        </Button>
      )}
    </div>
  )
}
