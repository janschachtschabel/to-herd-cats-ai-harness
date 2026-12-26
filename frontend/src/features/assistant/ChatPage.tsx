import { useNavigate } from '@tanstack/react-router'
import { MessageSquarePlus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { cn } from '@/lib/utils'
import { ChatList } from './ChatList'
import { ChatOff } from './ChatOff'
import { ChatView } from './ChatView'
import { ChatWelcome } from './ChatWelcome'
import { useAssistant, useStartChat } from './queries'

/** The AI chat: my chats beside the open one, or how to begin. On a small screen one of
 *  the two at a time. */
export function ChatPage({
  chatId,
  thread,
  message,
}: {
  chatId?: string
  thread?: string
  message?: string
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const assistant = useAssistant()
  const start = useStartChat()
  const open = (id: string) => void navigate({ to: '/chat/$chatId', params: { chatId: id } })

  if (assistant.isPending && assistant.fetchStatus !== 'idle') return <LoadingState />
  if (assistant.isError && !(assistant.error instanceof ApiError && assistant.error.status === 404))
    return <ErrorState error={assistant.error} onRetry={() => void assistant.refetch()} />
  if (!assistant.data) return <EmptyState text={t('assistant.none')} />
  const { available, can_set_up: canSetUp, areas } = assistant.data
  // Chats already held stay readable while the chat is switched off.
  return (
    <div className="flex h-[calc(100dvh-7rem)] min-h-80 gap-6">
      <aside
        aria-label={t('assistant.chats.title')}
        className={cn(
          'min-h-0 w-full flex-col gap-3 lg:flex lg:w-72 lg:shrink-0 lg:border-r lg:pr-4',
          chatId ? 'hidden' : 'flex',
        )}
      >
        <div className={cn(!chatId && 'lg:hidden')}>
          {!chatId && (
            <PageHeader title={t('assistant.title')} description={t('assistant.intro')} />
          )}
        </div>
        {available && (
          <Button
            type="button"
            disabled={start.isPending}
            onClick={() => start.mutate(undefined, { onSuccess: (chat) => open(chat.id) })}
          >
            <MessageSquarePlus aria-hidden />
            {t('assistant.chats.new')}
          </Button>
        )}
        {!available && !chatId && (
          <div className="lg:hidden">
            <ChatOff canSetUp={canSetUp} />
          </div>
        )}
        {start.isError && (
          <p role="alert" className="text-sm text-destructive">
            {errorMessage(t, start.error)}
          </p>
        )}
        <ChatList chatId={chatId} />
      </aside>
      <div className={cn('min-h-0 min-w-0 flex-1 flex-col lg:flex', chatId ? 'flex' : 'hidden')}>
        {chatId ? (
          <ChatView
            key={chatId}
            chatId={chatId}
            thread={thread}
            message={message}
            areas={areas}
            available={available}
          />
        ) : (
          <div className="overflow-y-auto">
            <PageHeader title={t('assistant.title')} description={t('assistant.intro')} />
            {available ? (
              <ChatWelcome areas={areas} onStarted={open} />
            ) : (
              <ChatOff canSetUp={canSetUp} />
            )}
          </div>
        )}
      </div>
    </div>
  )
}
