import { defaultQuiet } from './eventForm'
import { OFFICE_DAYS, type AutomationValues, type EventType } from './form'
import { DEFAULT_PRESET } from './schedule'

/** Ready-made tasks to begin with (design 2026-12-30, S8): each fills the form, and
 *  everything stays to be changed. The words of its instruction are the reader's
 *  language (`automations.presets.<id>.instruction`). */

export const PRESETS = ['answer', 'pages', 'tickets', 'mailbox', 'weekly', 'wiki'] as const
export type PresetId = (typeof PRESETS)[number]

const onEvent = (eventType: EventType): Partial<AutomationValues> => ({
  kind: 'event',
  eventType,
  quietMinutes: defaultQuiet(eventType),
})

/** What a template sets. `manages`: its rule may stand in the channel it answers in. */
export function presetPatch(id: PresetId, manages: boolean): Partial<AutomationValues> {
  switch (id) {
    case 'answer':
      return { ...onEvent('message.posted'), placeType: manages ? 'channel' : 'dm' }
    case 'pages':
      return { ...onEvent('page.changed'), placeType: 'dm' }
    case 'tickets':
      return { ...onEvent('ticket.created'), placeType: 'dm' }
    case 'mailbox':
      return {
        kind: 'heartbeat',
        placeType: 'dm',
        interval: '60',
        days: OFFICE_DAYS,
        from: '08:00',
        until: '18:00',
      }
    case 'weekly':
      return {
        kind: 'recurring',
        placeType: 'dm',
        preset: { ...DEFAULT_PRESET, kind: 'weekly', weekday: 5, time: '14:00' },
      }
    case 'wiki':
      return {
        kind: 'recurring',
        placeType: 'dm',
        preset: { ...DEFAULT_PRESET, kind: 'weekly', weekday: 1, time: '07:00' },
      }
  }
}

/** The templates offered: one's own mailbox is read only alone with the agent, so not
 *  for a task that reports into a space. */
export function presetsFor(inSpace: boolean): readonly PresetId[] {
  return inSpace ? PRESETS.filter((id) => id !== 'mailbox') : PRESETS
}
