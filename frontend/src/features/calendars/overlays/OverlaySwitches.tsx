import { useTranslation } from 'react-i18next'
import type { OverlayKind } from './place'

/** The switches of the overlay kinds one may have (automations only with the right
 *  to see them), each on until switched off. */
export function OverlaySwitches({
  kinds,
  hidden,
  onToggle,
}: {
  kinds: readonly OverlayKind[]
  hidden: ReadonlySet<OverlayKind>
  onToggle: (kind: OverlayKind) => void
}) {
  const { t } = useTranslation()
  return (
    <fieldset className="flex min-w-0 flex-col gap-1">
      <legend className="mb-1 text-sm font-semibold">{t('calendar.overlays.title')}</legend>
      {kinds.map((kind) => (
        <label
          key={kind}
          className="flex min-w-0 cursor-pointer items-center gap-2 rounded-md px-1 py-0.5 text-sm hover:bg-muted"
        >
          <input
            type="checkbox"
            className="size-4 shrink-0 accent-primary"
            checked={!hidden.has(kind)}
            onChange={() => onToggle(kind)}
          />
          <span className="min-w-0 flex-1 truncate">{t(`calendar.overlays.kinds.${kind}`)}</span>
        </label>
      ))}
    </fieldset>
  )
}
