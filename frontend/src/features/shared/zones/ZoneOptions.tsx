import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { timeZones, viewerZone } from '@/features/automations/zoned'
import { zoneGroups } from './zoneGroups'

/** The `<option>`s of a zone `<select>`: this browser's zone, the common ones, then all
 *  by region (review row P1). A chosen zone the browser does not list stays offered. */
export function ZoneOptions({ value }: { value: string }) {
  const { t } = useTranslation()
  const groups = useMemo(() => zoneGroups(timeZones(), viewerZone()), [])
  const listed = value === '' || groups.regions.some((group) => group.zones.includes(value))
  return (
    <>
      {!listed && <option value={value}>{value}</option>}
      <optgroup label={t('help.zones.browser')}>
        <option value={groups.own}>{t('help.zones.browserZone', { zone: groups.own })}</option>
      </optgroup>
      <optgroup label={t('help.zones.common')}>
        {groups.common.map((zone) => (
          <option key={zone} value={zone}>
            {zone}
          </option>
        ))}
      </optgroup>
      {groups.regions.map((group) => (
        <optgroup key={group.region} label={t(`help.zones.regions.${group.region}`)}>
          {group.zones.map((zone) => (
            <option key={zone} value={zone}>
              {zone}
            </option>
          ))}
        </optgroup>
      ))}
    </>
  )
}
