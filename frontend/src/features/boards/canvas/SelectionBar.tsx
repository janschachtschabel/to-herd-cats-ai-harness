import { ArrowDownToLine, ArrowUpToLine, Pencil, Spline, Trash2 } from 'lucide-react'
import type { KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ToolButton } from '@/features/wiki/collab/ToolButton'
import { useBoardContext } from './context'
import { authorName } from './useNames'
import { COLORS, hasWords, type Item, type ItemColor } from './items'
import { PlaceInOrder, type Place } from './PlaceInOrder'
import { SuggestionButtons } from './SuggestionButtons'
import { VoteButtons } from './VoteButtons'
import { mayVote } from './votes'

/** What can be done with the selected things, always at the same place above the board;
 *  for a reader only who made the one she chose. */
export function SelectionBar({
  selection,
  onColor,
  onOrder,
  onConnect,
  onLead,
  place,
  onPlace,
  onBack,
}: {
  selection: Item[]
  onColor: (color: ItemColor) => void
  onOrder: (to: 'front' | 'back') => void
  onConnect: () => void
  /** Changes what the one chosen arrow joins. */
  onLead: () => void
  /** Where the one chosen frame comes when the frames are played. */
  place: Place | null
  onPlace: (to: number | null) => void
  onBack: () => void
}) {
  const { t } = useTranslation()
  const { canEdit, startEditing, remove } = useBoardContext()
  const things = selection.filter((i) => i.kind !== 'connection')
  const colored = selection.filter((i) => i.kind === 'note' || i.kind === 'frame')
  const suggested = selection.filter((i) => i.suggested).map((i) => i.id)
  const [one] = selection
  const say = (key: string) => t(`boards.canvas.bar.${key}`)
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key !== 'Escape') return
    event.stopPropagation()
    if (!event.currentTarget.contains(event.target as Node)) return // it closed a menu
    onBack()
  }
  return (
    <div
      role="toolbar"
      aria-label={say('label')}
      onKeyDown={onKeyDown}
      className="flex flex-wrap items-center justify-center gap-1 rounded-lg border bg-popover p-1 text-popover-foreground shadow-sm"
    >
      {selection.length === 1 && mayVote(one!) && <VoteButtons item={one!} />}
      {canEdit && (
        <>
          {colored.length > 0 &&
            COLORS.map((color) => (
              <Button
                key={color}
                type="button"
                variant="ghost"
                size="icon-xs"
                aria-label={t(`boards.canvas.colors.${color}`)}
                aria-pressed={colored.every((i) => i.color === color)}
                onClick={() => onColor(color)}
                className="rounded-full aria-pressed:ring-2 aria-pressed:ring-ring"
              >
                <span
                  data-color={color}
                  className="board-note size-5 rounded-full border border-foreground/40"
                />
              </Button>
            ))}
          {selection.length === 1 && hasWords(one!.kind) && (
            <ToolButton
              label={say(one!.kind === 'image' ? 'describe' : 'edit')}
              icon={Pencil}
              onClick={() => startEditing(one!.id)}
            />
          )}
          {things.length > 0 && things.length <= 2 && (
            <ToolButton label={say('connect')} icon={Spline} onClick={onConnect} />
          )}
          {selection.length === 1 && one!.kind === 'connection' && (
            <ToolButton label={say('lead')} icon={Spline} onClick={onLead} />
          )}
          {place && <PlaceInOrder place={place} onPlace={onPlace} />}
          {things.length > 0 && (
            <>
              <ToolButton
                label={say('front')}
                icon={ArrowUpToLine}
                onClick={() => onOrder('front')}
              />
              <ToolButton
                label={say('back')}
                icon={ArrowDownToLine}
                onClick={() => onOrder('back')}
              />
            </>
          )}
          <ToolButton
            label={say('delete')}
            icon={Trash2}
            onClick={() => remove(selection.map((i) => i.id))}
          />
          {suggested.length > 0 && <SuggestionButtons ids={suggested} />}
        </>
      )}
      {selection.length === 1 && (
        <span className="px-1.5 text-xs text-muted-foreground">
          {t('boards.canvas.by', { name: authorName(t, one!.author) })}
        </span>
      )}
    </div>
  )
}
