import type { TFunction } from 'i18next'
import { components } from '../../../openapi.json'
import type { AutomationValues, EventType, FieldErrors } from './form'
import type { ScheduleIn } from './queries'

/** An event rule in the form: its quiet time, and the space it listens to where it
 *  reports into the reader's DM. */

export const QUIET = components.schemas.EventIn.properties.quiet_seconds
export const QUIET_MINUTES = { min: QUIET.minimum / 60, max: QUIET.maximum / 60 }
export const DEFAULT_QUIET_MINUTES = QUIET.default / 60
/** Kinds of event the API collects: the run comes a quiet time after the first change,
 *  so the form starts with a longer one. */
const COLLECTED: readonly EventType[] = ['page.changed', 'calendar.changed', 'attachment.uploaded']
export const COLLECTED_QUIET_MINUTES = 30
export const collects = (type: EventType) => COLLECTED.includes(type)
/** Who writes in a channel waits for the answer. */
export const MESSAGE_QUIET_MINUTES = 1
export const defaultQuiet = (type: EventType) => {
  if (type === 'message.posted') return String(MESSAGE_QUIET_MINUTES)
  return String(collects(type) ? COLLECTED_QUIET_MINUTES : DEFAULT_QUIET_MINUTES)
}

/** Another kind of event; a quiet time nobody typed follows it. */
export function eventTypePatch(
  values: AutomationValues,
  eventType: EventType,
): Partial<AutomationValues> {
  return values.quietMinutes === defaultQuiet(values.eventType)
    ? { eventType, quietMinutes: defaultQuiet(eventType) }
    : { eventType }
}

const quietOf = (values: AutomationValues) => Number(values.quietMinutes.replace(',', '.'))

/** The rule as typed; null while a rule in the DM names no space. */
export function eventSchedule(values: AutomationValues): ScheduleIn | null {
  const filters = values.eventType === 'ticket.created'
  const watched = values.placeType === 'dm'
  if (watched && !values.watchSpaceId) return null
  const channel = watched && values.eventType === 'message.posted' && values.watchChannelId
  return {
    kind: 'event',
    event_type: values.eventType,
    quiet_seconds: Math.round(quietOf(values) * 60) || QUIET.default,
    filter_tag_id: filters && values.tagId ? values.tagId : null,
    filter_ticket_kind: filters && values.ticketKind ? values.ticketKind : null,
    ...(watched && { watch_space_id: values.watchSpaceId }),
    ...(channel && { channel_id: channel }),
  }
}

export function eventErrors(values: AutomationValues, t: TFunction): FieldErrors {
  const errors: FieldErrors = {}
  const quiet = quietOf(values)
  if (!(quiet >= QUIET_MINUTES.min && quiet <= QUIET_MINUTES.max)) {
    errors.quiet = t('automations.form.errors.quiet', QUIET_MINUTES)
  }
  if (values.placeType === 'dm' && !values.watchSpaceId) {
    errors.watch = t('automations.form.errors.watch')
  }
  return errors
}
