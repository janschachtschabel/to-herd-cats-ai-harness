import { useNavigate } from '@tanstack/react-router'
import { BotOff, MessageSquarePlus } from 'lucide-react'
import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { PageHeader } from '@/features/shared/states'
import { EmptyState, ErrorState, LoadingState } from '@/features/shared/states'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'
import { ChatList } from './ChatList'
import { ChatOff } from './ChatOff'
import { ChatStart, StartHeader } from './ChatStart'
import { ChatView } from './ChatView'
import { useAssistant } from './queries'

/** The AI chat: my chats beside the open one, or beside the field that begins a new one.
 *  On a small screen an open chat stands alone, and the start has my chats below it. */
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
  const field = useRef<HTMLTextAreaElement>(null)

  if (assistant.isPending && assistant.fetchStatus !== 'idle') return <LoadingState />
  if (assistant.isError && !(assistant.error instanceof ApiError && assistant.error.status === 404))
    return <ErrorState error={assistant.error} onRetry={() => void assistant.refetch()} />
  if (!assistant.data) {
    return (
      <>
        <PageHeader title={t('assistant.title')} />
        <EmptyState icon={BotOff} text={t('assistant.none')} />
      </>
    )
  }
  const { available, can_set_up: canSetUp, without_tools: withoutTools } = assistant.data
  const areas = withoutTools ? [] : assistant.data.areas
  const begin = () => {
    if (chatId) void navigate({ to: '/chat', state: { chatFocus: 'field' } })
    else field.current?.focus()
  }
  // Chats already held stay readable while the chat is switched off.
  return (
    <div
      className={cn(
        'flex gap-6 lg:h-[calc(100dvh-7rem)] lg:min-h-80 lg:flex-row',
        chatId ? 'h-[calc(100dvh-7rem)] min-h-80' : 'flex-col',
      )}
    >
      <aside
        aria-label={t('assistant.chats.title')}
        className={cn(
          'min-h-0 w-full flex-col gap-3 lg:order-none lg:flex lg:w-72 lg:shrink-0 lg:border-r lg:pr-4',
          chatId ? 'hidden' : 'order-last flex',
        )}
      >
        {available && (
          <Button type="button" className={cn(!chatId && 'max-lg:hidden')} onClick={begin}>
            <MessageSquarePlus aria-hidden />
            {t('assistant.chats.new')}
          </Button>
        )}
        <h2 className="text-base font-semibold">{t('assistant.chats.title')}</h2>
        <ChatList chatId={chatId} />
      </aside>
      <div className={cn('min-w-0 flex-1 flex-col lg:min-h-0', chatId ? 'flex min-h-0' : '')}>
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
          <div className="lg:h-full lg:overflow-y-auto">
            <StartHeader />
            {available ? (
              <ChatStart areas={areas} withoutTools={withoutTools} field={field} />
            ) : (
              <ChatOff canSetUp={canSetUp} noRow={assistant.data.agent_id === null} />
            )}
          </div>
        )}
      </div>
    </div>
  )
}
