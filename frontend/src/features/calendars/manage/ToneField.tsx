import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { TONE_DOT, type CalendarColor } from '../display'
import { TONES } from './form'

/** The calendar's tone as eight radio buttons, each named (colour is never the only
 *  sign: the list and every event name their calendar). */
export function ToneField({
  value,
  onChange,
}: {
  value: CalendarColor
  onChange: (tone: CalendarColor) => void
}) {
  const { t } = useTranslation()
  return (
    <fieldset className="flex flex-col gap-1.5">
      <legend className="mb-1.5 text-sm font-medium">{t('calendar.manage.tone')}</legend>
      <div className="flex flex-wrap gap-2">
        {TONES.map((tone) => (
          <label
            key={tone}
            className="flex cursor-pointer items-center gap-1.5 rounded-md border px-2 py-1 text-sm has-[:checked]:border-primary has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring"
          >
            <input
              type="radio"
              name="calendar-tone"
              value={tone}
              checked={value === tone}
              onChange={() => onChange(tone)}
              className="sr-only"
            />
            <span aria-hidden className={cn('size-3 rounded-full', TONE_DOT[tone])} />
            {t(`calendar.tones.${tone}`)}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
