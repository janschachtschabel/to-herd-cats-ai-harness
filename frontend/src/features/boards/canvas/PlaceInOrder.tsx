import { Undo2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { ToolButton } from '@/features/wiki/collab/ToolButton'

export interface Place {
  /** From 1, of so many. */
  at: number
  of: number
  /** Whether anybody gave the frames an order of their own. */
  given: boolean
}

/** The place of the chosen frame when the frames are played, and the way back to the order
 *  in which they lie. */
export function PlaceInOrder({
  place,
  onPlace,
}: {
  place: Place
  /** Null: all again as they lie. */
  onPlace: (to: number | null) => void
}) {
  const { t } = useTranslation()
  return (
    <>
      <div className="w-40">
        <NativeSelect
          aria-label={t('boards.canvas.order.label')}
          value={place.at}
          onChange={(event) => onPlace(Number(event.target.value))}
        >
          {Array.from({ length: place.of }, (_, i) => (
            <option key={i} value={i + 1}>
              {t('boards.canvas.order.at', { at: i + 1, of: place.of })}
            </option>
          ))}
        </NativeSelect>
      </div>
      {place.given && (
        <ToolButton
          label={t('boards.canvas.order.reset')}
          icon={Undo2}
          onClick={() => onPlace(null)}
        />
      )}
    </>
  )
}
