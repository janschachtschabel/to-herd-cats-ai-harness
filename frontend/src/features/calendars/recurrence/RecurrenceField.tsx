import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { weekStart } from '../dates'
import {
  type Anchor,
  defaultRecurrence,
  MAX_COUNT,
  MAX_INTERVAL,
  monthlyChoices,
  nthOf,
  type Recurrence,
  type RecurrenceKind,
  WEEKDAYS,
  weekdayOf,
  type Weekday,
} from './rrule'

const KINDS: RecurrenceKind[] = ['none', 'daily', 'weekly', 'monthly', 'yearly']

/** A weekday's name in `locale` (2024-01-01 was a Monday). */
function weekdayName(day: Weekday, locale: string, width: 'long' | 'short'): string {
  const date = new Date(Date.UTC(2024, 0, 1 + WEEKDAYS.indexOf(day)))
  return new Intl.DateTimeFormat(locale, { weekday: width, timeZone: 'UTC' }).format(date)
}

/** The series editor (plan M10 decision 17): rules, never single dates. A stored rule
 *  the form cannot show stays „Eigene Regel“ (`original`) and is kept as it is. */
export function RecurrenceField({
  value,
  original,
  anchor,
  error,
  onChange,
}: {
  value: Recurrence
  /** The rule as loaded: a custom one can be chosen again after trying another. */
  original: Recurrence | null
  anchor: Anchor
  error?: string | undefined
  onChange: (next: Recurrence) => void
}) {
  const { t, i18n } = useTranslation()
  const id = useId()
  const locale = i18n.language
  const custom = original?.kind === 'custom' ? original : null
  const set = (patch: Partial<Recurrence>) => onChange({ ...value, ...patch })
  const choose = (kind: RecurrenceKind) => {
    if (kind === 'custom' && custom) return onChange(custom)
    // Days and the last day come from the start as it is now; a repeating rule's
    // interval and end are kept.
    const fresh = defaultRecurrence(kind, anchor)
    const repeating = value.kind !== 'none' && value.kind !== 'custom'
    onChange(
      repeating
        ? {
            ...fresh,
            interval: value.interval,
            end: value.end,
            until: value.until,
            count: value.count,
          }
        : fresh,
    )
  }
  const errorId = `${id}-error`
  const repeats = value.kind !== 'none' && value.kind !== 'custom'

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`${id}-kind`}>{t('calendar.recurrence.label')}</Label>
        <NativeSelect
          id={`${id}-kind`}
          value={value.kind}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          onChange={(event) => choose(event.target.value as RecurrenceKind)}
        >
          {KINDS.map((kind) => (
            <option key={kind} value={kind}>
              {t(`calendar.recurrence.kinds.${kind}`)}
            </option>
          ))}
          {custom && <option value="custom">{t('calendar.recurrence.kinds.custom')}</option>}
        </NativeSelect>
      </div>
      {value.kind === 'custom' && (
        <p className="text-xs text-muted-foreground">
          {value.text
            ? t('calendar.recurrence.custom', { rule: value.text })
            : t('calendar.recurrence.customDates')}
        </p>
      )}
      {repeats && (
        <div className="flex items-center gap-2">
          <Label htmlFor={`${id}-interval`}>{t('calendar.recurrence.interval')}</Label>
          <Input
            id={`${id}-interval`}
            type="number"
            min={1}
            max={MAX_INTERVAL}
            className="w-20"
            value={Number.isNaN(value.interval) ? '' : value.interval}
            onChange={(event) => set({ interval: event.target.valueAsNumber })}
          />
          <span className="text-sm">
            {t(`calendar.recurrence.units.${value.kind}`, { count: value.interval || 1 })}
          </span>
        </div>
      )}
      {value.kind === 'weekly' && (
        <fieldset className="flex flex-col gap-1.5">
          <legend className="mb-1.5 text-sm font-medium">
            {t('calendar.recurrence.weekdays')}
          </legend>
          <div className="flex flex-wrap gap-1">
            {ordered(locale).map((day) => {
              const checked = value.weekdays.includes(day)
              return (
                <label
                  key={day}
                  className="flex min-w-10 cursor-pointer items-center justify-center rounded-md border px-2 py-1 text-sm has-checked:border-primary has-checked:bg-primary has-checked:text-primary-foreground has-focus-visible:ring-3 has-focus-visible:ring-ring/50"
                >
                  <input
                    type="checkbox"
                    className="sr-only"
                    checked={checked}
                    aria-label={weekdayName(day, locale, 'long')}
                    onChange={() =>
                      set({
                        weekdays: checked
                          ? value.weekdays.filter((d) => d !== day)
                          : [...value.weekdays, day],
                      })
                    }
                  />
                  <span aria-hidden>{weekdayName(day, locale, 'short')}</span>
                </label>
              )
            })}
          </div>
        </fieldset>
      )}
      {value.kind === 'monthly' && (
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`${id}-monthly`}>{t('calendar.recurrence.monthly')}</Label>
          <NativeSelect
            id={`${id}-monthly`}
            value={monthlyChoices(anchor).includes(value.monthly) ? value.monthly : 'weekday'}
            onChange={(event) => set({ monthly: event.target.value as Recurrence['monthly'] })}
          >
            {monthlyChoices(anchor).map((mode) => (
              <option key={mode} value={mode}>
                {monthlyLabel(t, mode, anchor, locale)}
              </option>
            ))}
          </NativeSelect>
        </div>
      )}
      {repeats && <EndFields value={value} onChange={set} />}
      {error && (
        <p id={errorId} className="text-xs text-destructive">
          {error}
        </p>
      )}
    </div>
  )
}

