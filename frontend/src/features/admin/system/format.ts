import type { TFunction } from 'i18next'
import type { SystemSetting } from './queries'

const UNITS = ['KiB', 'MiB', 'GiB'] as const

/** A byte count in the largest binary unit that keeps it whole or one decimal. */
export function bytes(value: number): string {
  let amount = value
  let unit = 'B'
  for (const next of UNITS) {
    if (amount < 1024) break
    amount /= 1024
    unit = next
  }
  const shown = Number.isInteger(amount) ? String(amount) : amount.toFixed(1)
  return `${shown} ${unit}`
}

/** A setting's value in words: set/unset, on/off, sizes in units, else as it is. */
export function shownValue(t: TFunction, setting: SystemSetting): string {
  if (setting.shown === 'set') return t('system.set')
  if (setting.shown === 'unset' || setting.value === null) return t('system.unset')
  const value = setting.value
  if (typeof value === 'boolean') return value ? t('system.on') : t('system.off')
  if (typeof value === 'number' && setting.name.endsWith('_BYTES')) return bytes(value)
  return String(value)
}
