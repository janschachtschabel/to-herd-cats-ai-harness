import { useCallback, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { dayKey } from '@/features/messaging/conversation/timeline'

/** Names the reader's day of a time: „Heute“, „Gestern“, else the full date. Today is
 *  taken when the list is first shown. */
export function useDayLabel(): (iso: string) => string {
  const { t, i18n } = useTranslation()
  const [days] = useState(() => {
    const now = new Date()
    const before = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1)
    return { today: dayKey(now.toISOString()), yesterday: dayKey(before.toISOString()) }
  })
  return useCallback(
    (iso: string) => {
      const key = dayKey(iso)
      if (key === days.today) return t('messaging.days.today')
      if (key === days.yesterday) return t('messaging.days.yesterday')
      return new Intl.DateTimeFormat(i18n.language, { dateStyle: 'full' }).format(new Date(iso))
    },
    [days, t, i18n.language],
  )
}