function ordered(locale: string): Weekday[] {
  const first = weekStart(locale) - 1
  return [...WEEKDAYS.slice(first), ...WEEKDAYS.slice(0, first)]
}

function monthlyLabel(
  t: ReturnType<typeof useTranslation>['t'],
  mode: Recurrence['monthly'],
  anchor: Anchor,
  locale: string,
): string {
  const weekday = weekdayName(weekdayOf(anchor.day), locale, 'long')
  if (mode === 'day')
    return t('calendar.recurrence.monthlyDay', { day: Number(anchor.day.slice(8)) })
  if (mode === 'weekday')
    return t('calendar.recurrence.monthlyWeekday', { nth: nthOf(anchor.day), weekday })
  return t('calendar.recurrence.monthlyLast', { weekday })
}

/** Ends never, on a day, or after a number of times. */
function EndFields({
  value,
  onChange,
}: {
  value: Recurrence
  onChange: (patch: Partial<Recurrence>) => void
}) {
  const { t } = useTranslation()
  const name = useId()
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1.5 text-sm font-medium">{t('calendar.recurrence.end')}</legend>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="radio"
          name={name}
          className="size-4 accent-primary"
          checked={value.end === 'never'}
          onChange={() => onChange({ end: 'never' })}
        />
        {t('calendar.recurrence.ends.never')}
      </label>
      <div className="flex items-center gap-2 text-sm">
        <label className="flex items-center gap-2">
          <input
            type="radio"
            name={name}
            className="size-4 accent-primary"
            checked={value.end === 'until'}
            onChange={() => onChange({ end: 'until' })}
          />
          {t('calendar.recurrence.ends.until')}
        </label>
        <Input
          type="date"
          className="w-40"
          aria-label={t('calendar.recurrence.untilDay')}
          value={value.until}
          disabled={value.end !== 'until'}
          onChange={(event) => onChange({ until: event.target.value })}
        />
      </div>
      <div className="flex items-center gap-2 text-sm">
        <label className="flex items-center gap-2">
          <input
            type="radio"
            name={name}
            className="size-4 accent-primary"
            checked={value.end === 'count'}
            onChange={() => onChange({ end: 'count' })}
          />
          {t('calendar.recurrence.ends.count')}
        </label>
        <Input
          type="number"
          min={1}
          max={MAX_COUNT}
          className="w-24"
          aria-label={t('calendar.recurrence.count')}
          value={Number.isNaN(value.count) ? '' : value.count}
          disabled={value.end !== 'count'}
          onChange={(event) => onChange({ count: event.target.valueAsNumber })}
        />
        <span>{t('calendar.recurrence.times')}</span>
      </div>
    </fieldset>
  )
}
