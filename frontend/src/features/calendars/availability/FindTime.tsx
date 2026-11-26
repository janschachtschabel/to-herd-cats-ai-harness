import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Field } from '@/features/shared/forms'
import { addDays } from '../dates'
import type { EventValues } from '../event/form'
import type { Person } from './PersonRow'
import { leftOutBody, type FreeSlotsIn, type LeftOut } from './queries'
import { SlotList } from './SlotList'
import { defaultDuration, searchProblem, searchWindow, type Interval } from './timeline'

/** How many days the search spans at first (the API allows 62). */
const FIRST_SPAN_DAYS = 14

const WEEKDAYS = [1, 2, 3, 4, 5]
const EVERY_DAY = [1, 2, 3, 4, 5, 6, 7]

/** A search whose whole range is over (said at the last day, never asked). */
const PAST = 'past'
const STEP_MS = 5 * 60_000
/** The moment rounded up to the 5-minute grid the slots lie on. */
const nextStep = (ms: number) => Math.ceil(ms / STEP_MS) * STEP_MS

/** Where a refused search's code belongs among the fields. */
const FIELD_OF: Record<string, 'duration' | 'last' | 'to'> = {
  'calendar.invalid_duration': 'duration',
  'calendar.invalid_window': 'last',
  'calendar.window_too_long': 'last',
  'calendar.invalid_working_hours': 'to',
}

/** „Zeit finden“ (plan M10 task 12a): slots of a length where everyone asked is free,
 *  within working hours in the form's zone, the earliest first; the slot picked goes
 *  back to the event's form (`onPick`). Every search is a counted question, so it runs
 *  on the button only. */
export function FindTime({
  people,
  values,
  shownZone,
  exceptEvent,
  onPick,
}: {
  people: Person[]
  values: EventValues
  /** Where slots are shown: the event's zone, or the browser's if it does not know it. */
  shownZone: string
  /** The event being changed: the server leaves it out, so its own time is offered. */
  exceptEvent?: LeftOut | undefined
  onPick: (slot: Interval) => void
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  return (
    <>
      <Button
        type="button"
        size="sm"
        variant="outline"
        disabled={people.length === 0}
        onClick={() => setOpen(true)}
      >
        {t('calendar.findTime.open')}
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t('calendar.findTime.title')}</DialogTitle>
            <DialogDescription>
              {t('calendar.findTime.description', { zone: values.zone })}
            </DialogDescription>
          </DialogHeader>
          {open && (
            <Search
              people={people}
              values={values}
              shownZone={shownZone}
              exceptEvent={exceptEvent}
              onPick={(slot) => {
                onPick(slot)
                setOpen(false)
              }}
            />
          )}
        </DialogContent>
      </Dialog>
    </>
  )
}

function Search({
  people,
  values,
  shownZone,
  exceptEvent,
  onPick,
}: {
  people: Person[]
  values: EventValues
  shownZone: string
  exceptEvent: LeftOut | undefined
  onPick: (slot: Interval) => void
}) {
  const { t } = useTranslation()
  const zone = values.zone
  const [duration, setDuration] = useState(String(defaultDuration(values)))
  const [first, setFirst] = useState(values.startDate)
  const [last, setLast] = useState(() => addDays(values.startDate, FIRST_SPAN_DAYS - 1))
  const [from, setFrom] = useState('09:00')
  const [to, setTo] = useState('17:00')
  const [weekends, setWeekends] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const [asked, setAsked] = useState<{ input: FreeSlotsIn; round: number } | null>(null)
  const errorAt = (field: 'duration' | 'last' | 'to') =>
    problem === PAST
      ? field === 'last'
        ? t('calendar.findTime.past')
        : undefined
      : problem && FIELD_OF[problem] === field
        ? t(`errors.${problem}`)
        : undefined

  const search = () => {
    const minutes = Number(duration)
    const found = searchProblem({ duration: minutes, first, last, from, to, zone })
    setProblem(found)
    if (found) return
    const span = searchWindow({ first, last, zone })
    // Nothing that is over is offered: the search starts now at the earliest (R12a-3).
    const start = Math.max(Date.parse(span.start), nextStep(Date.now()))
    if (start >= Date.parse(span.end)) {
      setProblem(PAST)
      return
    }
    const input: FreeSlotsIn = {
      people: people.map((p) => p.id),
      start: new Date(start).toISOString(),
      end: span.end,
      duration_minutes: minutes,
      hours: { days: weekends ? EVERY_DAY : WEEKDAYS, start: from, end: to },
      time_zone: zone,
      limit: 10,
      ...leftOutBody(exceptEvent),
    }
    // Each press asks once more (a round of its own), never an answer kept from before.
    setAsked((before) => ({ input, round: (before?.round ?? 0) + 1 }))
  }

  return (
    <div className="flex flex-col gap-4">
      <form
        noValidate
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault()
          event.stopPropagation() // not the event's form around the dialog's portal
          search()
        }}
      >
        <Field label={t('calendar.findTime.duration')} error={errorAt('duration')}>
          {(props) => (
            <Input
              {...props}
              type="number"
              min={5}
              max={1440}
              step={5}
              value={duration}
              onChange={(e) => setDuration(e.target.value)}
            />
          )}
        </Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label={t('calendar.findTime.first')}>
            {(props) => (
              <Input
                {...props}
                type="date"
                value={first}
                onChange={(e) => setFirst(e.target.value)}
              />
            )}
          </Field>
          <Field label={t('calendar.findTime.last')} error={errorAt('last')}>
            {(props) => (
              <Input
                {...props}
                type="date"
                value={last}
                onChange={(e) => setLast(e.target.value)}
              />
            )}
          </Field>
          <Field label={t('calendar.findTime.from')}>
            {(props) => (
              <Input
                {...props}
                type="time"
                value={from}
                onChange={(e) => setFrom(e.target.value)}
              />
            )}
          </Field>
          <Field label={t('calendar.findTime.to')} error={errorAt('to')}>
            {(props) => (
              <Input {...props} type="time" value={to} onChange={(e) => setTo(e.target.value)} />
            )}
          </Field>
        </div>
        <label className="flex items-center gap-2 text-sm font-medium">
          <input
            type="checkbox"
            className="size-4 accent-primary"
            checked={weekends}
            onChange={(e) => setWeekends(e.target.checked)}
          />
          {t('calendar.findTime.weekends')}
        </label>
        <Button type="submit" className="self-start">
          {t('calendar.findTime.search')}
        </Button>
      </form>
      {asked && (
        <SlotList
          input={asked.input}
          round={asked.round}
          people={people}
          zone={shownZone}
          onPick={onPick}
        />
      )}
    </div>
  )
}
