import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { ApiError } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { cn } from '@/lib/utils'
import { useChats } from './queries'

/** My chats, the most recently active first. */
export function ChatList({ chatId }: { chatId: string | undefined }) {
  const { t, i18n } = useTranslation()
  const chats = useChats()
  if (chats.isPending) return <LoadingState />
  // A chat nobody has set up yet has none of mine.
  const none = chats.error instanceof ApiError && chats.error.code === 'assistant.not_found'
  if (chats.isError && !none)
    return <ErrorState error={chats.error} onRetry={() => void chats.refetch()} />
  if (chats.items.length === 0) {
    return <p className="text-sm text-muted-foreground">{t('assistant.chats.empty')}</p>
  }
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <ul aria-label={t('assistant.chats.title')} className="flex flex-col gap-1">
        {chats.items.map((chat) => (
          <li key={chat.id}>
            <Link
              to="/chat/$chatId"
              params={{ chatId: chat.id }}
              aria-current={chat.id === chatId ? 'page' : undefined}
              className={cn(
                'block rounded-md px-2 py-1.5 text-sm hover:bg-accent',
                chat.id === chatId && 'bg-accent font-medium',
              )}
            >
              <span className="block truncate">{chat.title ?? t('assistant.chats.untitled')}</span>
              <span className="block text-xs font-normal text-muted-foreground">
                {formatDateTime(chat.last_message_at ?? chat.created_at, i18n.language)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <LoadMore
        hasMore={chats.hasMore}
        loading={chats.loadingMore}
        error={chats.moreError}
        onLoad={chats.loadMore}
      />
    </div>
  )
}
