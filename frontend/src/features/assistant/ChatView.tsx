import { Link, useNavigate } from '@tanstack/react-router'
import { useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConversationPane } from '@/features/messaging/conversation/ConversationPane'
import { InspectionNotes } from '@/features/messaging/conversation/InspectionNotes'
import { messagingKeys } from '@/features/messaging/keys'
import { useConversation } from '@/features/messaging/queries'
import { EmptyState, ErrorState, LoadingState } from '@/features/shared/states'
import { ApiError, type Conversation } from '@/lib/api'
import { readsFiles } from './areas'
import { ChatActions } from './ChatActions'
import { fileDrop } from './files/drop'
import { useComposerFiles } from './files/useComposerFiles'
import { useChatFocus } from './focus'
import type { Area } from './queries'

interface Shown {
  chatId: string
  thread?: string
  message?: string
  areas: readonly Area[]
  available: boolean
  /** Without a model one reads and deletes one's chats, and writes nothing. */
  hasModel: boolean
}

/** One chat: its title, the messages and the field to write in. */
export function ChatView(shown: Shown) {
  const { t } = useTranslation()
  const conversation = useConversation(shown.chatId)
  const gone =
    (conversation.error instanceof ApiError && conversation.error.status === 404) ||
    conversation.data?.chat === false
  if (gone) {
    return (
      <EmptyState text={t('assistant.chats.gone')}>
        <Button variant="outline" asChild>
          <Link to="/chat">{t('assistant.chats.all')}</Link>
        </Button>
      </EmptyState>
    )
  }
  if (conversation.isPending) return <LoadingState />
  if (conversation.isError) {
    return <ErrorState error={conversation.error} onRetry={() => void conversation.refetch()} />
  }
  return <OpenChat {...shown} conversation={conversation.data} />
}

function OpenChat({
  chatId,
  thread,
  message,
  areas,
  available,
  hasModel,
  conversation,
}: Shown & { conversation: Conversation }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const files = useComposerFiles(chatId, available && readsFiles(areas))
  const title = conversation.title ?? t('assistant.chats.untitled')
  const focus = useChatFocus()
  const deleted = () => {
    void navigate({ to: '/chat', replace: true, state: { chatFocus: 'heading' } })
    queryClient.removeQueries({ queryKey: messagingKeys.conversation(chatId) })
  }
  return (
    <div className="flex min-h-0 flex-1 flex-col" {...fileDrop(files?.onFiles)}>
      <header className="mb-2 border-b pb-3">
        <div className="flex items-center gap-2">
          <Button
            size="icon"
            variant="ghost"
            asChild
            className="lg:hidden"
            aria-label={t('assistant.chats.all')}
          >
            <Link to="/chat">
              <ArrowLeft aria-hidden />
            </Link>
          </Button>
          <h1 tabIndex={-1} className="min-w-0 flex-1 truncate text-xl font-semibold">
            {title}
          </h1>
          <ChatActions chat={conversation} canRename={hasModel} onDeleted={deleted} />
        </div>
        <InspectionNotes conversation={conversation} />
        {!available && hasModel && (
          <p role="status" className="mt-2 text-sm text-amber-800 dark:text-amber-300">
            {t('assistant.off.chat')}
          </p>
        )}
      </header>
      <ConversationPane
        conversation={hasModel ? conversation : { ...conversation, can_post: false }}
        cannotPost={hasModel ? undefined : t('assistant.off.chatNoModel')}
        spaceRole={undefined}
        thread={thread ?? null}
        onThread={(id) =>
          void navigate({
            to: '/chat/$chatId',
            params: { chatId },
            search: id ? { thread: id } : {},
          })
        }
        highlight={message}
        emptyText={t('assistant.chats.begin')}
        composerLabel={t('assistant.composer')}
        extra={files}
        focusComposer={focus === 'field'}
      />
    </div>
  )
}
