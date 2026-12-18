import type { SystemInfo } from '@/features/admin/system/queries'

/** The setting of one name, from what `/api/admin/system` lists. */
export function settingOf(info: SystemInfo | undefined, name: string) {
  return info?.groups.flatMap((group) => group.settings).find((s) => s.name === name)
}

/** A daily cron term `M H * * *` as `HH:MM`, else null (said as the cron text). */
export function dailyAt(cron: string): string | null {
  const match = /^(\d{1,2}) (\d{1,2}) \* \* \*$/.exec(cron.trim())
  if (!match) return null
  return `${match[2]!.padStart(2, '0')}:${match[1]!.padStart(2, '0')}`
}
