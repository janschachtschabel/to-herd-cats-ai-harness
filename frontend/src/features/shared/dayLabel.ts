import { useCallback, useSyncExternalStore } from 'react'
import { useTranslation } from 'react-i18next'
import { dayKey } from '@/features/messaging/conversation/timeline'
import { onClock } from './When'

const dayBefore = (days: number) => {
  const now = new Date()
  return dayKey(new Date(now.getFullYear(), now.getMonth(), now.getDate() - days).toISOString())
}
const today = () => dayBefore(0)

/** Names the reader's day of a time: „Heute“, „Gestern“, else the full date. An open
 *  list follows the night: its reader's day is asked again with every step of the clock. */
export function useDayLabel(): (iso: string) => string {
  const { t, i18n } = useTranslation()
  const now = useSyncExternalStore(onClock, today)
  return useCallback(
    (iso: string) => {
      const key = dayKey(iso)
      if (key === now) return t('messaging.days.today')
      if (key === dayBefore(1)) return t('messaging.days.yesterday')
      return new Intl.DateTimeFormat(i18n.language, { dateStyle: 'full' }).format(new Date(iso))
    },
    [now, t, i18n.language],
  )
}
