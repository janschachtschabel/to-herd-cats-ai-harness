/** The zone picker's order (review row P1): the browser's own zone first, then the
 *  zones most people here pick, then every zone grouped by its region (the IANA name's
 *  first part). Pure, so the order is tested without a browser's list. */

/** Zones offered before the long list; only those the browser knows are shown. */
export const COMMON_ZONES = [
  'Europe/Berlin',
  'Europe/Vienna',
  'Europe/Zurich',
  'Europe/London',
  'Europe/Paris',
  'Europe/Madrid',
  'Europe/Warsaw',
  'America/New_York',
  'America/Chicago',
  'America/Los_Angeles',
  'Asia/Tokyo',
  'Asia/Kolkata',
  'Australia/Sydney',
  'UTC',
] as const

/** The regions with words of their own; anything else is „other“. */
export const REGIONS = [
  'Europe',
  'America',
  'Africa',
  'Asia',
  'Australia',
  'Pacific',
  'Atlantic',
  'Indian',
  'Antarctica',
  'Arctic',
] as const

export type Region = (typeof REGIONS)[number] | 'other'

export interface ZoneGroups {
  own: string
  common: string[]
  regions: { region: Region; zones: string[] }[]
}

export function regionOf(zone: string): Region {
  const head = zone.split('/')[0] ?? ''
  return (REGIONS as readonly string[]).includes(head) ? (head as Region) : 'other'
}

export function zoneGroups(known: readonly string[], own: string): ZoneGroups {
  const knows = new Set(known)
  const common = COMMON_ZONES.filter((zone) => knows.has(zone) && zone !== own)
  const order: Region[] = [...REGIONS, 'other']
  const regions = order
    .map((region) => ({ region, zones: known.filter((zone) => regionOf(zone) === region) }))
    .filter((group) => group.zones.length > 0)
  return { own, common, regions }
}
