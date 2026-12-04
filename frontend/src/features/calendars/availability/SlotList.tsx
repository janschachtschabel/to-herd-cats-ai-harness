import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import type { Person } from './PersonRow'
import { useFreeSlots, type FreeSlotsIn } from './queries'
import type { Interval } from './timeline'

/** The slots a search found, each a button that picks it; further pages on request;
 *  who was left out (too dense to compute) by name. */
export function SlotList({
  input,
  round,
  people,
  zone,
  onPick,
}: {
  input: FreeSlotsIn
  round: number
  people: Person[]
  zone: string
  onPick: (slot: Interval) => void
}) {
  const { t, i18n } = useTranslation()
  const slots = useFreeSlots(input, round)
  if (slots.isPending) return <p className="text-sm text-muted-foreground">{t('states.loading')}</p>
  if (slots.isError && !slots.data) {
    const limited = slots.error instanceof ApiError && slots.error.status === 429
    return (
      <p role="alert" className={limited ? 'text-sm' : 'text-sm text-destructive'}>
        {errorMessage(t, slots.error)}
      </p>
    )
  }
  const found = slots.data?.pages.flatMap((page) => page.items) ?? []
  const left = slots.data?.pages[0]?.not_considered ?? []
  const names = left.map(
    (id) => people.find((p) => p.id === id)?.name ?? t('calendar.availability.someone'),
  )
  const format = new Intl.DateTimeFormat(i18n.language, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: zone,
  })
  return (
    <div className="flex flex-col gap-2" aria-live="polite">
      {names.length > 0 && (
        <p className="text-sm text-muted-foreground">
          {t('calendar.findTime.notConsidered', { names: names.join(', ') })}
        </p>
      )}
      {found.length === 0 ? (
        <p className="text-sm">{t('calendar.findTime.none')}</p>
      ) : (
        <ul aria-label={t('calendar.findTime.slots')} className="flex flex-col gap-1">
          {found.map((slot) => (
            <li key={slot.start}>
              <Button
                type="button"
                variant="outline"
                className="w-full justify-start tabular-nums"
                onClick={() => onPick(slot)}
              >
                {format.formatRange(new Date(slot.start), new Date(slot.end))}
              </Button>
            </li>
          ))}
        </ul>
      )}
      {slots.isError && (
        <p role="alert" className="text-sm text-destructive">
          {errorMessage(t, slots.error)}
        </p>
      )}
      {slots.hasNextPage && (
        <Button
          type="button"
          variant="ghost"
          className="self-start"
          disabled={slots.isFetchingNextPage}
          onClick={() => void slots.fetchNextPage()}
        >
          {slots.isFetchingNextPage ? t('states.loadingMore') : t('calendar.findTime.more')}
        </Button>
      )}
    </div>
  )
}
