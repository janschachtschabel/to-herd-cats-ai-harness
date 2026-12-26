import {
  queryOptions,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query'
import { hasPermission, useMe } from '@/features/auth/queries'
import { noteAgentRun } from '@/features/agents/queries'
import { sendMessage } from '@/features/messaging/conversation/queries'
import { messagingKeys } from '@/features/messaging/keys'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { assistantKeys } from './keys'

export type Assistant = Schemas['AssistantOut']
export type Chat = Schemas['ChatOut']
export type Area = Schemas['Area']
export type Mode = Schemas['Mode']
export type AreaState = Schemas['AreaOut']

export const assistantQuery = queryOptions({
  queryKey: assistantKeys.state,
  queryFn: async () => unwrap(await api.GET('/api/assistant')),
})

export const chatsQuery = pagedQuery(assistantKeys.chats, async (cursor) =>
  unwrap(await api.GET('/api/assistant/chats', { params: { query: { cursor } } })),
)

/** The chat as it stands for me; asked only by whom it may concern (others get 404). */
export function useAssistant() {
  const me = useMe()
  return useQuery({
    ...assistantQuery,
    enabled: hasPermission(me, 'ai.use') || hasPermission(me, 'agent.manage'),
  })
}

/** My chats, the most recently active first. */
export function useChats(enabled = true) {
  return usePaged({ ...chatsQuery, enabled } as typeof chatsQuery)
}

function refreshChats(queryClient: QueryClient) {
  return queryClient.invalidateQueries({ queryKey: assistantKeys.chats })
}

/** Makes a chat and sends its first message there. Once the chat is made, the message is
 *  the chat's: it shows as sending, or as failed with "send again". `onMade` also runs
 *  when the person has left the page meanwhile. */
export function useBeginChat(onMade: () => void) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (_body: string) => unwrap(await api.POST('/api/assistant/chats')),
    onSuccess: (chat, body) => {
      onMade()
      void sendMessage(queryClient, chat.id, null, body, []).then((written) => {
        // No run began: the chat was switched off meanwhile, so ask how it stands.
        if (noteAgentRun(queryClient, chat.id, false, written)) {
          void queryClient.invalidateQueries({ queryKey: assistantKeys.state })
        }
        return refreshChats(queryClient)
      })
    },
    onSettled: () => refreshChats(queryClient),
  })
}

export function useRenameChat() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...body }: Schemas['ChatRename'] & { id: string }) =>
      unwrap(
        await api.PATCH('/api/assistant/chats/{chat_id}', {
          params: { path: { chat_id: id } },
          body,
        }),
      ),
    onSettled: (_chat, _error, { id }) => {
      void queryClient.invalidateQueries({ queryKey: messagingKeys.conversation(id) })
      return refreshChats(queryClient)
    },
  })
}

/** Deletes a chat for good, its messages with it. */
export function useDeleteChat() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(
        await api.DELETE('/api/assistant/chats/{chat_id}', { params: { path: { chat_id: id } } }),
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: messagingKeys.unread })
      return refreshChats(queryClient)
    },
  })
}
