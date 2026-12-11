import type { Schemas } from '@/lib/api'
import type { CalendarColor } from '../display'
import type { Calendar } from '../queries'

/** The eight fixed tones in the order they are offered. */
export const TONES: readonly CalendarColor[] = [
  'blue',
  'green',
  'amber',
  'red',
  'violet',
  'teal',
  'pink',
  'slate',
]

/** The calendar form: a new calendar also names its space. */
export interface CalendarValues {
  space_id: string
  name: string
  color: CalendarColor
  time_zone: string
}

export function newValues(spaceId: string, zone: string): CalendarValues {
  return { space_id: spaceId, name: '', color: 'blue', time_zone: zone }
}

/** A stored calendar in the form; a default nobody renamed has no name (the field
 *  stays empty and shows its worded name as a hint). */
export function valuesOf(calendar: Calendar): CalendarValues {
  return {
    space_id: calendar.space_id,
    name: calendar.name ?? '',
    color: calendar.color,
    time_zone: calendar.time_zone,
  }
}

export function createBody(values: CalendarValues): Schemas['CalendarCreate'] {
  return { name: values.name.trim(), color: values.color, time_zone: values.time_zone }
}

/** Only what one changed in the form opened with `opened`, at `version` (the opened
 *  one, or after a 409 the current one): a field someone else changed meanwhile is not
 *  written back over. An unnamed default calendar's empty name stays unnamed (a
 *  named default's is refused first, `nameProblem`); any other calendar's empty name
 *  goes, and the body's schema refuses it. */
export function changesOf(
  opened: Calendar,
  values: CalendarValues,
  version: number = opened.version,
): Schemas['CalendarUpdate'] {
  const name = values.name.trim()
  return {
    ...((name || !opened.is_default) && name !== (opened.name ?? '') ? { name } : {}),
    ...(values.color !== opened.color ? { color: values.color } : {}),
    ...(values.time_zone !== opened.time_zone ? { time_zone: values.time_zone } : {}),
    version,
  }
}

/** Why the form cannot go as typed: a default calendar that has a name cannot lose it
 *  (the API cannot set a name back to null), so an empty name is refused rather than
 *  dropped as if nothing had changed. */
export function nameProblem(opened: Calendar, values: CalendarValues): 'defaultNameKept' | null {
  return opened.is_default && opened.name !== null && !values.name.trim() ? 'defaultNameKept' : null
}

export type CalendarField = 'name' | 'color' | 'time_zone'

/** The fields the current row holds differently from the row as opened (someone else
 *  changed them meanwhile), in the form's order. */
export function changedMeanwhile(opened: Calendar, current: Calendar): CalendarField[] {
  return (['name', 'color', 'time_zone'] as const).filter(
    (field) => opened[field] !== current[field],
  )
}
