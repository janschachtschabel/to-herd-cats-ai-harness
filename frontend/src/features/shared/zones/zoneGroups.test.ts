import { describe, expect, test } from 'vitest'
import { regionOf, zoneGroups } from './zoneGroups'

describe('the zone picker order (P1)', () => {
  const known = ['Africa/Cairo', 'America/New_York', 'Etc/GMT+1', 'Europe/Berlin', 'UTC']

  test('own zone first, the common ones without it, then every zone by region', () => {
    expect(zoneGroups(known, 'Europe/Berlin')).toEqual({
      own: 'Europe/Berlin',
      common: ['America/New_York', 'UTC'],
      regions: [
        { region: 'Europe', zones: ['Europe/Berlin'] },
        { region: 'America', zones: ['America/New_York'] },
        { region: 'Africa', zones: ['Africa/Cairo'] },
        { region: 'other', zones: ['Etc/GMT+1', 'UTC'] },
      ],
    })
  })

  test('a name without a known region is other', () => {
    expect(regionOf('UTC')).toBe('other')
    expect(regionOf('Pacific/Auckland')).toBe('Pacific')
  })
})
