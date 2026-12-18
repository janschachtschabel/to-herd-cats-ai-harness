import { useTranslation } from 'react-i18next'
import type { Unread } from '@/lib/api'
import { badgeCount } from '@/lib/format'
import { CountBadge } from '@/features/shared/CountBadge'

/** The unread count beside a conversation (above 99: "99+"); mentions of me make it
 *  stand out. */
export function UnreadBadge({ unread }: { unread: Unread | undefined }) {
  const { t } = useTranslation()
  if (!unread || (unread.unread === 0 && unread.mentions === 0)) return null
  const mentioned = unread.mentions > 0
  const count = mentioned ? unread.mentions : unread.unread
  return (
    <CountBadge
      className="ml-auto"
      tone={mentioned ? 'attention' : 'plain'}
      label={
        mentioned
          ? t('messaging.unread.mentions', { count: unread.mentions })
          : t('messaging.unread.messages', { count: unread.unread })
      }
    >
      {mentioned ? '@' : ''}
      {badgeCount(count)}
    </CountBadge>
  )
}
