import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { useBoardContext } from './context'
import type { Item } from './items'
import { signOf } from './votes'

/** How often a thing was voted for, on its lower edge; pressed, it is one's own vote. The
 *  numbers are read out with the thing, so the keyboard stops here only once it is chosen. */
export function VoteChips({ item, selected }: { item: Item; selected: boolean }) {
  const { t } = useTranslation()
  const { vote } = useBoardContext()
  if (item.votes.length === 0) return null
  return (
    <div className="nodrag nopan absolute -bottom-3 left-2 z-10 flex w-max gap-1">
      {item.votes.map(({ symbol, count, mine }) => (
        <button
          key={symbol}
          type="button"
          tabIndex={selected ? 0 : -1}
          aria-pressed={mine}
          aria-label={t('boards.canvas.votes.read', {
            what: t(`boards.canvas.votes.${symbol}`),
            count,
          })}
          onClick={(event) => {
            event.stopPropagation() // it does not choose the thing
            vote(item, symbol)
          }}
          className={cn(
            'flex items-center gap-1 rounded-full border bg-popover px-2 py-0.5 text-sm leading-tight text-popover-foreground shadow-sm outline-none focus-visible:ring-2 focus-visible:ring-ring',
            mine &&
              'border-primary bg-secondary font-medium text-secondary-foreground ring-1 ring-primary',
          )}
        >
          <span aria-hidden>{signOf(symbol)}</span>
          <span className="tabular-nums">{count}</span>
        </button>
      ))}
    </div>
  )
}
