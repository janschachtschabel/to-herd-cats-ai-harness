import type { Area, Mode } from '../queries'
import type { AssistantSettings } from './queries'

/** What the form holds: an area with `''` keeps the tools somebody set one by one. */
export interface SettingsValue {
  enabled: boolean
  name: string
  instructions: string
  areas: Partial<Record<Area, Mode | ''>>
}

export function valueOf(settings: AssistantSettings, defaultName: string): SettingsValue {
  return {
    enabled: settings.enabled,
    name: settings.name ?? defaultName,
    instructions: settings.instructions,
    areas: Object.fromEntries(settings.areas.map((a) => [a.area, a.mode ?? ''])),
  }
}

/** The areas to send: on the first saving every one, later only those chosen anew, so
 *  a change somebody made to another area meanwhile stays. */
export function changedAreas(
  opened: SettingsValue,
  now: SettingsValue,
  first: boolean,
): Partial<Record<Area, Mode>> {
  const entries = Object.entries(now.areas) as [Area, Mode | ''][]
  return Object.fromEntries(
    entries.filter(([area, mode]) => mode !== '' && (first || mode !== opened.areas[area])),
  ) as Partial<Record<Area, Mode>>
}

/** Fields that differ, each area on its own (`areas.wiki`). */
export function differing(a: SettingsValue, b: SettingsValue): string[] {
  const fields = (['enabled', 'name', 'instructions'] as const).filter((f) => a[f] !== b[f])
  const areas = Object.keys({ ...a.areas, ...b.areas }) as Area[]
  return [...fields, ...areas.filter((x) => a.areas[x] !== b.areas[x]).map((x) => `areas.${x}`)]
}

/** What was changed after `sent` went out, over the `saved` row; null when nothing was. */
export function typedSince(
  sent: SettingsValue,
  now: SettingsValue,
  saved: SettingsValue,
): SettingsValue | null {
  const since = differing(sent, now)
  if (since.length === 0) return null
  const areas = (Object.entries(now.areas) as [Area, Mode | ''][]).filter(([area]) =>
    since.includes(`areas.${area}`),
  )
  return {
    enabled: since.includes('enabled') ? now.enabled : saved.enabled,
    name: since.includes('name') ? now.name : saved.name,
    instructions: since.includes('instructions') ? now.instructions : saved.instructions,
    areas: { ...saved.areas, ...Object.fromEntries(areas) },
  }
}
