import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { hasLines, textMax } from './items'
import type { Conflict } from './store'

/** Two people wrote on one thing, or it was deleted under her words. Nothing is lost
 *  before she has seen both versions and chosen, so it does not close by itself. */
export function ConflictDialog({
  conflict,
  onDecide,
}: {
  conflict: Conflict
  /** The words to store; null leaves what is there. */
  onDecide: (text: string | null) => void
}) {
  const { t } = useTranslation()
  const content = useRef<HTMLDivElement>(null)
  const { kind, mine, theirs } = conflict
  const gone = theirs === null
  const both = `${theirs}\n\n${mine}`
  const fits = hasLines(kind) && both.length <= textMax(kind)
  const say = (key: string) => t(`boards.canvas.conflict.${gone ? 'gone' : 'both'}.${key}`)
  return (
    <Dialog open>
      <DialogContent
        ref={content}
        tabIndex={-1}
        showCloseButton={false}
        // Never on a button: it opens by itself, and the next key would choose.
        onOpenAutoFocus={(event) => {
          event.preventDefault()
          content.current?.focus()
        }}
        onEscapeKeyDown={(event) => event.preventDefault()}
        onInteractOutside={(event) => event.preventDefault()}
        className="max-h-[calc(100dvh-2rem)] overflow-y-auto sm:max-w-lg"
      >
        <DialogHeader>
          <DialogTitle>{say('title')}</DialogTitle>
          <DialogDescription>{say('text')}</DialogDescription>
        </DialogHeader>
        <Version label={t('boards.canvas.conflict.mine')} text={mine} />
        {!gone && <Version label={t('boards.canvas.conflict.theirs')} text={theirs} />}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="outline" onClick={() => onDecide(null)}>
            {say('drop')}
          </Button>
          {!gone && fits && (
            <Button variant="outline" onClick={() => onDecide(both)}>
              {t('boards.canvas.conflict.keepBoth')}
            </Button>
          )}
          <Button onClick={() => onDecide(mine)}>{say('keep')}</Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}

function Version({ label, text }: { label: string; text: string }) {
  const { t } = useTranslation()
  return (
    <figure className="flex flex-col gap-1">
      <figcaption className="font-medium">{label}</figcaption>
      <blockquote className="rounded-md border bg-muted/40 p-2 wrap-anywhere whitespace-pre-wrap">
        {text || t('boards.canvas.conflict.nothing')}
      </blockquote>
    </figure>
  )
}
