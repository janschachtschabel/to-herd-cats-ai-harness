import type { Space } from '@/lib/api'
import type { AutomationValues, PlaceType } from './form'

/** Where an automation may report to, by its kind and by where its form was opened. */

export interface Opened {
  /** The space whose page the form was opened on. */
  space: Space | null
  /** Whether the reader manages that space (its event rules may report into it). */
  eventRules: boolean
  /** Whether the reader manages any space: a rule about messages may stand in a channel. */
  manages: boolean
}

const PLACES: readonly PlaceType[] = ['dm', 'channel', 'ticket']
const SPACE_PLACES: readonly PlaceType[] = ['channel', 'ticket']
const LISTENING: readonly PlaceType[] = ['channel', 'dm']
const WATCHING: readonly PlaceType[] = ['dm']

/** A rule about messages stands in the channel it listens to, or in my DM; never at a
 *  ticket (the API refuses it). */
export function placesFor(
  { kind, eventType }: Pick<AutomationValues, 'kind' | 'eventType'>,
  { space, eventRules, manages }: Opened,
): readonly PlaceType[] {
  if (kind !== 'event') return space ? SPACE_PLACES : PLACES
  if (eventType === 'message.posted') {
    return (space ? eventRules : manages) ? LISTENING : WATCHING
  }
  return space && eventRules ? PLACES : WATCHING
}

/** The values with a place their kind allows: the one chosen, else the first offered. */
export function settled(values: AutomationValues, opened: Opened): AutomationValues {
  const places = placesFor(values, opened)
  if (places.includes(values.placeType)) return values
  return { ...values, placeType: places[0] ?? 'dm' }
}
