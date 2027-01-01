import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import type { Item } from './items'
import { useShortName } from './useNames'
import { ranking, signOf, usedSymbols, type VoteSymbol } from './votes'

/** What the votes say: for one symbol at a time, the most wanted first. */
export function ResultsDialog({
  items,
  onShow,
  onClear,
  onClose,
}: {
  items: ReadonlyMap<string, Item>
  onShow: (id: string) => void
  /** Undefined for whoever may not write here. */
  onClear?: () => Promise<void>
  onClose: () => void
}) {
  const { t } = useTranslation()
  const short = useShortName()
  const used = usedSymbols(items.values())
  const [chosen, setChosen] = useState<VoteSymbol | undefined>(used[0])
  const symbol = chosen && used.includes(chosen) ? chosen : used[0]
  const shown = useRef(false)
  const [asking, setAsking] = useState(false)
  const [clearing, setClearing] = useState<{ pending: boolean; error: unknown }>()
  const say = (key: string) => t(`boards.canvas.results.${key}`)

  const clear = async () => {
    setClearing({ pending: true, error: null })
    try {
      await onClear!()
      onClose()
    } catch (error) {
      setClearing({ pending: false, error })
    }
  }
  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent
        className="max-h-[85dvh] grid-rows-[auto_auto_minmax(0,1fr)_auto] sm:max-w-md"
        // The focus goes to what she chose, not back to the button.
        onCloseAutoFocus={(event) => shown.current && event.preventDefault()}
      >
        <DialogHeader>
          <DialogTitle>{say('title')}</DialogTitle>
          <DialogDescription>{say(symbol ? 'text' : 'none')}</DialogDescription>
        </DialogHeader>
        <div role="group" aria-label={say('symbols')} className="flex flex-wrap gap-1">
          {used.map((each) => (
            <Button
              key={each}
              type="button"
              size="sm"
              variant={each === symbol ? 'secondary' : 'ghost'}
              aria-pressed={each === symbol}
              aria-label={t(`boards.canvas.votes.${each}`)}
              onClick={() => setChosen(each)}
            >
              <span aria-hidden className="text-base">
                {signOf(each)}
              </span>
            </Button>
          ))}
        </div>
        <ol className="flex flex-col gap-1 overflow-y-auto">
          {symbol &&
            ranking(items.values(), symbol).map(({ item, count }) => (
              <li key={item.id}>
                <Button
                  type="button"
                  variant="ghost"
                  className="h-auto w-full justify-between gap-3 py-2 text-left whitespace-normal"
                  onClick={() => {
                    shown.current = true
                    onShow(item.id)
                  }}
                >
                  <span className="wrap-anywhere">{short(item)}</span>
                  <span className="shrink-0 tabular-nums">
                    {t('boards.canvas.results.votes', { count })}
                  </span>
                </Button>
              </li>
            ))}
        </ol>
        {onClear && symbol && (
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setAsking(true)}>
              {say('clear')}
            </Button>
          </DialogFooter>
        )}
        <ConfirmDialog
          open={asking}
          title={say('clearTitle')}
          text={say('clearText')}
          confirmLabel={say('clearConfirm')}
          destructive
          pending={clearing?.pending ?? false}
          error={clearing?.error ?? null}
          onConfirm={() => void clear()}
          onOpenChange={(open) => {
            setAsking(open)
            setClearing(undefined)
          }}
        />
      </DialogContent>
    </Dialog>
  )
}
