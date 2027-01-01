import { TargetRow } from '@/features/quick/TargetRow'
import { cn } from '@/lib/utils'
import { isHit, type PaletteItem } from './queries'
import { SearchHitRow } from './SearchHitRow'

/** The palette's options: hits, or what was opened last. The focus stays in the field. */
export function PaletteList({
  id,
  label,
  items,
  active,
  optionId,
  onActive,
  onOpen,
}: {
  id: string
  label: string
  items: PaletteItem[]
  active: number
  optionId: (index: number) => string
  onActive: (index: number) => void
  onOpen: (item: PaletteItem) => void
}) {
  return (
    <ul id={id} role="listbox" aria-label={label} className="flex flex-col gap-1">
      {items.map((item, i) => (
        <li
          key={`${isHit(item) ? item.type : 'recent'}-${item.id}`}
          id={optionId(i)}
          role="option"
          aria-selected={i === active}
          className={cn(
            'cursor-pointer rounded-md px-3 py-2 text-sm',
            i === active ? 'bg-accent' : 'hover:bg-accent/60',
          )}
          onMouseEnter={() => onActive(i)}
          onClick={() => onOpen(item)}
        >
          {isHit(item) ? <SearchHitRow hit={item} /> : <TargetRow target={item} />}
        </li>
      ))}
    </ul>
  )
}
